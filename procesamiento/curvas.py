"""Curvas y ciclos de la sesión en CSV, para un módulo de análisis futuro (previsión para IA del enunciado).

Por sesión, junto al log de eventos:
- curvas_<fecha>.csv: una fila por trama T del control. El control manda 25 por segundo (una cada 4 ticks de 10 ms),
  así que la frecuencia de muestreo es 25 Hz; el tick de cada fila da el instante exacto aunque falte alguna.
- ciclos_<fecha>.csv: una fila por trama R (resumen de cada respiración).
- curvas_<fecha>.json: qué hay en cada archivo (frecuencia, columnas y unidades), para leerlo sin adivinar.

Unidades de pantalla (cmH2O, L/min, mL, rpm), no las escaladas ×10 de las tramas. Un dato no disponible queda vacío,
nunca 0. Cada fila se escribe en el momento; el apagado suave sincroniza el disco antes del corte.
"""

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import TextIO

FRECUENCIA_HZ = 25  # tramas T por segundo que manda el control (manual del banco, sección 4.6)
COLUMNAS_CURVAS = ("fecha", "tick", "t_s", "paw_cmh2o", "flujo_lmin", "vol_ml", "fase")
COLUMNAS_CICLOS = ("fecha", "tick", "ppico_cmh2o", "pmeseta_cmh2o", "peep_cmh2o", "vti_ml", "vte_ml", "fr_rpm", "fio2_pct")  # fmt: skip
UNIDADES = {
    "tick": "paso del control, 10 ms",
    "t_s": "s desde el tick 0",
    "paw_cmh2o": "cmH2O",
    "flujo_lmin": "L/min, positivo hacia el paciente",
    "vol_ml": "mL",
    "fase": "I inspiración, P pausa, E espiración",
    "ppico_cmh2o": "cmH2O",
    "pmeseta_cmh2o": "cmH2O",
    "peep_cmh2o": "cmH2O",
    "vti_ml": "mL",
    "vte_ml": "mL",
    "fr_rpm": "respiraciones por minuto",
    "fio2_pct": "%",
}


def _x10(valor: object) -> float | None:
    return None if valor is None else int(valor) / 10  # type: ignore[call-overload]


def muestra(t: dict[str, object]) -> dict[str, object]:
    """Una trama T en unidades de pantalla (la misma fila va al CSV y a la API de análisis)."""
    tick = int(t["tick"])  # type: ignore[call-overload]
    return {
        "tick": tick,
        "t_s": tick / 100,
        "paw_cmh2o": _x10(t["paw_x10"]),
        "flujo_lmin": _x10(t["flujo_x10"]),
        "vol_ml": t["vol_ml"],
        "fase": t["fase"],
    }


def ciclo(r: dict[str, object]) -> dict[str, object]:
    """Una trama R en unidades de pantalla."""
    return {
        "tick": r["tick"],
        "ppico_cmh2o": _x10(r["ppico_x10"]),
        "pmeseta_cmh2o": _x10(r["pmeseta_x10"]),
        "peep_cmh2o": _x10(r["peep_x10"]),
        "vti_ml": r["vti_ml"],
        "vte_ml": r["vte_ml"],
        "fr_rpm": _x10(r["fr_x10"]),
        "fio2_pct": r["fio2_pct"],
    }


class RegistroCurvas:
    def __init__(self, carpeta: Path, sufijo: str | None = None) -> None:
        """sufijo: el mismo del log de eventos (su fecha), para que los archivos de una sesión vayan juntos."""
        carpeta.mkdir(parents=True, exist_ok=True)
        sufijo = sufijo or f"{datetime.now():%Y-%m-%d_%H%M%S}"
        self.ruta_curvas = carpeta / f"curvas_{sufijo}.csv"
        self.ruta_ciclos = carpeta / f"ciclos_{sufijo}.csv"
        self.ruta_descripcion = carpeta / f"curvas_{sufijo}.json"
        descripcion = {
            "frecuencia_hz": FRECUENCIA_HZ,
            "curvas": {"archivo": self.ruta_curvas.name, "columnas": list(COLUMNAS_CURVAS)},
            "ciclos": {"archivo": self.ruta_ciclos.name, "columnas": list(COLUMNAS_CICLOS)},
            "unidades": UNIDADES,
            "fecha": "hora local ISO 8601 con milisegundos, al recibir la trama",
            "vacio": "dato no disponible (nunca 0)",
        }
        self.ruta_descripcion.write_text(json.dumps(descripcion, ensure_ascii=False, indent=2), encoding="utf-8")
        self._abrir()

    def _abrir(self) -> None:
        self._curvas = self.ruta_curvas.open("a", encoding="utf-8", newline="")
        self._ciclos = self.ruta_ciclos.open("a", encoding="utf-8", newline="")
        self._escritor_curvas = csv.DictWriter(self._curvas, COLUMNAS_CURVAS)
        self._escritor_ciclos = csv.DictWriter(self._ciclos, COLUMNAS_CICLOS)
        if self._curvas.tell() == 0:
            self._escritor_curvas.writeheader()
        if self._ciclos.tell() == 0:
            self._escritor_ciclos.writeheader()

    @property
    def cerrado(self) -> bool:
        return self._curvas.closed

    @staticmethod
    def _fila(archivo: TextIO, escritor: csv.DictWriter, fila: dict[str, object]) -> None:
        if archivo.closed:
            return
        escritor.writerow({"fecha": datetime.now().isoformat(timespec="milliseconds"), **fila})
        archivo.flush()

    def muestra(self, t: dict[str, object]) -> dict[str, object]:
        """Agrega una trama T y devuelve la fila (sin la fecha). Con el registro cerrado no escribe."""
        fila = muestra(t)
        self._fila(self._curvas, self._escritor_curvas, fila)
        return fila

    def ciclo(self, r: dict[str, object]) -> dict[str, object]:
        fila = ciclo(r)
        self._fila(self._ciclos, self._escritor_ciclos, fila)
        return fila

    def cerrar(self) -> None:
        """Cierra los dos archivos. Llamarlo de nuevo no hace nada."""
        for archivo in (self._curvas, self._ciclos):
            if not archivo.closed:
                archivo.close()

    def reabrir(self) -> None:
        """Sigue en los mismos archivos (apagado cancelado). Si están abiertos, no hace nada."""
        if self.cerrado:
            self._abrir()
