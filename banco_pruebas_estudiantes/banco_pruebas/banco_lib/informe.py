# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
"""Verificación automática e informe de la prueba (sección 8 del manual)."""

from __future__ import annotations

import csv
import statistics as st
from pathlib import Path

from .escenarios import ALARMAS_ESPERADAS
from .nucleo import DT

VENTANA_ALARMA = 60.0      # s para considerar que una alarma responde a un evento
CICLOS_DESCARTADOS = 5     # estabilización inicial (llenado del reservorio)
ATRASO_ACEPTABLE = 5.0     # % de ticks con la trama A fuera de término
TELEMETRIA_MINIMA = 24     # tramas T por segundo
PAUSA_MINIMA = 30          # ticks con la válvula inspiratoria cerrada que separan dos ciclos


def _media(v):
    return st.mean(v) if v else None


def _f(x, dec=1, unidad=""):
    return "—" if x is None else f"{x:.{dec}f}{unidad}"


def _parametros_en(res, tick):
    vigente = None
    for k, p in res.parametros:
        if k <= tick:
            vigente = p
        else:
            break
    return vigente


# ---------------------------------------------------------------------------
# Ciclos ventilatorios
# ---------------------------------------------------------------------------

def ciclos(res) -> list:
    t = res.ticks
    # Un ciclo empieza cuando la válvula inspiratoria abre después de estar cerrada al menos
    # 300 ms (la espiración). Así, abrir y cerrar la válvula varias veces durante una misma
    # inspiración no se cuenta como varios ciclos.
    inicios, cerrada = [], PAUSA_MINIMA
    for i, x in enumerate(t):
        if x["vinsp"] == 1:
            if cerrada >= PAUSA_MINIMA:
                inicios.append(i)
            cerrada = 0
        else:
            cerrada += 1
    tramas_r = [(k, c) for (k, tipo, c) in res.tramas if tipo == "R"]
    salida = []
    for n, (a, b) in enumerate(zip(inicios, inicios[1:])):
        tramo = t[a:b]
        v0 = tramo[0]["v_pulmon"]
        insp = [x for x in tramo if x["vinsp"] == 1]
        p = _parametros_en(res, tramo[0]["tick"])
        ciclo = {
            "n": n + 1,
            "inicio_s": round(tramo[0]["tick"] * DT, 2),
            "duracion_s": round(len(tramo) * DT, 2),
            "vt_real_ml": round(max(x["v_pulmon"] for x in tramo) - v0, 1),
            "ppico": round(max(x["paw"] for x in tramo), 2),
            "pmeseta_alveolar": round(max(x["palv"] for x in tramo), 2),
            "peep": round(tramo[-1]["paw"], 2),
            "peep_total": round(tramo[-1]["palv"], 2),
            "fio2_real": round(_media([x["x_linea"] for x in insp]) * 100, 1) if insp else None,
            "vt_ajustado": p["vt_ml"] if p else None,
            "peep_ajustada": p["peep_x10"] / 10 if p else None,
            "plim": p["plim_x10"] / 10 if p else None,
            "fio2_ajustada": p["fio2_pct"] if p else None,
            "fuga_ml": round(sum(x["q_fuga"] for x in tramo) / 60 * DT * 1000, 1),
        }
        ciclo["auto_peep"] = round(ciclo["peep_total"] - ciclo["peep"], 2)
        # Resumen informado por el firmware (trama R) al terminar este ciclo.
        r = next((c for (k, c) in tramas_r if tramo[0]["tick"] < k <= tramo[-1]["tick"] + 30), None)
        ciclo["vti_firmware"] = r["vti_ml"] if r else None
        ciclo["vte_firmware"] = r["vte_ml"] if r else None
        ciclo["ppico_firmware"] = r["ppico_x10"] / 10 if r and r["ppico_x10"] is not None else None
        salida.append(ciclo)
    return salida


def _segmentos(res, lista):
    """Separa los ciclos en tramos delimitados por los eventos."""
    cortes = [(k * DT, f"desde {ev.texto}" if ev.nombre != "fin_evento" else f"desde fin_evento@{ev.segundos:g} ({det})")
              for (k, ev, det) in res.eventos]
    tramos = [("Antes de los eventos" if cortes else "Toda la prueba", 0.0)] + [(n, t) for (t, n) in cortes]
    salida = []
    for i, (nombre, t0) in enumerate(tramos):
        t1 = tramos[i + 1][1] if i + 1 < len(tramos) else float("inf")
        sel = [c for c in lista if t0 <= c["inicio_s"] < t1]
        if i == 0:
            sel = [c for c in sel if c["n"] > CICLOS_DESCARTADOS]
        salida.append((nombre, sel))
    return salida


