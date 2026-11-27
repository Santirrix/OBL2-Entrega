"""Perfiles identicos PC/AVR: inyeccion de O2 y deposito con respuesta a A.

No es un ensayo de exactitud de sensores ni del plazo fisico de 10 ms.
Las fallas de gas se provocan con ausencia de subida del deposito, sin L falsas.
"""
import json
from verificar_fio2 import constantes, verificar
from verificar_gases import constantes as constantes_gas, verificar as verificar_gas

CASOS = ("alta", "baja", "arranque_bajo", "invalidos", "supresion_alta", "supresion_baja", "inhibicion_previa")
DURACIONES = dict(alta=2400, baja=2400, arranque_bajo=7800, invalidos=3000,
                  supresion_alta=6900, supresion_baja=6900, inhibicion_previa=5400)


def perfil(caso, k):
    v, gas = 50, False
    if caso in ("alta", "baja"):
        if 500 <= k < 2000: v = 60 if caso == "alta" else 40
    elif caso == "arranque_bajo":
        if k < 7400: v = 40
    elif caso == "invalidos":
        if 500 <= k < 2500: v = 60
        if 1200 <= k < 1250 or 2300 <= k < 2350 or 2600 <= k < 2650: v = None
    elif caso.startswith("supresion_"):
        if 500 <= k < 6500: v = 60 if caso.endswith("alta") else 40
        gas = 2000 <= k < 4500
        if caso == "supresion_alta" and k == 2002: v = None
    elif caso == "inhibicion_previa":
        if 700 <= k < 5000: v = 40
        gas = 500 <= k < 3000
    return v, gas


def probar(e, armar, fw, salida, caso, terminar):
    salida.mkdir(parents=True, exist_ok=True)
    cs, cg = constantes(fw), constantes_gas(fw)
    e.hasta(lambda t, c: t == "H", 20)
    e.escribir(armar("K", 1, 10, 60))
    p = e.hasta(lambda t, c: t == "P")
    esperados = [400, 200, 20, 150, 350, 50]
    if [p[n] for n in ("vt_ml", "fr_x10", "ie_x10", "peep_x10", "plim_x10", "fio2_pct")] != esperados:
        raise RuntimeError("Este ensayo requiere [400,200,20,150,350,50]; P recibido: " + str(p))
    pres, prev, anterior_gas, liberado = .81, [0, 0, 0, 51, 0], False, False
    for k in range(DURACIONES[caso]):
        v, gas = perfil(caso, k)
        if gas: pres = .70
        elif anterior_gas: liberado = True
        if liberado and not gas:
            # Observar realmente las aperturas (incluidos sondeos) del firmware.
            pres = min(.81, pres + prev[1] * cg["SUBIDA_AIRE_BAR_TICK"] + prev[0] * cg["SUBIDA_O2_BAR_TICK"])
        anterior_gas = gas
        paw = 15
        s = [round(cs["DP_CERO_PA"] * 60), round(cs["PAW_CERO_MV"] + paw * 44.129925),
             round(cg["PRES_CERO_MV"] + pres * 4500),
             -5000 if v is None else round((v * (1 + paw * 98.0665 / 101325) - cs["O2_OFFSET"]) / cs["O2_GANANCIA"]), 1]
        e.escribir(armar("S", k, *s))
        a = e.hasta(lambda t, c: t in ("A", "H"))
        if a.get("tick") != k: raise RuntimeError("A ausente, fuera de orden o reinicio: " + str(a))
        prev = [a[n] for n in ("vo2", "vaire", "vinsp", "piloto", "buzzer")]
        e.rows.append({"tipo": "muestra", "k": k, "s": s, "a": prev})
    e.escribir(armar("X", DURACIONES[caso] - 1, "FIN"))
    terminar(e)
    e.rows.append({"tipo": "fin", "motivo": "FIN"})
    captura = salida / "captura_fio2.jsonl"
    captura.write_text("\n".join(json.dumps(r) for r in e.rows) + "\n", encoding="utf-8")
    # Parsear nuevamente el transporte real: XOR, longitudes y A antes de L.
    ultimo, tam, maximo = None, 0, 0
    for l in e.raw.splitlines(keepends=True):
        if not l.endswith(b"\n") or len(l) > 64: raise AssertionError(("Linea incompleta/larga", l))
        t, c = e.parsear(l.decode("ascii"))
        if t == "A": maximo, tam, ultimo = max(maximo, tam), 0, c["tick"]
        tam += len(l)
        if t == "L" and c["tick"] != ultimo: raise AssertionError("L anterior a A o tick distinto")
        if t == "E" and c["codigo"] in ("WATCHDOG", "TRAMA_INVALIDA"): raise AssertionError(c)
    maximo = max(maximo, tam)
    if maximo > 250: raise AssertionError(("Exceso de bytes por tick", maximo))
    r = verificar(captura, fw)
    rg = verificar_gas(captura, fw, "recuperacion" if "supresion" in caso or caso == "inhibicion_previa" else "ninguna")
    r.update(caso=caso, max_bytes_tick=maximo, gas=rg)
    if not rg["ok"]: r["ok"] = False; r["errores"].extend(rg["errores"])
    # Exigir eventos y recuperacion, ademas de concordancia con el oraculo.
    estados = [x["estado"] for x in r["observadas"]]
    esperado = [1, 0, 1, 0] if caso.startswith("supresion_") else [1, 0]
    if estados != esperado or any(r["activas_finales"]):
        r["ok"] = False; r["errores"].append("No demuestra las activaciones y recuperaciones requeridas")
    if caso.startswith("supresion_") and len(r["supresiones_por_gas"]) != 1:
        r["ok"] = False; r["errores"].append("No demuestra supresion de alarma activa")
    (salida / "verificacion_fio2.json").write_text(json.dumps(r, indent=2) + "\n", encoding="utf-8")
    print("FiO2", caso, "OK" if r["ok"] else "FALLO", r["observadas"], r["errores"], flush=True)
    if not r["ok"]: raise AssertionError(r)
    return r
