#!/usr/bin/env python3
# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
# Obligatorio 2, Opción A – Fase 1: verificación con el simulador del banco.
"""
Verifica los valores de `equipo.json` y los requisitos que la fase 1 le pasa al
firmware, con el simulador REAL del banco (`banco_lib.simulacion.Simulador`), sin
Arduino, con un controlador mínimo en Python.

    python verificacion_banco.py                    # grilla completa (~2 min)
    python verificacion_banco.py --eventos          # fallas de gas y otros eventos (~4 min)
    python verificacion_banco.py --rmvs             # ensayos de volumen de RMVS App. B
    python verificacion_banco.py --integ rect       # integración por rectángulos
    python verificacion_banco.py --histeresis       # compara el control del reservorio (D-022)
    python verificacion_banco.py --vt400            # error de Vt con 400 mL (RMVS Vent 7a)
    python verificacion_banco.py --equipo otro.json

Qué es y qué no es
------------------
* Importa el simulador del banco y lo maneja tick a tick; **no modifica banco_pruebas**.
  Solo fija el estado inicial (reservorio lleno en el tope de la banda con el gas de la
  corrida) para no esperar el recambio de gas. Los eventos se aplican con
  `banco_lib.escenarios.aplicar_evento`, igual que en el banco.
* El controlador lee la verdad del simulador al inicio de cada tick (como el firmware lee
  la trama S de ese tick); los sensores no intervienen, salvo para la saturación del
  SDP810. La FiO2 intermedia se controla con la fracción real del reservorio, que hace de
  celda de O2 ideal. **No es el firmware del grupo**: ejercita la neumática y los
  requisitos al firmware con lo mínimo:
    - entrega por volumen con corrección ciclo a ciclo, pausa y PEEP por piloto;
    - pulsado de `vinsp` con R alta, repartiendo el Vt en Ti − 150 ms (D-018, D-027);
    - corte predictivo en Plím; vinsp nunca queda 25 ticks cerrada en la entrega (D-026);
    - rampa del piloto al empezar la espiración (D-025);
    - mezclador que repone bajo el tope (D-022) y gestión de falla de gas por velocidad
      de llenado, con sondeo de la línea inactiva y paso a la línea sana (D-028).
* Pacientes: la grilla genérica de D-009 (R 5–50, C 10–100, PEEP 5/10/20, Vt y f elegidos
  por la estrategia protectora) y, en `--eventos`, cinco pacientes genéricos. **No usa**
  sano, sdra, epoc ni lote01.

Sale con código 1 si algún chequeo falla. Los números D-0xx remiten a
`Diseño/registro_decisiones_ia.md`.
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

def _buscar_banco():
    """Sube desde la carpeta del script hasta encontrar banco_pruebas_estudiantes/banco_pruebas
    (funciona desde Diseño/ y desde OBL2 - Entrega/calibracion/)."""
    for d in Path(__file__).resolve().parents:
        cand = d / "banco_pruebas_estudiantes" / "banco_pruebas"
        if (cand / "banco_lib").is_dir():
            return cand
    sys.exit("No se encontró banco_pruebas_estudiantes/banco_pruebas en ninguna carpeta superior")


BANCO = _buscar_banco()
sys.path.insert(0, str(BANCO))
from banco_lib.simulacion import (Simulador, Equipo, Paciente, Actuadores, PASO_INTERNO,  # noqa: E402
                                  R_ESPIRATORIA)
from banco_lib.constantes import PATM, R_UNIV, T_GAS, BAR, CMH2O, L, X_O2_AIRE, masa_molar, M_AIRE  # noqa: E402
from banco_lib import sensores  # noqa: E402
from banco_lib.escenarios import Evento, aplicar_evento  # noqa: E402

TICK = 0.010
TOPE = 0.8 * BAR          # tope de la banda del reservorio (D-015)
BAJA = 0.6 * BAR          # solo para comparar con histéresis (--histeresis, D-022)
PLIM = 70.0               # Plím máximo (D-003)
PAUSA_MIN = 5             # ticks = 50 ms (D-013)
PAUSA_PULSADO = 15        # ticks = 150 ms: en el modo pulsado el Vt se reparte en Ti − 150 ms (D-027)
TICKS_CORTE = 25          # vinsp cerrada 25 ticks en la entrega: por Plím termina, por reparto pulsa (D-026)
GANANCIA_PULSADO = 0.3    # factor de la ganancia de corrección en el modo pulsado (D-027, supuesto)
Q_RAMPA_LMIN = 90.0       # rampa del piloto: limita el flujo por la válvula espiratoria (D-025)
R_ESP = R_ESPIRATORIA / (CMH2O / L)          # 5 cmH2O/(L/s), válvula espiratoria (planta)
DP_RAMPA = Q_RAMPA_LMIN / 60 * R_ESP         # 7,5 cmH2O: piloto = paw − DP_RAMPA
FRAC_DEGRADADA = 0.70     # llenado < 70 % del calibrado -> GAS_FALLA, la línea se sigue usando (D-028)
FRAC_BLOQUEO = 0.30       # llenado < 30 % -> además se bloquea la línea y se pasa a la otra (D-028)
FRAC_NORMAL = 0.90        # llenado >= 90 % -> la línea vuelve a normal (histéresis, D-028)
CONFIRMAR = 2             # mediciones seguidas para cambiar de estado (D-028)
PERIODO_SONDA = 3000      # ticks = 30 s: sondeo de una línea que no se usó (D-028)
LIMITE_ALIVIO_CIRC = 80.0 # RMVS Vent 3d / App. B
VT_MIN, VT_MAX = 100, 600 # D-024, D-002
F_MIN, F_MAX = 6, 30      # D-004, D-007
GASES = (1.0, X_O2_AIRE)


def q_sat_sdp(x):
    """Flujo que satura el SDP810 en el peor juego (a y b +5 %), L/min."""
    a = sensores.A_NOMINAL * 1.05
    b = sensores.B_NOMINAL * 1.05 * masa_molar(x) / M_AIRE
    return (-a + math.sqrt(a * a + 4 * b * sensores.DP_MAX_PA)) / (2 * b)


def gas(x):
    return "O2" if x >= 0.999 else ("aire" if x <= X_O2_AIRE + 1e-3 else f"FiO2 {x * 100:.0f} %")


def prellenar(sim, x, p=TOPE):
    """Reservorio a la presión p con el gas x, y rama inspiratoria con ese gas."""
    n = (PATM + p) * sim.v_res / (R_UNIV * T_GAS)
    sim.e.n_res = n
    sim.e.n_o2_res = n * x
    sim.e.x_linea = x


def calibrar_lineas(eq, ticks=5):
    """Calibración del flujo por línea del mezclador (propiedad del equipo, no del
    paciente): reservorio a 0,6 bar, vinsp cerrada, se abre cada línea `ticks` ticks.
    Devuelve la subida del reservorio por tick (bar/tick) de cada línea."""
    ref = {}
    for linea in ("o2", "aire"):
        sim = Simulador(eq, Paciente("cal", "M", 175, 5, 50))
        prellenar(sim, X_O2_AIRE, 0.6 * BAR)
        act = Actuadores(vo2=int(linea == "o2"), vaire=int(linea == "aire"))
        p0 = sim.p_res
        for _ in range(ticks):
            sim.paso_tick(act, TICK)
        ref[linea] = (sim.p_res - p0) / ticks / BAR
    return ref


def subida_max_tick(eq):
    """Cota del equipo para la subida de paw en un tick con vinsp abierta: circuito
    ocluido, reservorio en el tope, aire (D-026). Se usa antes de haber medido."""
    sim = Simulador(eq, Paciente("ocl", "M", 175, 1e9, 10))
    prellenar(sim, X_O2_AIRE)
    sim.paso_tick(Actuadores(vinsp=1, piloto=255), TICK)
    return sim.e.paw / CMH2O


def otra(linea):
    return "aire" if linea == "o2" else "o2"


def ventilar(eq, r, c, peep, vt, f, fio2, ie=3, ciclos=10, dur=None, eventos=(), plim=PLIM,
             histeresis=False, integ="trap", ganancia=1.0, ref=None, subida0=None):
    """Ventila con I:E 1:ie. `eventos`: lista de (t_aplica_s, Evento, t_revierte_s | None).
    Devuelve dict(ciclos=[...], log=[...], x_res=[...]): una entrada por respiración,
    el registro de cambios de estado del gas y la fracción de O2 del reservorio por tick."""
    sim = Simulador(eq, Paciente("grilla", "M", 175, r, c))
    prellenar(sim, fio2)
    sim.e.paw = peep * CMH2O
    sim.e.v_pulmon = sim.e.paw * (c * 1e-6 / CMH2O)
    act = Actuadores()
    cuentas = lambda p: max(0, min(255, round(p / eq.presion_max_piloto_cmh2o * 255)))
    piloto_peep = cuentas(peep)
    t_ciclo = round(60 / f / TICK)
    t_insp = max(2, round(60 / f / (1 + ie) / TICK))
    n_ticks = round(dur / TICK) if dur else ciclos * t_ciclo
    ref = ref or calibrar_lineas(eq)
    subida_ini = subida0 if subida0 is not None else subida_max_tick(eq)
    pend = sorted(((round(a / TICK), ev, b) for a, ev, b in eventos), key=lambda z: z[0])
    revertir = []
    # Estado del gas (D-028): 0 normal, 1 degradada (GAS_FALLA), 2 bloqueada (GAS_FALLA + paso a la otra).
    estado = {"o2": 0, "aire": 0}
    ult = {"o2": -10**9, "aire": -10**9}
    malos = {"o2": 0, "aire": 0}
    buenos = {"o2": 0, "aire": 0}
    sonda = None
    gas_falla = False
    log = []
    previo = None               # (p_res, línea abierta, vinsp abierta) del tick anterior
    linea_hist = False
    corr = 0.0
    pulsar = False
    salida = []
    x_res = []
    k_glob = 0
    while k_glob < n_ticks:
        v0 = sim.e.v_pulmon
        vol = 0.0               # volumen medido (mL), integrando el flujo del sensor
        qprev = 0.0
        cerro = None
        llego_plim = limitado = False
        objetivo = vt + corr
        subida = subida_ini     # subida de paw en el último tick con vinsp abierta (D-026)
        primera = True
        paw_ant = None
        abierta_ant = False
        cerrada_seg = 0
        meseta = vol_insp = vt_real = None
        k_ini = k_glob
        reg = dict(qmax=0.0, qmin=0.0, pawmax=0.0, presmax=0.0, presmin=9e9, sat=False)
        for k in range(t_ciclo):
            if k_glob >= n_ticks:
                break
            while pend and pend[0][0] <= k_glob:
                _, ev, t_rev = pend.pop(0)
                deshacer = aplicar_evento(sim, ev)
                if t_rev is not None:
                    revertir.append((round(t_rev / TICK), deshacer))
            for z in [z for z in revertir if z[0] <= k_glob]:
                z[1]()
                revertir.remove(z)
            q = sim.e.q_sensor / L * 60            # L/min
            paw = sim.e.paw / CMH2O
            p = sim.p_res
            if 0 < k <= t_insp:
                vol += ((qprev + q) / 2 if integ == "trap" else qprev) / 60 * TICK * 1000
            qprev = q
            if abierta_ant and paw_ant is not None:
                subida = paw - paw_ant
                if primera:
                    subida_ini = max(subida, 0.0)  # la próxima respiración arranca con esta
                    primera = False
            paw_ant = paw

            # --- Gas (D-028): velocidad de llenado del tick anterior (vinsp cerrada, una línea).
            if previo is not None and previo[1] is not None and not previo[2] and not histeresis:
                lin = previo[1]
                frac = (p - previo[0]) / BAR / ref[lin]
                ult[lin] = k_glob
                nivel = 2 if frac < FRAC_BLOQUEO else 1 if frac < FRAC_DEGRADADA else 0 if frac >= FRAC_NORMAL else None
                if nivel is None:
                    malos[lin] = buenos[lin] = 0
                elif nivel:
                    malos[lin] += 1
                    buenos[lin] = 0
                else:
                    buenos[lin] += 1
                    malos[lin] = 0
                if malos[lin] >= CONFIRMAR and nivel and nivel > estado[lin]:
                    estado[lin] = nivel
                    log.append((k_glob, "linea", lin, nivel))
                if estado[lin] and buenos[lin] >= CONFIRMAR:
                    estado[lin] = 0
                    log.append((k_glob, "linea", lin, 0))
                if nivel is not None and bool(nivel) != bool(estado[lin]):
                    ult[lin] = -10**9          # confirmar en el próximo tick posible
                gf = bool(estado["o2"] or estado["aire"])
                if gf != gas_falla:
                    gas_falla = gf
                    log.append((k_glob, "GAS_FALLA", int(gf)))

            # --- Inspiración
            if k < t_insp:
                act.piloto = 255
                if cerro is None:
                    medio_tick = q / 60 * TICK * 1000 / 2
                    if vol + medio_tick >= objetivo:
                        cerro = k
                        act.vinsp = 0
                    else:
                        abrir = True
                        if pulsar:      # D-018 (a), D-027: repartir el Vt en Ti − 150 ms
                            abrir = vol + medio_tick < objetivo * min(1.0, (k + 1) / max(1, t_insp - PAUSA_PULSADO))
                        bloqueo = paw + max(subida, 0.0) >= plim   # D-026: corte predictivo
                        if bloqueo:
                            abrir = False
                            llego_plim = True
                        cerrada_seg = cerrada_seg + 1 if (not abrir and k > 0) else 0
                        if cerrada_seg >= TICKS_CORTE:          # D-026: nunca 25 ticks cerrada en la entrega
                            if bloqueo:                         # por Plím: se termina la entrega
                                cerro = k
                                limitado = True
                            else:                               # por el reparto: se fuerza un pulso
                                abrir = True
                                cerrada_seg = 0
                        act.vinsp = int(abrir)
                else:
                    act.vinsp = 0
            else:
                if k == t_insp:
                    meseta = paw
                    vol_insp = vol
                    vt_real = (sim.e.v_pulmon - v0) * 1e6
                act.vinsp = 0
                act.piloto = max(piloto_peep, cuentas(paw - DP_RAMPA))   # D-025: rampa del piloto

            # --- Mezclador (D-022, D-028); el sondeo va en ticks con vinsp cerrada
            if histeresis:
                linea_hist = True if p < BAJA else (False if p >= TOPE else linea_hist)
                abrir_linea = linea_hist
            else:
                abrir_linea = p < TOPE
            if fio2 >= 0.999:
                usar = "o2"
            elif fio2 <= X_O2_AIRE + 1e-3:
                usar = "aire"
            else:
                usar = "o2" if sim.x_res < fio2 else "aire"
            if estado[usar] == 2 and estado[otra(usar)] != 2:
                usar = otra(usar)
            if (not histeresis and sonda is None and not act.vinsp and p < TOPE + 0.005 * BAR):
                l = otra(usar)
                if k_glob - ult[l] >= PERIODO_SONDA:
                    sonda = l
            if sonda is not None and not act.vinsp:
                usar = sonda
                abrir_linea = True
                sonda = None
            act.vo2 = int(abrir_linea and usar == "o2")
            act.vaire = int(abrir_linea and usar == "aire")

            abierta_ant = bool(act.vinsp)
            previo = (sim.p_res, "o2" if act.vo2 else ("aire" if act.vaire else None), bool(act.vinsp))
            pasos = max(1, int(round(TICK / PASO_INTERNO)))
            h = TICK / pasos
            for _ in range(pasos):
                sim._paso(act, h)
                qs = sim.e.q_sensor / L * 60
                reg["qmax"] = max(reg["qmax"], qs)
                reg["qmin"] = min(reg["qmin"], qs)
                reg["pawmax"] = max(reg["pawmax"], sim.e.paw / CMH2O)
                reg["presmax"] = max(reg["presmax"], sim.p_res)
                reg["presmin"] = min(reg["presmin"], sim.p_res)
            sim.t += TICK
            k_glob += 1
            if abs(sim.e.q_sensor / L * 60) >= q_sat_sdp(sim.e.x_linea):   # lo que ve el firmware
                reg["sat"] = True
            x_res.append(sim.x_res)
        if vol_insp is None:
            break               # respiración incompleta al final de la corrida
        entregado = cerro is not None and not limitado
        if (not entregado or llego_plim) and not pulsar:
            pulsar = True
            corr = 0.0          # D-027: la corrección del modo continuo no vale para el pulsado
        g = ganancia * (GANANCIA_PULSADO if pulsar else 1.0)   # D-027: amortigua el ciclo límite de ±1 pulso
        corr = max(-100.0, min(100.0, corr + g * (vt - vol_insp)))
        salida.append(dict(t_ini=k_ini * TICK, t_fin=k_glob * TICK, vt_real=vt_real, err=vt_real - vt,
                           medido=vol_insp, entregado=entregado, limitado=limitado, corte_plim=llego_plim,
                           pausa_ms=(t_insp - cerro) * 10 if entregado else 0, pulsado=pulsar,
                           meseta=meseta, peep=sim.e.paw / CMH2O, palv=sim.p_alveolar / CMH2O,
                           qmax=reg["qmax"], qmin=reg["qmin"], sat=reg["sat"],
                           pawmax=reg["pawmax"], presmax=reg["presmax"] / BAR, presmin=reg["presmin"] / BAR,
                           alivio_res=sim.e.n_alivio_res_total))
    return dict(ciclos=salida, log=log, x_res=x_res)


def pacientes():
    """Grilla genérica de D-009 (misma regla que Diseño/dimensionado.py).
    Vt = min(600, C·(30 − PEEP)), descartado solo si < 100 mL (D-024).
    f = min(30, floor(15/τ)); si da menos de 6 se ventila con f = 6 (D-007, R-17)."""
    for r in (5, 10, 15, 20, 30, 40, 50):
        for c in (10, 15, 20, 30, 40, 50, 60, 80, 100):
            for peep in (5, 10, 20):
                vt = min(VT_MAX, c * (30 - peep))
                if vt < VT_MIN:
                    continue
                f = max(F_MIN, min(F_MAX, math.floor(15 / ((r + 5) * c / 1000))))
                yield r, c, peep, vt, f


def ocluido(eq, linea_trabada, x):
    """RMVS App. B: extremo ocluido, vinsp abierta y piloto en 255 (el banco mantiene
    los últimos actuadores si no llegan tramas A). 10 s con el gas x."""
    sim = Simulador(eq, Paciente("ocluido", "M", 175, 1e9, 10))
    prellenar(sim, x)
    act = Actuadores(vinsp=1, piloto=255)
    pawmax = 0.0
    for _ in range(1000):
        lleno = linea_trabada or sim.p_res < TOPE
        act.vo2, act.vaire = (int(lleno), 0) if x >= 0.999 else (0, int(lleno))
        pasos = max(1, int(round(TICK / PASO_INTERNO)))
        for _ in range(pasos):
            sim._paso(act, TICK / pasos)
            pawmax = max(pawmax, sim.e.paw / CMH2O)
        sim.t += TICK
    return pawmax, sim.p_res / BAR


def imprimir(chequeos):
    for desc, ok, det in chequeos:
        print(f"  [{'OK   ' if ok else 'FALLA'}] {desc}: {det}")
    return [c for c in chequeos if not c[1]]


# =============================================================================
# Modos
# =============================================================================
def modo_grilla(eq, a):
    t0 = time.time()
    ref = calibrar_lineas(eq)
    sub0 = subida_max_tick(eq)
    corridas = []
    for p in pacientes():
        for x in GASES:
            o = ventilar(eq, *p, x, integ=a.integ, ganancia=a.ganancia, ref=ref, subida0=sub0)
            corridas.append((p, gas(x), o["ciclos"][-5:], o))
    print(f"{len(corridas)} corridas ({len(corridas) // 2} pacientes × O2 y aire) en {time.time() - t0:.0f} s")
    print(f"Calibración de líneas: O2 {ref['o2'] * 1000:.2f}, aire {ref['aire'] * 1000:.2f} mbar/tick; "
          f"subida máxima de paw por tick {sub0:.1f} cmH2O\n")

    ciclos = [(p, g, b) for p, g, ev, _ in corridas for b in ev]
    pres = max(ciclos, key=lambda z: z[2]["presmax"])
    presmin = min(ciclos, key=lambda z: z[2]["presmin"])
    continuos = [z for z in ciclos if z[2]["entregado"] and not z[2]["pulsado"]]
    pausa = min(continuos, key=lambda z: z[2]["pausa_ms"])
    lim = {"O2": 0.84 * q_sat_sdp(1.0), "aire": 0.84 * q_sat_sdp(X_O2_AIRE)}
    pico = max(ciclos, key=lambda z: z[2]["qmax"] - lim[z[1]])
    pico_esp = max(ciclos, key=lambda z: -z[2]["qmin"] - lim[z[1]])
    saturados = [z for z in ciclos if z[2]["sat"]]
    paw = max(ciclos, key=lambda z: z[2]["pawmax"])
    no_entregados = [z for z in ciclos if not z[2]["entregado"]]
    pulsados = {p for p, g, ev, _ in corridas if any(b["pulsado"] for b in ev)}
    con_alivio = [p for p, g, ev, o in corridas if o["ciclos"][-1]["alivio_res"] > 0]
    falsas = [(p, g) for p, g, ev, o in corridas if any(z[1] == "GAS_FALLA" for z in o["log"])]
    errs = sorted(abs(z[2]["err"]) for z in ciclos)
    oc = [(x, t, *ocluido(eq, t, x)) for x in GASES for t in (False, True)]
    oc_peor = max(oc, key=lambda z: z[2])
    forzadas = [(p, g, ev) for p, g, ev, _ in corridas if 15 / ((p[0] + 5) * p[1] / 1000) < F_MIN]
    auto_peep = max(((p, g, max(b["palv"] - p[2] for b in ev)) for p, g, ev in forzadas),
                    key=lambda z: z[2], default=None)

    def d(z):
        (r, c, peep, vt, f), g, _ = z
        return f"R{r} C{c} PEEP {peep} Vt {vt} f {f} {g}"

    chequeos = [
        ("Reservorio bajo el alivio (D-015, D-022)",
         pres[2]["presmax"] < eq.alivio_reservorio_bar and not con_alivio,
         f"p máx {pres[2]['presmax']:.3f} < {eq.alivio_reservorio_bar} bar; corridas con alivio: {len(con_alivio)}"),
        ("Pausa ≥ 50 ms con entrega continua (D-013, D-017)", pausa[2]["pausa_ms"] >= PAUSA_MIN * 10,
         f"mínima {pausa[2]['pausa_ms']} ms ({d(pausa)})"),
        ("Pico inspiratorio ≤ 84 % de la saturación del SDP810 (D-014)", pico[2]["qmax"] <= lim[pico[1]],
         f"{pico[2]['qmax']:.1f} <= {lim[pico[1]]:.1f} L/min ({d(pico)})"),
        ("Pico espiratorio ≤ 84 % de la saturación, con rampa del piloto (D-025)",
         -pico_esp[2]["qmin"] <= lim[pico_esp[1]],
         f"{pico_esp[2]['qmin']:.1f} L/min, límite −{lim[pico_esp[1]]:.1f} ({d(pico_esp)})"),
        ("El SDP810 no satura en ningún tick (vte_ml válido, D-025)", not saturados,
         f"{len(saturados)} ciclos con saturación"),
        ("Prueba ocluida ≤ 80 cmH2O, peor gas (D-021, RMVS App. B)", oc_peor[2] <= LIMITE_ALIVIO_CIRC,
         "; ".join(f"{gas(x)} {'trabada' if t else 'regulada'} {pw:.2f}" for x, t, pw, _ in oc) + " cmH2O"),
        ("R alta: todos los ciclos completan el Vt (D-018, D-027)", not no_entregados,
         f"{len(pulsados)} pacientes pulsados, {len(no_entregados)} ciclos sin completar"),
        ("Paw nunca supera Plím máx., corte predictivo (D-003, D-026)", paw[2]["pawmax"] <= PLIM,
         f"máx {paw[2]['pawmax']:.1f} cmH2O ({d(paw)})"),
        ("Sin GAS_FALLA en funcionamiento normal (D-028)", not falsas,
         f"{len(falsas)} corridas con GAS_FALLA"),
    ]
    print("Chequeos neumáticos y de requisitos al firmware")
    fallas = imprimir(chequeos)
    print("\nInformativo")
    print(f"  p_res mínima en la grilla: {presmin[2]['presmin']:.3f} bar ({d(presmin)}); "
          "ya no es criterio de GAS_FALLA (D-028)")
    if auto_peep:
        (r, c, peep, vt, f), g, ap = auto_peep
        print(f"  Casos con f forzada a 6 (15/τ < 6): {len(forzadas) // 2} pacientes; auto-PEEP máx "
              f"{ap:.2f} cmH2O (R{r} C{c} PEEP {peep} Vt {vt} {g})")
    print(f"  |Vt real − ajustado| del controlador mínimo (resolución de 10 ms; no es el firmware): "
          f"mediana {errs[len(errs) // 2]:.1f} mL, p95 {errs[int(.95 * len(errs))]:.1f} mL, "
          f"máx {errs[-1]:.1f} mL (integración {a.integ}, ganancia {a.ganancia})")
    chicos = sorted((abs(b["err"]) for p, g, ev, _ in corridas if p[3] < 200 for b in ev), reverse=True)
    if chicos:
        print(f"  Vt < 200 mL (D-024): {len(chicos)} ciclos, error máx {chicos[0]:.1f} mL "
              f"(RMVS App. B admite ±(4 + 15 %) mL)")
    return fallas


PAC_EVENTOS = ((8, 40), (15, 25), (30, 70), (45, 30), (10, 12))   # genéricos, no publicados
T_EV, T_FIN, DUR_EV = 20.0, 50.0, 80.0


def ajustes_eventos(r, c, peep=10):
    vt = max(VT_MIN, min(VT_MAX, c * (30 - peep)))
    f = max(F_MIN, min(F_MAX, math.floor(15 / ((r + 5) * c / 1000))))
    return vt, f


def modo_eventos(eq, a):
    """Eventos del banco sobre pacientes genéricos, con FiO2 100 %, 21 % y 60 %."""
    ref = calibrar_lineas(eq)
    sub0 = subida_max_tick(eq)
    evs_gas = [("caida_o2", None), ("caida_o2", 1.5), ("caida_o2", 1.0), ("caida_o2", 2.0),
               ("caida_aire", None), ("caida_aire", 1.5), ("caida_aire", 1.0), ("caida_aire", 2.0)]
    evs_otros = [("desconexion", None), ("fuga", None), ("aumento_r", None), ("aumento_r", 5.0), (None, None)]
    t0 = time.time()
    filas = []
    for r, c in PAC_EVENTOS:
        vt, f = ajustes_eventos(r, c)
        for fio2 in (1.0, X_O2_AIRE, 0.6):
            for nombre, par in evs_gas + evs_otros:
                eventos = [] if nombre is None else [(T_EV, Evento(nombre, T_EV, par), T_FIN)]
                o = ventilar(eq, r, c, 10, vt, f, fio2, dur=DUR_EV, eventos=eventos, ref=ref, subida0=sub0)
                gf = [(k * TICK, v) for k, tipo, *v in o["log"] if tipo == "GAS_FALLA"]
                on = [t for t, v in gf if v[0] == 1]
                off = [t for t, v in gf if v[0] == 0]
                durante = [z for z in o["ciclos"] if 30 <= z["t_ini"] and z["t_fin"] <= T_FIN]
                antes = o["x_res"][round(5 / TICK):round(T_EV / TICK)]
                filas.append(dict(r=r, c=c, vt=vt, f=f, fio2=fio2, ev=nombre, par=par, on=on, off=off,
                                  vt_ev=sum(z["vt_real"] for z in durante) / len(durante),
                                  pawmax=max(z["pawmax"] for z in o["ciclos"] if z["t_ini"] >= T_EV),
                                  dx_antes=max(abs(x - (fio2 if fio2 > 0.3 else X_O2_AIRE)) for x in antes)))
    print(f"{len(filas)} corridas de {DUR_EV:.0f} s (evento en {T_EV:.0f} s, fin_evento en {T_FIN:.0f} s) "
          f"en {time.time() - t0:.0f} s\n")

    def es_total(z):
        return z["ev"] in ("caida_o2", "caida_aire") and z["par"] is None

    totales = [z for z in filas if es_total(z)]
    detectables = [z for z in filas if z["ev"] in ("caida_o2", "caida_aire") and z["par"] in (None, 1.0, 1.5)]
    a2 = [z for z in filas if z["par"] == 2.0]
    otros = [z for z in filas if z["ev"] not in ("caida_o2", "caida_aire")]
    det = [z["on"][0] - T_EV for z in detectables if z["on"]]
    res = [z["off"][0] - T_FIN for z in detectables if z["on"] and z["off"]]
    oscila = [z for z in detectables if len(z["on"]) > 1]
    vt_fail = min(totales, key=lambda z: z["vt_ev"] / z["vt"])
    aum = [z for z in filas if z["ev"] == "aumento_r"]
    paw_aum = max(aum, key=lambda z: z["pawmax"])
    chequeos = [
        ("GAS_FALLA dentro de 60 s en caídas totales y a ≤ 1,5 bar (D-028)",
         len(det) == len(detectables) and max(det) <= 60,
         f"{len(det)}/{len(detectables)} detectadas, entre {min(det):.1f} y {max(det):.1f} s"),
        ("GAS_FALLA se resuelve dentro de 60 s de fin_evento (D-028)",
         len(res) == len(detectables) and max(res) <= 60,
         f"{len(res)}/{len(detectables)} resueltas, hasta {max(res) if res else float('nan'):.1f} s"),
        ("Una sola activación por evento (histéresis, D-028)", not oscila, f"{len(oscila)} corridas oscilan"),
        ("Falla total: se sigue entregando el Vt con la línea sana (D-028)",
         vt_fail["vt_ev"] >= 0.9 * vt_fail["vt"],
         f"peor {vt_fail['vt_ev']:.0f} de {vt_fail['vt']} mL (R{vt_fail['r']} C{vt_fail['c']} "
         f"{gas(vt_fail['fio2'])} {vt_fail['ev']})"),
        ("Sin GAS_FALLA falsos con desconexión, fuga, aumento de R o sin evento (D-028, R-34)",
         not any(z["on"] for z in otros), f"{sum(bool(z['on']) for z in otros)} de {len(otros)}"),
        ("El sondeo no saca la FiO2 de ±3 % (criterio del banco)",
         max(z["dx_antes"] for z in filas) <= 0.03, f"desvío máx {max(z['dx_antes'] for z in filas):.3f}"),
        ("Aumento de R: paw ≤ Plím + 0,5 cmH2O con corte predictivo (D-026)",
         paw_aum["pawmax"] <= PLIM + 0.5,
         f"máx {paw_aum['pawmax']:.1f} cmH2O (R{paw_aum['r']}×{paw_aum['par'] or 3:g} C{paw_aum['c']})"),
    ]
    print("Chequeos ante eventos")
    fallas = imprimir(chequeos)
    print("\nInformativo")
    print(f"  Red a 2,0 bar (la línea entrega ~85 %): GAS_FALLA en {sum(bool(z['on']) for z in a2)} de {len(a2)}; "
          f"Vt durante el evento {min(z['vt_ev'] / z['vt'] for z in a2) * 100:.0f}–"
          f"{max(z['vt_ev'] / z['vt'] for z in a2) * 100:.0f} % del ajustado (D-028: no se alarma)")
    return fallas


def modo_rmvs(eq, a):
    """Ensayos de ventilación por volumen de RMVS App. B (pp. 17–19): pulmones C/R
    50/5, 20/5, 10/5, 20/20 y 10/50; Vt 500 y 300; f 20 y 12; I:E 1:2; PEEP 5/10/15;
    O2 50–60 % y 90–100 % (se simulan con aire y con O2, que acotan la densidad).
    Plím en 70, el máximo del equipo."""
    ref = calibrar_lineas(eq)
    sub0 = subida_max_tick(eq)
    filas = []
    for c, r in ((50, 5), (20, 5), (10, 5), (20, 20), (10, 50)):
        for vt in (500, 300):
            for f in (20, 12):
                for peep in (5, 10, 15):
                    peor = None
                    for x in GASES:
                        o = ventilar(eq, r, c, peep, vt, f, x, ie=2, ciclos=12, ref=ref, subida0=sub0)
                        ev = o["ciclos"][-5:]
                        vt_m = sum(b["vt_real"] for b in ev) / len(ev)
                        z = dict(vt_m=vt_m, pawmax=max(b["pawmax"] for b in ev),
                                 meseta=max(b["meseta"] for b in ev), limitado=any(b["limitado"] or not b["entregado"] for b in ev))
                        if peor is None or abs(vt_m - vt) > abs(peor["vt_m"] - vt):
                            peor = z
                    ti = 60 / f / 3
                    pred = peep + vt / c + r * vt / 1000 / (ti - PAUSA_PULSADO * TICK)
                    filas.append((c, r, vt, f, peep, pred, peor))
    print("RMVS App. B, ventilación por volumen (peor de aire y O2; Plím 70)")
    print("  C   R   Vt   f  PEEP | pico estimado | Vt entregado  paw máx  meseta | esperado")
    fuera = 0
    for c, r, vt, f, peep, pred, z in filas:
        esperado = "VT_BAJO (Plím)" if pred > PLIM or peep + vt / c > PLIM else "dentro"
        ok = abs(z["vt_m"] - vt) <= 4 + 0.15 * vt
        if esperado == "dentro" and not ok:
            fuera += 1
        print(f"  {c:3} {r:3} {vt:4} {f:3} {peep:4} | {pred:12.1f}  | {z['vt_m']:8.0f}     {z['pawmax']:6.1f}  "
              f"{z['meseta']:6.1f} | {esperado}{'' if ok else ' (Vt fuera de ±(4+15 %))'}")
    chequeos = [("Ensayos de App. B dentro del rango del equipo: Vt dentro de ±(4 + 15 %)", fuera == 0,
                 f"{fuera} fuera de tolerancia entre los que el equipo puede cumplir")]
    print()
    return imprimir(chequeos)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Verificación de equipo.json con el simulador del banco")
    ap.add_argument("--equipo", default=str(BANCO / "equipo.json"))
    ap.add_argument("--integ", choices=("trap", "rect"), default="trap",
                    help="integración del flujo en el controlador (por defecto trapecios)")
    ap.add_argument("--ganancia", type=float, default=1.0, help="ganancia de la corrección ciclo a ciclo")
    ap.add_argument("--eventos", action="store_true", help="fallas de gas y otros eventos del banco")
    ap.add_argument("--rmvs", action="store_true", help="ensayos de volumen de RMVS App. B")
    ap.add_argument("--histeresis", action="store_true", help="comparar el control del reservorio en la esquina")
    ap.add_argument("--vt400", action="store_true", help="error de Vt con 400 mL en la grilla R × C")
    a = ap.parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass

    eq = Equipo.desde_archivo(a.equipo)
    print(f"Equipo: {a.equipo}\n  {eq}\n")

    if a.histeresis:
        print("Control del reservorio en la esquina (f 30, I:E 1:3)")
        for h in (False, True):
            for r, c, peep, vt in ((5, 30, 5, 600), (10, 30, 10, 600), (5, 20, 5, 500)):
                for x in GASES:
                    ev = ventilar(eq, r, c, peep, vt, 30, x, histeresis=h, integ=a.integ, ganancia=a.ganancia)["ciclos"][-5:]
                    print(f"  {'histéresis 0,6–0,8' if h else 'reponer bajo 0,8 '}  R{r} C{c} PEEP {peep} "
                          f"Vt {vt} {gas(x):4}: pausa mínima {min(b['pausa_ms'] for b in ev)} ms")
        return 0

    if a.vt400:
        filas = []
        for r in (5, 10, 15, 20, 30, 40, 50):
            for c in (20, 30, 40, 50, 60, 80, 100):
                f = min(30, math.floor(15 / ((r + 5) * c / 1000)))
                if 400 / c + 5 > 30 or f < 6:
                    continue
                for x in GASES:
                    ev = ventilar(eq, r, c, 5, 400, f, x, ciclos=12, integ=a.integ, ganancia=a.ganancia)["ciclos"][-6:]
                    filas += [(abs(b["err"]), b["pulsado"], r, c, f, gas(x)) for b in ev]
        print(f"Vt 400 mL, PEEP 5 (integración {a.integ}, ganancia {a.ganancia})")
        for modo in (False, True):
            l = sorted((z for z in filas if z[1] == modo), reverse=True)
            if l:
                print(f"  {'pulsada ' if modo else 'continua'}: {len(l)} ciclos, fuera de ±10 mL: "
                      f"{sum(z[0] > 10 for z in l)}, máx {l[0][0]:.1f} mL (R{l[0][2]} C{l[0][3]} f {l[0][4]} {l[0][5]})")
        dentro = sum(z[0] <= 10 for z in filas) / len(filas) * 100
        print(f"  dentro de ±10 mL: {dentro:.0f} % de {len(filas)} ciclos")
        return 0

    if a.eventos:
        fallas = modo_eventos(eq, a)
    elif a.rmvs:
        fallas = modo_rmvs(eq, a)
    else:
        fallas = modo_grilla(eq, a)
    if fallas:
        print(f"\nAVISO: {len(fallas)} chequeo(s) no se cumplen.")
        return 1
    print("\nTodos los chequeos se cumplen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