def _resumen_tramo(nombre, sel) -> list:
    if not sel:
        return [f"  {nombre}: sin ciclos completos."]
    vt = [c["vt_real_ml"] for c in sel]
    lineas = [f"  {nombre}: {len(sel)} ciclos"]
    ajust = sel[-1]["vt_ajustado"]
    if ajust:
        err = [(v - ajust) / ajust * 100 for v in vt]
        lineas.append(f"    Volumen corriente real: {_f(_media(vt))} mL (ajustado {ajust} mL), error medio "
                      f"{_f(_media(err))} %, error máximo {_f(max(err, key=abs))} %")
    else:
        lineas.append(f"    Volumen corriente real: {_f(_media(vt))} mL")
    lineas.append(f"    Presión pico real: media {_f(_media([c['ppico'] for c in sel]))} cmH2O, "
                  f"máxima {_f(max(c['ppico'] for c in sel))} cmH2O"
                  + (f" (límite {sel[-1]['plim']:g})" if sel[-1]["plim"] is not None else ""))
    lineas.append(f"    Presión alveolar máxima (meseta): media {_f(_media([c['pmeseta_alveolar'] for c in sel]))} cmH2O")
    lineas.append(f"    PEEP real: {_f(_media([c['peep'] for c in sel]))} cmH2O"
                  + (f" (ajustada {sel[-1]['peep_ajustada']:g})" if sel[-1]["peep_ajustada"] is not None else "")
                  + f", auto-PEEP media {_f(_media([c['auto_peep'] for c in sel]))} cmH2O")
    fio2 = [c["fio2_real"] for c in sel if c["fio2_real"] is not None]
    if fio2:
        lineas.append(f"    FiO2 real: {_f(_media(fio2))} %"
                      + (f" (ajustada {sel[-1]['fio2_ajustada']} %)" if sel[-1]["fio2_ajustada"] is not None else ""))
    medidos = [(c["vte_firmware"], c["vt_real_ml"]) for c in sel if c["vte_firmware"] is not None]
    if medidos:
        err = [(m - r) / r * 100 for m, r in medidos if r > 50]
        lineas.append(f"    Vte informado por el firmware vs. volumen real: error medio {_f(_media(err))} %")
    return lineas


# ---------------------------------------------------------------------------
# Alarmas
# ---------------------------------------------------------------------------

def _alarmas(res) -> list:
    lineas = []
    activaciones = [(k, c) for (k, tipo, c) in res.tramas if tipo == "L" and c["estado"] == 1]
    resoluciones = [(k, c) for (k, tipo, c) in res.tramas if tipo == "L" and c["estado"] == 0]
    ventana = int(VENTANA_ALARMA / DT)
    fin = len(res.ticks)

    # Ventanas en las que cada alarma está justificada por un evento.
    ventanas = []
    activos = []
    for (k, ev, det) in res.eventos:
        if ev.nombre == "fin_evento":
            if activos:
                k0, previo = activos.pop()
                ventanas.append((k0, k + ventana, ALARMAS_ESPERADAS.get(previo.nombre, set()), previo, k))
        else:
            activos.append((k, ev))
    for (k0, ev) in activos:
        ventanas.append((k0, fin, ALARMAS_ESPERADAS.get(ev.nombre, set()), ev, None))

    if ventanas:
        lineas.append("  Respuesta a los eventos:")
    for (k0, k1, esperadas, ev, k_fin) in sorted(ventanas, key=lambda v: v[0]):
        resp = [(k, c) for (k, c) in activaciones if c["codigo"] in esperadas and k0 <= k <= k0 + ventana]
        esperadas_txt = " o ".join(sorted(esperadas))
        if resp:
            k, c = resp[0]
            lineas.append(f"    {ev.texto}: {c['codigo']} (prioridad {c['prioridad']}) a los "
                          f"{(k - k0) * DT:.1f} s del evento. [OK]")
        else:
            previas = [c for (k, c) in activaciones if c["codigo"] in esperadas and k < k0]
            extra = " (estaba activa desde antes)" if previas else ""
            lineas.append(f"    {ev.texto}: NO se activó {esperadas_txt} en {VENTANA_ALARMA:.0f} s.{extra} [FALTA]")
        if k_fin is not None and resp:
            codigos = {c["codigo"] for (_, c) in resp}
            res_ok = [(k, c) for (k, c) in resoluciones if c["codigo"] in codigos and k_fin <= k <= k_fin + ventana]
            if res_ok:
                lineas.append(f"      Al revertirse el evento, {res_ok[0][1]['codigo']} se resolvió a los "
                              f"{(res_ok[0][0] - k_fin) * DT:.1f} s.")
            else:
                lineas.append(f"      Al revertirse el evento, la alarma no se resolvió en {VENTANA_ALARMA:.0f} s.")

    sin_evento = []
    for (k, c) in activaciones:
        if c["codigo"] == "COM_FALLA" and res.sin_procesamiento:
            continue
        if any(a <= k <= b and c["codigo"] in esp for (a, b, esp, _, _) in ventanas):
            continue
        sin_evento.append((k, c))
    if sin_evento:
        lineas.append("  Alarmas activadas sin un evento del escenario que las explique (revisar si corresponden):")
        for (k, c) in sin_evento[:30]:
            lineas.append(f"    t = {k * DT:7.1f} s  {c['codigo']:<10} prioridad {c['prioridad']}  "
                          f"valor {c['valor']}  límite {c['limite']}")
        if len(sin_evento) > 30:
            lineas.append(f"    ... y {len(sin_evento) - 30} más.")
    if not activaciones:
        lineas.append("  El firmware no informó ninguna alarma (trama L).")
    return lineas


