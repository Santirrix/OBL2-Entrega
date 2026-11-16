# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
"""
Modelos de los sensores de referencia (sección 3.3 del manual).

Cada juego de sensores (--sensores <nombre>) fija pequeñas diferencias propias
de cada sensor: la curva del sensor de flujo, el error de cero de los
transductores analógicos y la sensibilidad de la celda de oxígeno. El mismo
nombre reproduce siempre los mismos sensores.
"""

from __future__ import annotations

import hashlib
import math
import random

from .constantes import CMH2O, L, M_AIRE, PATM, masa_molar

ESCALA_DP = 60            # cuentas por Pa (SDP810-500Pa)
DP_MAX_PA = 500.0
# Curva nominal del sensor de flujo de orificio variable: ΔP = a·Q + b·(ρ/ρaire)·Q·|Q|,
# con Q en L/min y ΔP en Pa.
A_NOMINAL = 1.5
B_NOMINAL = 0.019
T90_CELDA = 12.0          # s
TAU_CELDA = T90_CELDA / math.log(10)


def _semilla(texto: str) -> int:
    return int.from_bytes(hashlib.sha256(texto.encode("utf-8")).digest()[:8], "big")


class JuegoSensores:
    def __init__(self, nombre: str, semilla_ruido: int | None = None):
        self.nombre = nombre
        rng = random.Random(_semilla("juego:" + nombre))
        self.a = A_NOMINAL * rng.uniform(0.95, 1.05)
        self.b = B_NOMINAL * rng.uniform(0.95, 1.05)
        self.dp_cero_pa = rng.uniform(-0.3, 0.3)
        self.paw_cero_mv = rng.uniform(-30.0, 30.0)
        self.pres_cero_mv = rng.uniform(-25.0, 25.0)
        self.o2_aire_uv = rng.uniform(9000.0, 13000.0)
        self.ruido = random.Random(semilla_ruido)
        self.fraccion_celda = None   # estado de la celda (respuesta lenta)

    def delta_p(self, q_l_min: float, x_o2: float) -> float:
        """Presión diferencial real (Pa) del sensor de flujo para un flujo dado."""
        rho_rel = masa_molar(x_o2) / M_AIRE
        return self.a * q_l_min + self.b * rho_rel * q_l_min * abs(q_l_min)

    def leer(self, sim, dt: float) -> list:
        """Devuelve los campos de la trama S (sin el tick): dp, paw_mv, pres_mv, o2_uv, din."""
        g = self.ruido.gauss

        # Sensor de flujo + SDP810
        q = sim.e.q_sensor / L * 60
        dp = self.delta_p(q, sim.x_sensor()) + self.dp_cero_pa + g(0, 0.2)
        dp = max(-DP_MAX_PA, min(DP_MAX_PA, dp))
        dp_cuentas = int(round(dp * ESCALA_DP))

        # MPX5010DP en la vía aérea
        paw_kpa = sim.e.paw / 1000
        paw_mv = 5000 * (0.09 * paw_kpa + 0.04) + self.paw_cero_mv + g(0, 3)
        paw_mv = int(round(max(0.0, min(4900.0, paw_mv))))

        # MPX5100DP en el reservorio
        pres_kpa = sim.p_res / 1000
        pres_mv = 5000 * (0.009 * pres_kpa + 0.04) + self.pres_cero_mv + g(0, 3)
        pres_mv = int(round(max(0.0, min(4900.0, pres_mv))))

        # Celda galvánica: responde lento a la presión parcial de O2
        x = sim.x_sensor()
        if self.fraccion_celda is None:
            self.fraccion_celda = x
        self.fraccion_celda += (x - self.fraccion_celda) * (1 - math.exp(-dt / TAU_CELDA))
        presion_abs = PATM + (0.0 if sim.flujo_impuesto is not None else sim.e.paw)
        o2_uv = self.o2_aire_uv / 0.2095 * self.fraccion_celda * presion_abs / PATM + g(0, 20)
        o2_uv = int(round(max(0.0, o2_uv)))

        din = 1 if sim.alimentacion else 0
        return [dp_cuentas, paw_mv, pres_mv, o2_uv, din]
