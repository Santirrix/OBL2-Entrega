#!/usr/bin/env python3
# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
# Obligatorio 2, Opción A – Fase 1: dimensionado clínico y neumático.
"""
Calcula los ocho valores físicos de `equipo.json` a partir de los rangos
clínicos y de los criterios de diseño, y verifica cada uno.

    python dimensionado.py
    python dimensionado.py --volumen-medido 0.95     # volumen interno real del termo
    python dimensionado.py --oido 1.6                # mecha/oído que se consiga
    python dimensionado.py --orificio 2.80           # evaluar un orificio dado

Qué hace y qué NO hace
----------------------
* Reimplementa (copia, no importa) las ecuaciones y constantes físicas del banco
  (`banco_lib/constantes.py`, `simulacion.py`, `sensores.py`). En este proyecto el
  banco hace de planta: sus ecuaciones son iguales para todos los grupos y para la
  evaluación, igual que una hoja de datos.
* NO usa los pacientes publicados (sano, sdra, epoc) ni las desviaciones de ningún
  juego de sensores (lote01 u otro). Los pacientes son una grilla genérica que sale
  de los rangos de diseño y de la estrategia protectora (D-009); los sensores se
  toman con su curva nominal y la tolerancia de peor caso.
* El modelo de inspiración es una simplificación (ver `inspiracion()`); la
  confirmación con el simulador real del banco está en `verificacion_banco.py`.

Los números entre paréntesis (D-0xx) remiten a `Diseño/registro_decisiones_ia.md`.
Todo lo marcado "supuesto" no sale de la consigna, el manual, el banco ni RMVS001.

Sale con código 1 si algún chequeo falla.
"""
from __future__ import annotations

import argparse
import math
import sys

# =============================================================================
# 1. Constantes físicas del banco (copiadas de banco_lib/constantes.py,
#    simulacion.py y sensores.py; no se importan).
# =============================================================================
PATM = 101325.0          # Pa
T_GAS = 293.15           # K
R_UNIV = 8.314462        # J/(mol·K)
GAMMA = 1.4
CD_ORIFICIO = 0.8
M_O2 = 0.031999          # kg/mol
M_AIRE = 0.028965
X_O2_AIRE = 0.2095
M_RESTO = (M_AIRE - X_O2_AIRE * M_O2) / (1 - X_O2_AIRE)
CMH2O = 98.0665          # Pa
BAR = 1.0e5              # Pa

C_CIRCUITO_ML = 1.5            # mL/cmH2O        (simulacion.C_CIRCUITO)
R_ESPIRATORIA = 5.0            # cmH2O/(L/s)     (simulacion.R_ESPIRATORIA)
R_ALIVIO_CIRCUITO = 1.0        # cmH2O/(L/s)     (simulacion.R_ALIVIO_CIRCUITO)
G_ALIVIO_RESERVORIO = 1.0e-7   # m3/(s·Pa)       (simulacion.G_ALIVIO_RESERVORIO)
RED_BAR = 3.5                  # bar, red de gases del banco (Simulador.__init__)
PASO = 0.00025                 # s, paso de integración (simulacion.PASO_INTERNO)
TICK = 0.010                   # s

# Sensores: curva nominal y tolerancia (sensores.py). No se usa ningún juego concreto.
DP_MAX_PA = 500.0              # SDP810, saturación
A_FLUJO, B_FLUJO = 1.5, 0.019  # ΔP = a·Q + b·(ρ/ρaire)·Q·|Q|, Q en L/min
TOL_FLUJO = 0.05               # a y b varían ±5 % entre juegos
MV_TOPE = 4900.0               # recorte de paw_mv y pres_mv
CERO_PRES_MV = 25.0            # MPX5100DP, error de cero ±25 mV
CERO_PAW_MV = 30.0             # MPX5010DP, error de cero ±30 mV

# =============================================================================
# 2. Entradas de diseño (rangos clínicos y criterios). Editables.
# =============================================================================
VT_MIN_ML, VT_MAX_ML = 100, 600       # D-024 (mínimo), D-002 (máximo)
PLIM_MAX = 70                         # cmH2O, D-003
PEEP_MIN, PEEP_MAX = 5, 20            # D-005
F_MIN, F_MAX = 6, 30                  # rpm, D-004 / D-007
IE_MAX = 3                            # I:E 1:3 -> Ti mínimo, D-004
MESETA_MAX = 30                       # cmH2O, regla A de D-009