# ---------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------

def generar(res, ruta_informe: Path, ruta_ciclos: Path) -> str:
    L = []
    esc = res.escenario
    L.append("INFORME DEL BANCO DE PRUEBAS – OPCIÓN A")
    L.append("Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026")
    L.append("=" * 60)
    if res.presentacion:
        L.append(f"Grupo: {res.presentacion['grupo']}   Firmware: {res.presentacion['fw']}")
    L.append(f"Modo: {res.modo}   Juego de sensores: {res.juego}   Fin: {res.motivo_fin}")
    if res.modo == "prueba":
        p = esc.paciente
        L.append(f"Escenario: {esc.nombre} – {p.descripcion}; {('hombre' if p.sexo.upper().startswith('M') else 'mujer')}, "
                 f"{p.talla_cm:g} cm, peso ideal {p.peso_ideal:g} kg")
    L.append(f"Simulado: {len(res.ticks) * DT:.1f} s de {res.duracion:.0f} s previstos")
    L.append("")

    if res.parametros:
        p = res.parametros[0][1]
        L.append("PARÁMETROS INFORMADOS (trama P)")
        L.append(f"  Vt {p['vt_ml']} mL, f {p['fr_x10'] / 10:g} rpm, I:E 1:{p['ie_x10'] / 10:g}, "
                 f"PEEP {p['peep_x10'] / 10:g} cmH2O, límite {p['plim_x10'] / 10:g} cmH2O, FiO2 {p['fio2_pct']} %")
        if len(res.parametros) > 1:
            L.append(f"  Cambios de parámetros durante la prueba: {len(res.parametros) - 1}")
        L.append("")

    if res.modo == "prueba" and res.ticks:
        lista = ciclos(res)
        _guardar_ciclos(lista, ruta_ciclos)
        L.append(f"VENTILACIÓN (se descartan los primeros {CICLOS_DESCARTADOS} ciclos; detalle en {ruta_ciclos.name})")
        for nombre, sel in _segmentos(res, lista):
            L.extend(_resumen_tramo(nombre, sel))
        L.append("")

        L.append("OXÍGENO Y CONSUMO DE GASES")
        if res.parametros:
            objetivo = res.parametros[0][1]["fio2_pct"] / 100
            estable = _tiempo_estabilizacion(res, objetivo)
            L.append(f"  Tiempo hasta FiO2 estable (±3 % durante 30 s): {_f(estable, 0, ' s') if estable is not None else 'no se estabilizó'}")
        minutos = len(res.ticks) * DT / 60
        ultimo = res.ticks[-1]
        L.append(f"  Consumo medio: aire {ultimo['aire_l'] / minutos:.1f} L/min, oxígeno {ultimo['o2_l'] / minutos:.1f} L/min")
        L.append("")

        L.append("ALARMAS")
        L.extend(_alarmas(res))
        L.append("")

    if res.modo == "jeringa":
        L.extend(_informe_jeringa(res))
    if res.modo == "calibracion_o2":
        L.extend(_informe_o2(res))

    L.append("COMUNICACIÓN")
    duracion = max(len(res.ticks) * DT, DT)
    cuenta = {}
    for (_, tipo, _) in res.tramas:
        cuenta[tipo] = cuenta.get(tipo, 0) + 1
    pct = 100.0 * res.plazos_vencidos / max(len(res.ticks), 1)
    veredicto = "dentro del límite" if pct <= ATRASO_ACEPTABLE else "EXCEDE EL LÍMITE"
    L.append(f"  Plazos vencidos (trama A fuera de término): {res.plazos_vencidos} de {len(res.ticks)} ticks "
             f"= {pct:.1f} % ({veredicto} de {ATRASO_ACEPTABLE:g} %)")
    L.append("    En esos ticks el banco mantiene los actuadores del tick anterior.")
    L.append(f"  Tramas inválidas: {res.tramas_invalidas}   Tramas A atrasadas: {res.a_atrasadas}   "
             f"Reinicios del firmware: {res.reinicios}")
    L.append(f"  Telemetría (T): {cuenta.get('T', 0) / duracion:.1f} por segundo (mínimo {TELEMETRIA_MINIMA})   "
             f"Resúmenes (R): {cuenta.get('R', 0)}   Alarmas (L): {cuenta.get('L', 0)}   "
             f"Eventos técnicos (E): {cuenta.get('E', 0)}")
    buzzer = sum(1 for i in range(1, len(res.ticks))
                 if res.ticks[i]["buzzer"] == 1 and res.ticks[i - 1]["buzzer"] == 0)
    if buzzer:
        L.append(f"  Activaciones del buzzer de falla del sistema: {buzzer}")
    tecnicos = [(k, c) for (k, tipo, c) in res.tramas if tipo == "E"]
    for (k, c) in tecnicos[:10]:
        L.append(f"    t = {k * DT:.1f} s  {c['codigo']}  {c['texto']}")
    L.append("")
    L.append("Este informe no asigna una nota: es la base del análisis del informe técnico del grupo.")

    texto = "\n".join(L)
    ruta_informe.write_text(texto + "\n", encoding="utf-8")
    return texto


