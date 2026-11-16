# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
"""Escenarios publicados, eventos y carga de escenarios externos (sección 6 del manual)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .constantes import BAR, CMH2O, resistencia_si
from .simulacion import Paciente


@dataclass
class Escenario:
    nombre: str
    paciente: Paciente
    red_aire_bar: float = 3.5
    red_o2_bar: float = 3.5
    eventos: list = field(default_factory=list)   # textos "nombre[:param]@segundos"


PUBLICADOS = {
    "sano": Escenario("sano", Paciente("Adulto sin patología pulmonar, sedado", "M", 175, 5, 50)),
    "sdra": Escenario("sdra", Paciente("SDRA moderado, complacencia baja", "F", 165, 10, 20)),
    "epoc": Escenario("epoc", Paciente("EPOC exacerbado, resistencia alta", "M", 170, 25, 60)),
}

ALARMAS_ESPERADAS = {
    "fuga": {"PAW_BAJA", "VT_BAJO"},
    "desconexion": {"PAW_BAJA"},
    "aumento_r": {"PAW_ALTA"},
    "caida_o2": {"GAS_FALLA", "FIO2_BAJA"},
    "caida_aire": {"GAS_FALLA"},
    "falla_alimentacion": {"ALIM_FALLA"},
}

NOMBRES_EVENTOS = set(ALARMAS_ESPERADAS) | {"fin_evento"}


class ErrorEscenario(Exception):
    pass


def cargar_externos(ruta) -> dict:
    """
    Carga escenarios desde un archivo JSON (por ejemplo, las variantes de
    evaluación, que no se publican). Formato:
    {"escenarios": {"nombre": {"descripcion": ..., "sexo": "F", "talla_cm": 160,
      "R": 12, "C": 18, "red_aire_bar": 3.5, "red_o2_bar": 3.5,
      "eventos": ["desconexion@120", "fin_evento@150"]}}}
    """
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise ErrorEscenario(f"No se pudo leer el archivo de escenarios: {e}")
    salida = {}
    for nombre, d in datos.get("escenarios", {}).items():
        try:
            paciente = Paciente(d.get("descripcion", nombre), d["sexo"], float(d["talla_cm"]),
                                float(d["R"]), float(d["C"]))
        except KeyError as e:
            raise ErrorEscenario(f"Escenario {nombre}: falta {e}")
        salida[nombre] = Escenario(nombre, paciente, float(d.get("red_aire_bar", 3.5)),
                                   float(d.get("red_o2_bar", 3.5)), list(d.get("eventos", [])))
    return salida


@dataclass
class Evento:
    nombre: str
    segundos: float
    parametro: float | None = None

    @property
    def texto(self) -> str:
        p = "" if self.parametro is None else f":{self.parametro:g}"
        return f"{self.nombre}{p}@{self.segundos:g}"


def parsear_evento(texto: str) -> Evento:
    try:
        cabeza, segundos = texto.split("@")
        nombre, _, param = cabeza.partition(":")
        evento = Evento(nombre.strip(), float(segundos), float(param) if param else None)
    except ValueError:
        raise ErrorEscenario(f"Evento mal escrito: {texto!r} (formato nombre[:parámetro]@segundos)")
    if evento.nombre not in NOMBRES_EVENTOS:
        raise ErrorEscenario(f"Evento desconocido: {evento.nombre!r}. Válidos: {', '.join(sorted(NOMBRES_EVENTOS))}")
    if evento.segundos < 0:
        raise ErrorEscenario("El instante de un evento no puede ser negativo")
    return evento


def aplicar_evento(sim, evento: Evento):
    """Aplica un evento a la simulación y devuelve una función que lo revierte."""
    n, p = evento.nombre, evento.parametro
    if n == "fuga":
        anterior = sim.r_fuga
        sim.r_fuga = resistencia_si(p if p else 80.0)   # 80 cmH2O/(L/s): ~15 L/min a 20 cmH2O

        def deshacer(): sim.r_fuga = anterior
    elif n == "desconexion":
        sim.desconectado = True

        def deshacer(): sim.desconectado = False
    elif n == "aumento_r":
        anterior = sim.factor_r
        sim.factor_r = anterior * (p if p else 3.0)

        def deshacer(): sim.factor_r = anterior
    elif n == "caida_o2":
        anterior = sim.red_o2
        sim.red_o2 = (p or 0.0) * BAR

        def deshacer(): sim.red_o2 = anterior
    elif n == "caida_aire":
        anterior = sim.red_aire
        sim.red_aire = (p or 0.0) * BAR

        def deshacer(): sim.red_aire = anterior
    elif n == "falla_alimentacion":
        sim.alimentacion = 0

        def deshacer(): sim.alimentacion = 1
    else:
        raise ErrorEscenario(f"El evento {n} no se aplica directamente")
    return deshacer