# Grilla genérica de pacientes (D-009). R 5–50 y C 10 cubren los pulmones de
# ensayo de RMVS App. B; C hasta 100 es supuesto. PEEP en el rango de D-005.
GRILLA_R = (5, 10, 15, 20, 30, 40, 50)
GRILLA_C = (10, 15, 20, 30, 40, 50, 60, 80, 100)
GRILLA_PEEP = (5, 10, 20)

BANDA_BAJA_BAR, BANDA_ALTA_BAR = 0.6, 0.8   # banda del reservorio en el firmware, D-015
MARGEN_ALIVIO_RES_BAR = 0.065               # tope de banda -> alivio: 0,05 en D-015; 0,065 desde el 20/11 (D-063)
TOL_ALIVIO = 0.05                           # tolerancia de apertura de los alivios comerciales, ±5 % (D-063, D-064):
                                            # Generant VRV (2–150 psig) y Circle Seal serie 500 (> 1 psi)
P_RES_MAX_SIM_BAR = 0.818                   # máximo normal del reservorio, verificacion_banco.py (D-052)
MARGEN_RED_BAR = 1.0                        # regulador por debajo de la red, D-019 (supuesto)
PASO_REGULADOR_BAR = 0.1                    # graduación del regulador (supuesto)
VOLUMEN_NOMINAL_L = 1.0                     # termo de 1 L, D-015 (reemplazar por el medido)
OIDO_MM = 1.70                              # mecha estándar sobre oído de 0,8 mm, D-016
Q_LINEA_OBJETIVO = 75.0                     # L/min atm por línea con termo de 1 L, D-015
PAUSA_MIN_S = 0.050                         # pausa mínima en la esquina, D-013 (supuesto)
PAUSA_PULSADO_S = 0.150                     # pausa en el modo pulsado, D-027 (supuesto)
MARGEN_SDP = 0.84                           # pico <= 84 % de la saturación, D-014 (supuesto)
GRILLA_ORIFICIO_MM = [round(2.50 + 0.05 * i, 2) for i in range(15)]   # 2,50 … 3,20
MARGEN_PILOTO = 5                           # cmH2O sobre Plím máx., D-020
Q_RAMPA_LMIN = 90.0                         # rampa del piloto en la espiración, D-025 (supuesto)
VOLUMEN_MIN_L = 1.0                         # reservorio: la consigna sugiere al menos 1 L (C p. 7)
LIMITE_ALIVIO_CIRC = 80                     # cmH2O, RMVS Vent 3d y App. B
PLIM_MARGEN_ALIVIO = 2.0                    # cmH2O: apertura mínima del alivio sobre Plím máx. (supuesto, D-064)
MARGEN_PRUEBA_ALIVIO = 1.0                  # cmH2O bajo 80 en la prueba ocluida, D-021 (supuesto)
RESOL_PEEP_MAX = 0.5                        # cmH2O por cuenta del piloto (supuesto)

# =============================================================================
# 3. Física (misma forma que simulacion.py)
# =============================================================================
R_CRIT = (2 / (GAMMA + 1)) ** (GAMMA / (GAMMA - 1))   # 0,528


def masa_molar(x_o2: float) -> float:
    x_o2 = min(max(x_o2, X_O2_AIRE), 1.0)
    return x_o2 * M_O2 + (1 - x_o2) * M_RESTO


def flujo_molar(p1: float, p2: float, d_m: float, x_o2: float) -> float:
    """mol/s por un orificio (compresible; estrangulado si p2/p1 <= 0,528)."""
    if p1 <= p2 or d_m <= 0:
        return 0.0
    area = math.pi * d_m * d_m / 4
    m = masa_molar(x_o2)
    r = p2 / p1
    g = GAMMA
    if r <= R_CRIT:
        mf = CD_ORIFICIO * area * p1 * math.sqrt(g * m / (R_UNIV * T_GAS)) \
            * (2 / (g + 1)) ** ((g + 1) / (2 * (g - 1)))
    else:
        termino = r ** (2 / g) - r ** ((g + 1) / g)
        mf = CD_ORIFICIO * area * p1 * math.sqrt(
            2 * g * m / ((g - 1) * R_UNIV * T_GAS) * max(termino, 0.0))
    return mf / m