def _tiempo_estabilizacion(res, objetivo):
    ventana = int(30 / DT)
    x = [t["x_res"] for t in res.ticks]
    dentro = [abs(v - objetivo) <= 0.03 for v in x]
    racha = 0
    for i in range(len(dentro) - 1, -1, -1):
        racha = racha + 1 if dentro[i] else 0
        dentro[i] = racha
    for i, r in enumerate(dentro):
        if r >= ventana or (r and i + r == len(x) and r >= ventana // 3):
            return i * DT
    return None


def _guardar_ciclos(lista, ruta):
    if not lista:
        return
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lista[0].keys()))
        w.writeheader()
        w.writerows(lista)


def _informe_jeringa(res) -> list:
    L = ["JERINGA VIRTUAL (emboladas de 1,000 L)"]
    tramas_t = [(k, c) for (k, tipo, c) in res.tramas if tipo == "T" and c["vol_ml"] is not None]

    def vol_en(tick):
        previas = [c["vol_ml"] for (k, c) in tramas_t if k <= tick]
        return previas[-1] if previas else None

    L.append("  N°  Sentido      Duración  ΔP máx [Pa]  Variación de vol_ml informada por el firmware")
    for n, e in enumerate(res.emboladas, 1):
        k0 = int(round(e["inicio"] / DT))
        k1 = min(int(round((e["inicio"] + e["duracion"] + 0.5) / DT)), len(res.ticks) - 1)
        if k0 >= len(res.ticks):
            break
        dp_max = max(abs(t["dp"]) for t in res.ticks[k0:k1 + 1]) / 60
        a, b = vol_en(k0 - 1), vol_en(k1)
        variacion = f"{b - a:+d} mL" if a is not None and b is not None else "sin telemetría"
        sentido = "inspiración" if e["sentido"] > 0 else "espiración"
        L.append(f"  {n:2d}  {sentido:<12} {e['duracion']:4.1f} s   {dp_max:8.1f}      {variacion}"
                 f"   (real: {1000 * e['sentido']:+d} mL)")
    L.append("")
    return L


def _informe_o2(res) -> list:
    L = ["CALIBRACIÓN DE OXÍGENO"]
    fases = res.fases_o2 + [(res.duracion, None)]
    for (t0, x), (t1, _) in zip(fases, fases[1:]):
        L.append(f"  De {t0:5.0f} s a {t1:5.0f} s: celda expuesta a {x * 100:.1f} % de O2 "
                 f"(esperar unos 30 s a que se estabilice)")
    L.append("")
    return L
