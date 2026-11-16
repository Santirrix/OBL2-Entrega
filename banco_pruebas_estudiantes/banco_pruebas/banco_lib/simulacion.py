# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
"""
Modelo físico del banco de pruebas (sección 3 del manual).

Unidades internas SI: presiones en Pa (manométricas salvo que se indique
"abs"), volúmenes en m3, flujos volumétricos en m3/s y cantidades de gas en mol.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from .constantes import (
    BAR, CD_ORIFICIO, CMH2O, GAMMA, L, ML, PATM, R_UNIV, T_GAS, X_O2_AIRE,
    complacencia_si, masa_molar, resistencia_si,
)

# Parámetros fijos del equipo simulado (no los elige el grupo).
C_CIRCUITO = complacencia_si(1.5)          # compliancia del circuito
R_ESPIRATORIA = resistencia_si(5.0)        # resistencia de la válvula espiratoria
R_ALIVIO_CIRCUITO = resistencia_si(1.0)    # resistencia de la válvula de alivio del circuito
R_DESCONEXION = resistencia_si(2.0)        # circuito abierto en la pieza en Y
TAU_PILOTO = 0.030                         # s
V_LINEA_INSP = 50 * ML                     # volumen de la rama inspiratoria (celda de O2)
G_ALIVIO_RESERVORIO = 1.0e-7               # m3/(s·Pa) por encima de la presión de alivio
PASO_INTERNO = 0.00025                     # s (40 pasos por tick de 10 ms)

CAMPOS_EQUIPO = {
    "regulador_aire_bar": "bar manométricos",
    "regulador_o2_bar": "bar manométricos",
    "oido_aire_mm": "mm",
    "oido_o2_mm": "mm",
    "volumen_reservorio_l": "L",
    "alivio_reservorio_bar": "bar manométricos",
    "orificio_inspiratorio_mm": "mm",
    "presion_max_piloto_cmh2o": "cmH2O",
}


class ErrorConfiguracion(Exception):
    pass


@dataclass
class Equipo:
    grupo: str
    regulador_aire_bar: float
    regulador_o2_bar: float
    oido_aire_mm: float
    oido_o2_mm: float
    volumen_reservorio_l: float
    alivio_reservorio_bar: float
    orificio_inspiratorio_mm: float
    presion_max_piloto_cmh2o: float
    alivio_circuito_cmh2o: float | None = None

    @classmethod
    def desde_archivo(cls, ruta) -> "Equipo":
        try:
            datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise ErrorConfiguracion(f"No se encontró el archivo de equipo: {ruta}")
        except json.JSONDecodeError as e:
            raise ErrorConfiguracion(f"El archivo de equipo no es JSON válido: {e}")
        faltan = [k for k in CAMPOS_EQUIPO if datos.get(k) is None]
        if faltan:
            raise ErrorConfiguracion(
                "Faltan parámetros del equipo (el banco no tiene valores por defecto): "
                + ", ".join(faltan))
        for k in CAMPOS_EQUIPO:
            try:
                valor = float(datos[k])
            except (TypeError, ValueError):
                raise ErrorConfiguracion(f"{k} debe ser un número ({CAMPOS_EQUIPO[k]}).")
            if valor <= 0:
                raise ErrorConfiguracion(f"{k} debe ser mayor que cero.")
            datos[k] = valor
        alivio = datos.get("alivio_circuito_cmh2o")
        return cls(
            grupo=str(datos.get("grupo", "SIN_GRUPO")),
            alivio_circuito_cmh2o=None if alivio is None else float(alivio),
            **{k: datos[k] for k in CAMPOS_EQUIPO},
        )


@dataclass
class Paciente:
    descripcion: str
    sexo: str
    talla_cm: float
    r: float          # cmH2O/(L/s)
    c: float          # mL/cmH2O

    @property
    def peso_ideal(self) -> float:
        base = 50.0 if self.sexo.upper().startswith("M") else 45.5
        return round(base + 0.91 * (self.talla_cm - 152.4), 1)


def flujo_molar_orificio(p1_abs: float, p2_abs: float, diametro_m: float, x_o2: float) -> float:
    """
    Flujo molar (mol/s) por un orificio, con la ecuación de flujo compresible
    isentrópico: estrangulado (sónico) si p2/p1 <= relación crítica, subsónico
    si no. Devuelve 0 si p2 >= p1.
    """
    if p1_abs <= p2_abs or diametro_m <= 0:
        return 0.0
    area = math.pi * diametro_m ** 2 / 4
    m = masa_molar(x_o2)
    g = GAMMA
    r = p2_abs / p1_abs
    r_critica = (2 / (g + 1)) ** (g / (g - 1))
    if r <= r_critica:
        flujo_masico = CD_ORIFICIO * area * p1_abs * math.sqrt(g * m / (R_UNIV * T_GAS)) \
            * (2 / (g + 1)) ** ((g + 1) / (2 * (g - 1)))
    else:
        termino = r ** (2 / g) - r ** ((g + 1) / g)
        flujo_masico = CD_ORIFICIO * area * p1_abs * math.sqrt(
            2 * g * m / ((g - 1) * R_UNIV * T_GAS) * max(termino, 0.0))
    return flujo_masico / m


def moles_a_litros_atp(moles: float) -> float:
    """Moles -> litros a presión atmosférica y temperatura del banco."""
    return moles * R_UNIV * T_GAS / PATM / L


@dataclass
class Actuadores:
    vo2: int = 0
    vaire: int = 0
    vinsp: int = 0
    piloto: int = 0
    buzzer: int = 0

    def lista(self):
        return [self.vo2, self.vaire, self.vinsp, self.piloto, self.buzzer]


@dataclass
class Estado:
    # Reservorio
    n_res: float = 0.0          # mol
    n_o2_res: float = 0.0       # mol de O2
    # Circuito y paciente
    paw: float = 0.0            # Pa
    v_pulmon: float = 0.0       # m3 sobre la CRF
    p_piloto: float = 0.0       # Pa
    x_linea: float = X_O2_AIRE  # fracción de O2 en la rama inspiratoria
    # Flujos instantáneos (último paso)
    q_insp: float = 0.0
    q_esp: float = 0.0
    q_paciente: float = 0.0
    q_sensor: float = 0.0
    q_fuga: float = 0.0
    q_alivio_circ: float = 0.0
    # Acumulados de consumo (mol)
    n_aire_total: float = 0.0
    n_o2_total: float = 0.0
    n_alivio_res_total: float = 0.0


class Simulador:
    def __init__(self, equipo: Equipo, paciente: Paciente,
                 red_aire_bar: float = 3.5, red_o2_bar: float = 3.5):
        self.equipo = equipo
        self.paciente = paciente
        self.red_aire = red_aire_bar * BAR
        self.red_o2 = red_o2_bar * BAR
        self.alimentacion = 1
        self.factor_r = 1.0
        self.r_fuga = None            # Pa·s/m3, None = sin fuga
        self.desconectado = False
        # Modo jeringa / calibración: el banco impone el flujo o la composición.
        self.flujo_impuesto = None    # m3/s por el sensor, o None
        self.x_impuesta = None        # fracción de O2 impuesta en la línea, o None

        self.v_res = equipo.volumen_reservorio_l * L
        e = Estado()
        e.n_res = PATM * self.v_res / (R_UNIV * T_GAS)
        e.n_o2_res = e.n_res * X_O2_AIRE
        self.e = e
        self.t = 0.0

    # ----------------------------------------------------------- propiedades

    @property
    def p_res(self) -> float:
        """Presión manométrica del reservorio (Pa)."""
        return self.e.n_res * R_UNIV * T_GAS / self.v_res - PATM

    @property
    def x_res(self) -> float:
        return self.e.n_o2_res / self.e.n_res if self.e.n_res > 0 else X_O2_AIRE

    @property
    def p_alveolar(self) -> float:
        return self.e.v_pulmon / complacencia_si(self.paciente.c)

    def x_sensor(self) -> float:
        return self.x_impuesta if self.x_impuesta is not None else self.e.x_linea

    # ----------------------------------------------------------- integración

    def paso_tick(self, act: Actuadores, dt: float) -> None:
        pasos = max(1, int(round(dt / PASO_INTERNO)))
        h = dt / pasos
        for _ in range(pasos):
            self._paso(act, h)
        self.t += dt

    def _paso(self, act: Actuadores, h: float) -> None:
        e, eq = self.e, self.equipo
        r_pac = resistencia_si(self.paciente.r * self.factor_r)
        c_pac = complacencia_si(self.paciente.c)

        # --- Mezclador y reservorio
        p_res_abs = e.n_res * R_UNIV * T_GAS / self.v_res
        x_res = self.x_res

        n_aire = n_o2 = 0.0
        if act.vaire:
            p_reg = min(eq.regulador_aire_bar * BAR, self.red_aire)
            n_aire = flujo_molar_orificio(PATM + p_reg, p_res_abs, eq.oido_aire_mm / 1000, X_O2_AIRE)
        if act.vo2:
            p_reg = min(eq.regulador_o2_bar * BAR, self.red_o2)
            n_o2 = flujo_molar_orificio(PATM + p_reg, p_res_abs, eq.oido_o2_mm / 1000, 1.0)

        p_circ_abs = PATM + e.paw
        n_insp = 0.0
        if act.vinsp:
            n_insp = flujo_molar_orificio(p_res_abs, p_circ_abs, eq.orificio_inspiratorio_mm / 1000, x_res)

        exceso = p_res_abs - PATM - eq.alivio_reservorio_bar * BAR
        n_alivio = G_ALIVIO_RESERVORIO * exceso * PATM / (R_UNIV * T_GAS) if exceso > 0 else 0.0

        n_sal = n_insp + n_alivio
        e.n_res += (n_aire + n_o2 - n_sal) * h
        e.n_o2_res += (n_aire * X_O2_AIRE + n_o2 - n_sal * x_res) * h
        e.n_res = max(e.n_res, 1e-9)
        e.n_o2_res = min(max(e.n_o2_res, 0.0), e.n_res)
        e.n_aire_total += n_aire * h
        e.n_o2_total += n_o2 * h
        e.n_alivio_res_total += n_alivio * h

        # --- Línea piloto
        objetivo = act.piloto / 255.0 * eq.presion_max_piloto_cmh2o * CMH2O
        e.p_piloto += (objetivo - e.p_piloto) * h / TAU_PILOTO

        # --- Circuito y paciente
        q_insp = n_insp * R_UNIV * T_GAS / p_circ_abs
        q_esp = max(0.0, e.paw - e.p_piloto) / R_ESPIRATORIA
        q_alivio = 0.0
        if eq.alivio_circuito_cmh2o is not None:
            q_alivio = max(0.0, e.paw - eq.alivio_circuito_cmh2o * CMH2O) / R_ALIVIO_CIRCUITO

        p_alv = e.v_pulmon / c_pac
        if self.flujo_impuesto is not None:
            # Jeringa virtual: el flujo por el sensor lo impone el banco.
            q_paciente = 0.0
            q_sensor = self.flujo_impuesto
            q_fuga = 0.0
            e.paw = 0.0
        else:
            if self.desconectado:
                q_paciente = -p_alv / r_pac              # el pulmón se vacía al ambiente
                q_fuga = e.paw / R_DESCONEXION           # el circuito sale al ambiente
                q_sensor = q_fuga
            else:
                q_paciente = (e.paw - p_alv) / r_pac
                q_fuga = e.paw / self.r_fuga if self.r_fuga else 0.0
                q_sensor = q_paciente + q_fuga
            e.paw += (q_insp - q_esp - q_alivio - q_sensor) * h / C_CIRCUITO
            e.v_pulmon += q_paciente * h

        # --- Composición en la rama inspiratoria
        if q_insp > 0:
            e.x_linea += (x_res - e.x_linea) * min(1.0, q_insp * h / V_LINEA_INSP)

        e.q_insp, e.q_esp, e.q_paciente = q_insp, q_esp, q_paciente
        e.q_sensor, e.q_fuga, e.q_alivio_circ = q_sensor, q_fuga, q_alivio

    # ----------------------------------------------------------- registro

    def verdad(self) -> dict:
        """Valores reales de la simulación, en unidades clínicas."""
        e = self.e
        return {
            "paw": round(e.paw / CMH2O, 3),                       # cmH2O
            "palv": round(self.p_alveolar / CMH2O, 3),            # cmH2O
            "v_pulmon": round(e.v_pulmon / ML, 2),                # mL
            "q_sensor": round(e.q_sensor / L * 60, 3),            # L/min
            "q_paciente": round(e.q_paciente / L * 60, 3),        # L/min
            "q_insp": round(e.q_insp / L * 60, 3),                # L/min
            "q_esp": round(e.q_esp / L * 60, 3),                  # L/min
            "q_fuga": round(e.q_fuga / L * 60, 3),                # L/min
            "p_res": round(self.p_res / 1000, 3),                 # kPa
            "x_res": round(self.x_res, 4),
            "x_linea": round(self.x_sensor(), 4),
            "p_piloto": round(e.p_piloto / CMH2O, 3),             # cmH2O
            "aire_l": round(moles_a_litros_atp(e.n_aire_total), 3),
            "o2_l": round(moles_a_litros_atp(e.n_o2_total), 3),
        }