def lpm_atm(n_mol_s: float) -> float:
    """mol/s -> L/min referidos a presión atmosférica."""
    return n_mol_s * R_UNIV * T_GAS / PATM * 1000 * 60


def q_linea(oido_mm: float, preg_bar: float, p_res_bar: float, x: float) -> float:
    """Caudal de una línea del mezclador (L/min atm)."""
    return lpm_atm(flujo_molar(PATM + preg_bar * BAR, PATM + p_res_bar * BAR, oido_mm / 1000, x))


def q_saturacion_sdp(x: float) -> float:
    """Flujo (L/min) que satura el SDP810 en el peor juego (a y b +5 %)."""
    a = A_FLUJO * (1 + TOL_FLUJO)
    b = B_FLUJO * (1 + TOL_FLUJO) * masa_molar(x) / M_AIRE
    return (-a + math.sqrt(a * a + 4 * b * DP_MAX_PA)) / (2 * b)


def pres_saturacion_bar() -> float:
    """Presión del reservorio a la que el MPX5100DP llega al tope, peor error de cero."""
    kpa = (MV_TOPE - CERO_PRES_MV - 5000 * 0.04) / (5000 * 0.009)
    return kpa / 100


def paw_saturacion_cmh2o() -> float:
    kpa = (MV_TOPE - CERO_PAW_MV - 5000 * 0.04) / (5000 * 0.09)
    return kpa * 1000 / CMH2O


# =============================================================================
# 4. Pacientes y demandas (patient-independent)
# =============================================================================
def pacientes():
    """Grilla genérica con Vt y f elegidos por las reglas de D-009.

    Vt = min(Vt máx, C·(meseta máx − PEEP))      regla A (meseta < 30)
    f  = min(f máx, floor(15/τ_esp))              regla D: Te >= 3τ con I:E 1:3
         (Te = 0,75·60/f >= 3τ  ->  f <= 15/τ),  τ_esp = (R + 5)·C
    Ti = 60/f/4 (I:E 1:3, el Ti más corto para esa f).
    Se descartan solo los casos con Vt < Vt mín (D-024). Si 15/τ da menos que la f
    mínima, se ventila con f = 6 aceptando auto-PEEP (D-007; verificacion_banco.py la mide).
    """
    for r in GRILLA_R:
        for c in GRILLA_C:
            for peep in GRILLA_PEEP:
                vt = min(VT_MAX_ML, c * (MESETA_MAX - peep))
                if vt < VT_MIN_ML:
                    continue
                tau = (r + R_ESPIRATORIA) * c / 1000
                f = max(F_MIN, min(F_MAX, math.floor(15 / tau)))
                yield r, c, peep, vt, f, 60 / f / (1 + IE_MAX)


def volumen_minuto_diseno() -> float:
    """D-012: lo que el reservorio entrega por minuto en la cota extrema (L/min atm)."""
    por_ciclo_ml = VT_MAX_ML + C_CIRCUITO_ML * (PLIM_MAX - PEEP_MIN)
    return por_ciclo_ml * F_MAX / 1000 * (1 + PLIM_MAX * CMH2O / PATM)


