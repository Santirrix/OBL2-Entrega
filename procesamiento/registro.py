"""Log del módulo de procesamiento: un JSONL por sesión, en el formato que verifica comparar_logs.py del banco.

Cada fila tiene fecha, tick, origen, tipo, codigo, estado, detalle y usuario, con los valores del manual del banco
(sección 9.1): origen "control" o "procesamiento"; tipo "usuario", "alarma" o "tecnico"; usuario solo en las acciones
del usuario (null en las demás). Las alarmas se registran con el tick exacto de la trama L; los cambios de
parámetros, como tipo "usuario" y código CAMBIO_PARAMETRO, con la fecha en que el operador los pidió
(comparar_logs.py busca la P del banco en los 3 s siguientes a esa fecha).
"""

import json
import os
from datetime import datetime
from pathlib import Path

ESTADOS = {1: "activa", 0: "resuelta", 2: "silenciada"}  # los mismos textos que espera comparar_logs.py
ORIGENES = ("control", "procesamiento")  # manual del banco, sección 9.1
TIPOS = ("usuario", "alarma", "tecnico")


class Registro:
    def __init__(self, carpeta: Path, usuario: str = "operador") -> None:
        carpeta.mkdir(parents=True, exist_ok=True)
        self.ruta = carpeta / f"log_procesamiento_{datetime.now():%Y-%m-%d_%H%M%S}.jsonl"
        self.usuario = usuario
        self._archivo = self.ruta.open("a", encoding="utf-8")
        self.escribir(None, "procesamiento", "tecnico", "INICIO_SESION")

    def escribir(
        self,
        tick: int | None,
        origen: str,
        tipo: str,
        codigo: str,
        estado: str | None = None,
        detalle: object = None,
        fecha: datetime | None = None,
    ) -> None:
        """Agrega una fila y la fuerza al disco. Con el registro cerrado (durante el apagado) no hace nada.

        fecha: cuándo pasó, si no es ahora (un cambio se escribe al confirmarse, pero ocurrió al pedirlo).
        origen y tipo tienen que ser de los que define el manual: otro valor es un error de programación.
        """
        if origen not in ORIGENES or tipo not in TIPOS:
            raise ValueError(f"origen {origen!r} o tipo {tipo!r} fuera del formato del manual del banco")
        if self.cerrado:
            return
        fila = {
            "fecha": (fecha or datetime.now()).isoformat(timespec="milliseconds"),
            "tick": tick,
            "origen": origen,
            "tipo": tipo,
            "codigo": codigo,
            "estado": estado,
            "detalle": detalle,
            "usuario": self.usuario if tipo == "usuario" else None,
        }
        self._archivo.write(json.dumps(fila, ensure_ascii=False) + "\n")
        self._archivo.flush()
        os.fsync(self._archivo.fileno())  # es el registro clínico: que sobreviva a un corte de energía

    def alarma(self, l_: dict[str, object]) -> None:
        """Una trama L tal como llegó del control."""
        detalle = {"prioridad": l_["prioridad"], "valor": l_["valor"], "limite": l_["limite"]}
        self.escribir(l_["tick"], "control", "alarma", str(l_["codigo"]), ESTADOS[l_["estado"]], detalle)

    def evento(self, e: dict[str, object]) -> None:
        """Una trama E del control (REINICIO, WATCHDOG, SENSOR_FALLA, OTRO)."""
        self.escribir(e["tick"], "control", "tecnico", str(e["codigo"]), detalle=e["texto"])

    def cambio_parametro(self, tick: int | None, detalle: dict[str, object], fecha: datetime | None = None) -> None:
        """detalle: lo que devuelve parametros.validar_cambio(), más los datos del Vt sugerido si los hubo.

        tick y fecha: los del pedido del operador, no los de la K. La P del banco llega antes que la K a la RPi.
        """
        self.escribir(tick, "procesamiento", "usuario", "CAMBIO_PARAMETRO", detalle=detalle, fecha=fecha)

    @property
    def cerrado(self) -> bool:
        return self._archivo.closed

    def cerrar(self) -> None:
        """Escribe FIN_SESION y cierra. Llamarlo de nuevo no hace nada (la ventana puede cerrarse dos veces)."""
        if self.cerrado:
            return
        self.escribir(None, "procesamiento", "tecnico", "FIN_SESION")
        self._archivo.close()

    def reabrir(self) -> None:
        """Sigue en el mismo archivo, por ejemplo si se canceló el apagado. Si ya está abierto, no hace nada."""
        if not self.cerrado:
            return
        self._archivo = self.ruta.open("a", encoding="utf-8")
        self.escribir(None, "procesamiento", "tecnico", "REGISTRO_REABIERTO")