# =============================================================================
# 5. Modelo de una inspiración
# =============================================================================
def inspiracion(d_orif_mm, vol_l, oido_mm, preg_bar, x, r, c, peep, vt_ml,
                plim=PLIM_MAX, tmax=3.0):
    """Entrega de un Vt con `vinsp` abierta de corrido.

    Simplificaciones (respecto de simulacion.py):
      * el reservorio arranca en el tope de la banda y la línea del gas `x`
        (O2 puro o aire) repone mientras está por debajo del tope;
      * el pulmón arranca en PEEP y la válvula espiratoria está cerrada;
      * se corta al completar el Vt o si paw supera Plím (caso para pulsar, D-018).
    Devuelve: t (s), vol entregado (mL), pico (L/min), p_res mínima (bar).
    """
    v_res = vol_l * 1e-3
    tope_abs = PATM + BANDA_ALTA_BAR * BAR
    n = tope_abs * v_res / (R_UNIV * T_GAS)
    d = d_orif_mm / 1000
    d_oido = oido_mm / 1000
    p_linea = PATM + preg_bar * BAR
    cc = C_CIRCUITO_ML * 1e-6 / CMH2O
    cp = c * 1e-6 / CMH2O
    rp = r * CMH2O / 1e-3
    h = PASO
    paw = peep * CMH2O
    v = cp * paw
    v0 = v
    meta = vt_ml * 1e-6
    t = 0.0
    pico = 0.0
    pmin = tope_abs
    k = R_UNIV * T_GAS
    while v - v0 < meta and t < tmax:
        pres = n * k / v_res
        n_in = flujo_molar(p_linea, pres, d_oido, x) if pres < tope_abs else 0.0
        n_out = flujo_molar(pres, PATM + paw, d, x)
        n += (n_in - n_out) * h
        qi = n_out * k / (PATM + paw)
        qp = (paw - v / cp) / rp
        paw += (qi - qp) * h / cc
        v += qp * h
        t += h
        if qp > pico:
            pico = qp
        if pres < pmin:
            pmin = pres
        if paw > plim * CMH2O:
            break
    return t, (v - v0) * 1e6, pico * 60e3, (pmin - PATM) / BAR


def evaluar_orificio(d_mm, vol_l, oido_mm, preg_bar):
    """Holgura de pausa (D-013) y margen de pico (D-014) en toda la grilla."""
    holgura = math.inf
    peor = None
    pmin = math.inf
    n_pulsar = 0
    inviables = []
    for r, c, peep, vt, f, ti in pacientes():
        for x in (1.0, X_O2_AIRE):
            t, vol, _, pr = inspiracion(d_mm, vol_l, oido_mm, preg_bar, x, r, c, peep, vt)
            pmin = min(pmin, pr)
            if vol < vt - 1:
                # Llega a Plím antes de completar el Vt: el firmware pulsa (D-018).
                # Es viable si el Vt repartido en Ti − 150 ms (D-027) no supera Plím.
                n_pulsar += 1
                q_l_s = vt / 1000 / (ti - PAUSA_PULSADO_S)
                if peep + vt / c + r * q_l_s > PLIM_MAX:
                    inviables.append((r, c, peep, vt, f))
                continue
            hg = (ti - PAUSA_MIN_S) - t
            if hg < holgura:
                holgura = hg
                peor = (r, c, peep, vt, f, "O2" if x == 1.0 else "aire", t)
    margen_pico = math.inf
    peor_pico = None
    for x in (X_O2_AIRE, 1.0):
        limite = MARGEN_SDP * q_saturacion_sdp(x)
        pk = 0.0
        for r in GRILLA_R:
            for c in GRILLA_C:
                _, _, p, _ = inspiracion(d_mm, vol_l, oido_mm, preg_bar, x, r, c, PEEP_MIN, VT_MAX_ML)
                pk = max(pk, p)
        if limite - pk < margen_pico:
            margen_pico = limite - pk
            peor_pico = ("O2" if x == 1.0 else "aire", pk, limite)
    return dict(holgura=holgura, peor=peor, margen_pico=margen_pico, peor_pico=peor_pico,
                pmin=pmin, n_pulsar=n_pulsar, inviables=inviables)


def paw_ocluido(d_orif_mm, p_res_bar, alivio_cmh2o, piloto_cmh2o, x=None):
    """Prueba de alivio (RMVS App. B): paciente ocluido, vinsp abierta, piloto en 255.

    Equilibrio: q_insp(paw) = (paw − piloto)/R_esp + (paw − alivio)/R_alivio.
    Se resuelve por bisección (q_insp baja al subir paw). Sin `x`, devuelve el peor
    de aire y O2 (el aire, más liviano, pasa más flujo; R-14).
    """
    if x is None:
        return max(paw_ocluido(d_orif_mm, p_res_bar, alivio_cmh2o, piloto_cmh2o, g) for g in (X_O2_AIRE, 1.0))
    p_res_abs = PATM + p_res_bar * BAR

    def exceso(paw):
        n = flujo_molar(p_res_abs, PATM + paw * CMH2O, d_orif_mm / 1000, x)
        q = n * R_UNIV * T_GAS / (PATM + paw * CMH2O) * 1000        # L/s
        sale = max(0.0, paw - piloto_cmh2o) / R_ESPIRATORIA + max(0.0, paw - alivio_cmh2o) / R_ALIVIO_CIRCUITO
        return q - sale

    lo, hi = 0.0, p_res_bar * BAR / CMH2O
    for _ in range(80):
        mid = (lo + hi) / 2
        if exceso(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# =============================================================================
# 6. Dimensionado
# =============================================================================
def ceil_paso(x, paso):
    return math.ceil(round(x / paso, 9)) * paso


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    def positivo(texto):
        v = float(texto)
        if v <= 0:
            raise argparse.ArgumentTypeError("tiene que ser mayor que 0")
        return v

    ap.add_argument("--volumen-medido", type=positivo, metavar="L",
                    help=f"volumen interno real del reservorio (por defecto {VOLUMEN_NOMINAL_L} L nominal)")
    ap.add_argument("--oido", type=positivo, metavar="MM",
                    help=f"diámetro de los oídos (por defecto {OIDO_MM} mm)")
    ap.add_argument("--orificio", type=positivo, metavar="MM",
                    help="evaluar este orificio inspiratorio en lugar de buscarlo")
    a = ap.parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):      # consola de Windows (cp1252)
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass

    vol_l = a.volumen_medido if a.volumen_medido is not None else VOLUMEN_NOMINAL_L
    oido = a.oido if a.oido is not None else OIDO_MM
    chequeos = []      # (descripción, ok, detalle, tipo)
    informativo = []

    def chequear(desc, ok, detalle, tipo="verificación"):
        """tipo "verificación": puede fallar con otras entradas. "construcción": se cumple
        por cómo se calcula el valor; queda como control de consistencia (R-13)."""
        chequeos.append((desc, bool(ok), detalle, tipo))

    # --- Demandas
    vmin = volumen_minuto_diseno()

    # --- Reguladores (D-019): estrangulado hasta el tope de la banda
    preg_min = (PATM + BANDA_ALTA_BAR * BAR) / R_CRIT - PATM
    preg = round(ceil_paso(preg_min / BAR, PASO_REGULADOR_BAR), 2)
    relacion = (PATM + BANDA_ALTA_BAR * BAR) / (PATM + preg * BAR)
    chequear("Regulador: flujo estrangulado en el tope de la banda",
             relacion <= R_CRIT, f"p_res/p_reg = {relacion:.3f} <= {R_CRIT:.3f}", "construcción")
    chequear("Regulador por debajo de la red",
             preg <= RED_BAR - MARGEN_RED_BAR + 1e-9,
             f"{preg} bar <= {RED_BAR} − {MARGEN_RED_BAR} bar")

    # --- Oídos (D-016)
    def d_exacto(x):
        q1 = q_linea(1.0, preg, BANDA_ALTA_BAR, x)   # 1 mm, estrangulado: q ∝ d²
        return math.sqrt(Q_LINEA_OBJETIVO / q1)
    d_ex_aire, d_ex_o2 = d_exacto(X_O2_AIRE), d_exacto(1.0)
    q_aire = q_linea(oido, preg, BANDA_ALTA_BAR, X_O2_AIRE)
    q_o2 = q_linea(oido, preg, BANDA_ALTA_BAR, 1.0)
    chequear("Cada línea supera el volumen minuto de diseño (D-012)",
             min(q_aire, q_o2) >= vmin,
             f"aire {q_aire:.1f}, O2 {q_o2:.1f} >= {vmin:.1f} L/min")

    # --- Alivio del reservorio (D-015)
    alivio_res = round(BANDA_ALTA_BAR + MARGEN_ALIVIO_RES_BAR, 3)
    q_max_m3s = max(q_aire, q_o2) / 60 / 1000        # m3/s a Patm
    sobre = q_max_m3s / G_ALIVIO_RESERVORIO / BAR    # exceso de equilibrio (bar)
    p_trabada = alivio_res + sobre
    p_sat = pres_saturacion_bar()
    chequear("Alivio del reservorio por encima de la banda", alivio_res > BANDA_ALTA_BAR,
             f"{alivio_res} > {BANDA_ALTA_BAR} bar", "construcción")
    # Tolerancia de la válvula real (D-052, D-063): ni abre en servicio normal ni deja saturar.
    res_baja, res_alta = alivio_res * (1 - TOL_ALIVIO), alivio_res * (1 + TOL_ALIVIO)
    chequear("Alivio del reservorio con −5 %: no abre en servicio normal (D-052, D-063)",
             res_baja > P_RES_MAX_SIM_BAR, f"{res_baja:.3f} > {P_RES_MAX_SIM_BAR} bar (máximo en el simulador)")
    chequear("Alivio del reservorio con +5 %, línea trabada: el MPX5100DP no satura (D-052, D-063)",
             res_alta + sobre < p_sat, f"{res_alta:.3f} + {sobre:.3f} = {res_alta + sobre:.3f} < {p_sat:.3f} bar")
    chequear("Reservorio de al menos 1 L (sugerencia de la consigna, C p. 7; D-015)",
             vol_l >= VOLUMEN_MIN_L, f"{vol_l:g} L >= {VOLUMEN_MIN_L:g} L")
    chequear("Línea trabada abierta: el MPX5100DP no satura",
             p_trabada < p_sat, f"{alivio_res} + {sobre:.3f} = {p_trabada:.3f} < {p_sat:.3f} bar")
    # Reservorio isotérmico: dp/dt = q_atm·Patm/V (sin consumo, peor caso para pasarse).
    sube_tick = q_max_m3s * PATM / (vol_l * 1e-3) * TICK / BAR
    chequear("Subida por tick menor que el margen banda–alivio (supuesto, ver verificacion_banco.py)",
             sube_tick < MARGEN_ALIVIO_RES_BAR,
             f"{sube_tick:.4f} bar/tick < {MARGEN_ALIVIO_RES_BAR} bar")

    # --- Orificio inspiratorio (D-017): el más chico que cumple la pausa mínima
    print(f"Buscando orificio inspiratorio (reservorio {vol_l} L, oídos {oido} mm, "
          f"regulador {preg} bar)…", file=sys.stderr)
    busqueda = []
    candidatos = [a.orificio] if a.orificio else GRILLA_ORIFICIO_MM
    orif, ev = None, None
    for d in candidatos:
        e = evaluar_orificio(d, vol_l, oido, preg)
        busqueda.append((d, e))
        print(f"  {d:.2f} mm: holgura de pausa {e['holgura'] * 1000:+.0f} ms, "
              f"margen de pico {e['margen_pico']:+.1f} L/min", file=sys.stderr)
        if a.orificio or e["holgura"] >= 0:
            orif, ev = d, e
            break
        if e["margen_pico"] < 0:
            break
    if orif is None:
        orif, ev = busqueda[-1]
        chequear("Existe un orificio que cumple la pausa mínima en la esquina", False,
                 f"ninguno entre {GRILLA_ORIFICIO_MM[0]} y {busqueda[-1][0]} mm")
    pr = ev["peor"]
    chequear("Pausa mínima en el peor caso de la esquina (D-013)", ev["holgura"] >= 0,
             f"pausa {(PAUSA_MIN_S + ev['holgura']) * 1000:.0f} ms >= {PAUSA_MIN_S * 1000:.0f} ms "
             f"(R{pr[0]} C{pr[1]} PEEP {pr[2]}, Vt {pr[3]}, f {pr[4]}, {pr[5]})")
    gpk, pk, lim = ev["peor_pico"]
    chequear("Pico de flujo bajo el 84 % de la saturación del SDP810 (D-014)",
             ev["margen_pico"] >= 0, f"{gpk}: pico {pk:.1f} <= {lim:.1f} L/min")
    chequear("Casos que llegan a Plím: viables pulsando vinsp (D-018)", not ev["inviables"],
             f"{ev['n_pulsar']} casos a pulsar, {len(ev['inviables'])} inviables")
    informativo.append(f"p_res mínima en la inspiración extrema (modelo simplificado): {ev['pmin']:.2f} bar; "
                       "con el simulador del banco, ver verificacion_banco.py")

    # --- Piloto (D-020)
    piloto = PLIM_MAX + MARGEN_PILOTO
    resol = piloto / 255
    chequear("Resolución de PEEP por cuenta del piloto", resol <= RESOL_PEEP_MAX,
             f"{resol:.2f} cmH2O/cuenta <= {RESOL_PEEP_MAX}", "construcción")
    chequear("Piloto cubre la PEEP máxima", piloto > PEEP_MAX, f"{piloto} > {PEEP_MAX}", "construcción")

    # --- Pico espiratorio (D-025): sin rampa, el primer flujo es (meseta − PEEP)/(R + R_esp)
    sin_rampa = max(vt / c / (r + R_ESPIRATORIA) * 60 for r, c, peep, vt, f, ti in pacientes())
    lim_esp = MARGEN_SDP * min(q_saturacion_sdp(X_O2_AIRE), q_saturacion_sdp(1.0))
    chequear("Rampa del piloto: flujo espiratorio limitado bajo el 84 % de la saturación (D-025)",
             Q_RAMPA_LMIN <= lim_esp, f"{Q_RAMPA_LMIN:g} <= {lim_esp:.1f} L/min "
             f"(piloto = paw − {Q_RAMPA_LMIN / 60 * R_ESPIRATORIA:.1f} cmH2O)", "construcción")
    informativo.append(f"Pico espiratorio sin rampa, estimado en la grilla como (Vt/C)/(R + R_esp): "
                       f"hasta {sin_rampa:.0f} L/min (límite {lim_esp:.1f}); con rampa, verificacion_banco.py")

    # --- Alivio del circuito (D-021, D-064): el mayor entero que, con +5 % de tolerancia, abre
    # a 80 cmH2O o menos (Vent 3d) y cuya prueba ocluida cumple
    alivio_circ, paw_ocl = None, None
    tope_tol = math.floor(LIMITE_ALIVIO_CIRC / (1 + TOL_ALIVIO))
    for cand in range(tope_tol, piloto, -1):
        p = paw_ocluido(orif, p_trabada, cand, piloto)
        if p <= LIMITE_ALIVIO_CIRC - MARGEN_PRUEBA_ALIVIO:
            alivio_circ, paw_ocl = cand, p
            break
    if alivio_circ is None:
        alivio_circ = piloto + 1
        paw_ocl = paw_ocluido(orif, p_trabada, alivio_circ, piloto)
    p80 = paw_ocluido(orif, p_trabada, LIMITE_ALIVIO_CIRC, piloto)
    chequear("Prueba ocluida (RMVS App. B), peor de aire y O2: no supera 80 cmH2O",
             paw_ocl <= LIMITE_ALIVIO_CIRC, f"{paw_ocl:.2f} cmH2O (con alivio a 80 daría {p80:.2f})")
    chequear("Cadena Plím máx. < piloto < alivio del circuito",
             PLIM_MAX < piloto < alivio_circ, f"{PLIM_MAX} < {piloto} < {alivio_circ}", "construcción")
    chequear("Alivio del circuito con +5 %: abre a 80 cmH2O o menos (Vent 3d, D-064)",
             alivio_circ * (1 + TOL_ALIVIO) <= LIMITE_ALIVIO_CIRC,
             f"{alivio_circ} × 1,05 = {alivio_circ * (1 + TOL_ALIVIO):.1f} <= {LIMITE_ALIVIO_CIRC}", "construcción")
    chequear("Alivio del circuito con −5 %: no abre por debajo de Plím máx. + 2 (D-064)",
             alivio_circ * (1 - TOL_ALIVIO) >= PLIM_MAX + PLIM_MARGEN_ALIVIO,
             f"{alivio_circ} × 0,95 = {alivio_circ * (1 - TOL_ALIVIO):.1f} >= {PLIM_MAX + PLIM_MARGEN_ALIVIO:g}")
    chequear("El MPX5010DP ve la sobrepresión", paw_saturacion_cmh2o() > paw_ocl,
             f"satura en {paw_saturacion_cmh2o():.0f} > {paw_ocl:.1f} cmH2O")

    # =========================================================================
    # 7. Salida
    # =========================================================================
    filas = [
        ("regulador_aire_bar", f"{preg:g}",
         f"estrangulado hasta {BANDA_ALTA_BAR} bar: >= {preg_min / BAR:.2f} bar, "
         f"redondeado a {PASO_REGULADOR_BAR} (D-019)"),
        ("regulador_o2_bar", f"{preg:g}", "igual al de aire (D-019, supuesto)"),
        ("oido_aire_mm", f"{oido:g}",
         f"mecha estándar; exacto para {Q_LINEA_OBJETIVO:g} L/min: {d_ex_aire:.2f} mm -> {q_aire:.1f} L/min (D-016)"),
        ("oido_o2_mm", f"{oido:g}",
         f"misma mecha; exacto {d_ex_o2:.2f} mm -> {q_o2:.1f} L/min (D-016)"),
        ("volumen_reservorio_l", f"{vol_l:g}",
         "medido" if a.volumen_medido else "nominal del termo, reemplazar por el medido (D-015)"),
        ("alivio_reservorio_bar", f"{alivio_res:g}",
         f"tope de banda {BANDA_ALTA_BAR} + {MARGEN_ALIVIO_RES_BAR}: ±5 % entre {P_RES_MAX_SIM_BAR} y la saturación (D-063)"),
        ("orificio_inspiratorio_mm", f"{orif:g}",
         ("dado por --orificio" if a.orificio else
          "el menor de la grilla con pausa >= 50 ms en la esquina") + " (D-017)"),
        ("presion_max_piloto_cmh2o", f"{piloto:g}",
         f"Plím máx. {PLIM_MAX} + {MARGEN_PILOTO}; {resol:.2f} cmH2O/cuenta (D-020)"),
        ("alivio_circuito_cmh2o", f"{alivio_circ:g}",
         f"mayor entero que con +5 % abre a <= {LIMITE_ALIVIO_CIRC} y ocluida <= {LIMITE_ALIVIO_CIRC - MARGEN_PRUEBA_ALIVIO:g} (D-064)"),
    ]

    print()
    print(f"Demandas: volumen minuto de diseño {vmin:.1f} L/min atm (D-012); "
          f"saturación SDP810 peor juego: aire {q_saturacion_sdp(X_O2_AIRE):.1f}, "
          f"O2 {q_saturacion_sdp(1.0):.1f} L/min")
    print(f"Firmware: reponer bajo {BANDA_ALTA_BAR} bar (D-022), pausa mínima {PAUSA_MIN_S * 1000:.0f} ms "
          f"(D-013), pulsar vinsp con R alta en Ti − {PAUSA_PULSADO_S * 1000:.0f} ms (D-018, D-027), "
          f"corte predictivo en Plím (D-026), rampa del piloto (D-025), falla de gas por llenado (D-028)")
    print()
    w1 = max(len(f[0]) for f in filas)
    w2 = max(len(f[1]) for f in filas)
    print(f"{'parámetro':<{w1}}  {'valor':>{w2}}  criterio")
    print(f"{'-' * w1}  {'-' * w2}  {'-' * 40}")
    for p, v, c in filas:
        print(f"{p:<{w1}}  {v:>{w2}}  {c}")

    for tipo, titulo in (("verificación", "Chequeos de verificación (pueden fallar con otras entradas)"),
                         ("construcción", "Chequeos de construcción (se cumplen por cómo se calcula el valor)")):
        print()
        print(titulo)
        for desc, ok, det, t in chequeos:
            if t == tipo:
                print(f"  [{'OK   ' if ok else 'FALLA'}] {desc}: {det}")
    print()
    print("Informativo")
    for linea in informativo:
        print(f"  {linea}")

    fallas = [c for c in chequeos if not c[1]]
    n_ver = sum(c[3] == "verificación" for c in chequeos)
    if fallas:
        print(f"\nAVISO: {len(fallas)} chequeo(s) no se cumplen. Revisar antes de usar estos valores.")
        return 1
    print(f"\nSe cumplen los {n_ver} chequeos de verificación y los {len(chequeos) - n_ver} de construcción "
          "(con el modelo simplificado; confirmar con verificacion_banco.py).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
