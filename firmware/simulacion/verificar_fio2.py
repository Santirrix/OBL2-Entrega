"""Oraculo independiente de FiO2 sobre sensores crudos, P y GAS_FALLA.

No usa la FiO2 redondeada de R para decidir umbrales. El verificador de GAS
se ejecuta aparte: sus L no se aceptan como evidencia suficiente de una falla.
"""
import argparse
import json
import math
import re
import struct
from pathlib import Path
from comunicacion_gases import evaluar

VERSION = "0.9.11-com"
CODIGOS = ("FIO2_ALTA", "FIO2_BAJA")


def f32(v):
    return struct.unpack("f", struct.pack("f", v))[0]


def constantes(fw):
    s = (Path(fw) / "firmware_base/calibracion_sensores.h").read_text()
    return {n: f32(float(re.search(r"\b" + n + r"\s*=\s*([-+\d.eE]+)f", s).group(1)))
            for n in ("PAW_CERO_MV", "O2_GANANCIA", "O2_OFFSET", "DP_CERO_PA")}


def medicion(s, cs):
    p = f32(f32(f32(s[1]) - cs["PAW_CERO_MV"]) / f32(44.129925))
    factor = f32(1 + f32(f32(p * f32(98.0665)) / f32(101325)))
    v = f32(f32(f32(cs["O2_GANANCIA"] * f32(s[3])) + cs["O2_OFFSET"]) / factor) if factor > 0 else math.nan
    return v, s[3] >= 0 and math.isfinite(v) and abs(v) < 2147483520


def redondear(v):
    return math.floor(v + .5) if v >= 0 else math.ceil(v - .5)


def analizar(rows, cs, perfil="estricto"):
    muestras = [r for r in rows if r["tipo"] in ("tick", "muestra")]
    rx = [r for r in rows if r["tipo"] == "rx"]
    parametros = {r["campos"]["tick"]: r["campos"]["fio2_pct"] for r in rx if r["trama"] == "P"}
    gases = {r["campos"]["tick"]: bool(r["campos"]["estado"]) for r in rx
             if r["trama"] == "L" and r["campos"]["codigo"] == "GAS_FALLA"}
    observadas = [r["campos"] for r in rx if r["trama"] == "L" and r["campos"]["codigo"] in CODIGOS]
    contextos = [r["campos"]["tick"] for r in rx if r["trama"] == "D" and r["campos"]["texto"] == "fio2_sup=GAS_FALLA"]
    versiones = {r["fw"] for r in rows if r["tipo"] == "presentacion"}
    versiones.update(r["campos"]["fw"] for r in rx if r["trama"] == "H")
    finales = [r for r in rows if r["tipo"] == "fin"]
    fin = finales[-1] if finales else {}
    errores = []
    com, fallos, avisos = evaluar(fin, perfil, len(muestras))
    errores.extend(fallos)
    if versiones != {VERSION}: errores.append("Firmware inesperado o reinicio con otra version")
    if fin.get("motivo") != "FIN": errores.append("Captura incompleta")
    if not muestras or any(m["k"] != i for i, m in enumerate(muestras)):
        errores.append("Muestras incompletas o fuera de orden")
    if not parametros or 0 not in parametros: errores.append("Falta consigna P inicial")
    if any(r["trama"] == "E" and r["campos"]["codigo"] in ("WATCHDOG", "TRAMA_INVALIDA") for r in rx):
        errores.append("Reinicio watchdog o trama invalida")
    if perfil == "banco":
        if com["ticks"] != len(muestras): errores.append("Cantidad de ticks incoherente")
        if any(m.get("a_recibida") not in (True, False, 0, 1) for m in muestras):
            errores.append("Falta recepcion A del banco")
        elif sum(not m["a_recibida"] for m in muestras) != com["plazos_vencidos"]:
            errores.append("Plazos vencidos incoherentes")
    f = parametros.get(0, 100)
    origen = None
    estable = None
    armada = False
    gas = False
    estados = [{"activa": False, "mala": None, "buena": None} for _ in CODIGOS]
    esperadas, supresiones, habilitaciones = [], [], []
    # K es 10 ms en este firmware y en ambos transportes de ensayo.
    for m in muestras:
        k = m["k"]
        if origen is None or (k in parametros and parametros[k] != f):
            f = parametros.get(k, f)
            origen, estable, armada = k, None, False
            for e in estados: e.update(mala=None, buena=None)
        if k in gases: gas = gases[k]
        v, valido = medicion(m["s"], cs)
        if valido and abs(v - f) <= 3:
            if estable is None: estable = k
        else: estable = None
        if not armada and ((estable is not None and k - estable >= 300) or k - origen >= 6000):
            armada = True
            habilitaciones.append(k)
        sup = False
        for i, e in enumerate(estados):
            signo = 1 if i == 0 else -1
            disparo, recuperado = f + signo * 5, f + signo * 3
            cambio, suprimida = False, False
            if gas:
                if e["activa"]:
                    e["activa"], cambio, suprimida, sup = False, True, True, True
                e.update(mala=None, buena=None)
            elif not valido: e.update(mala=None, buena=None)
            elif e["activa"]:
                e["mala"] = None
                if (v - recuperado) * signo <= 0:
                    if e["buena"] is None: e["buena"] = k
                    if k - e["buena"] >= 200:
                        e["activa"], cambio, e["buena"] = False, True, None
                else: e["buena"] = None
            else:
                e["buena"] = None
                if armada and (v - disparo) * signo > 0:
                    if e["mala"] is None: e["mala"] = k
                    if k - e["mala"] >= 1000:
                        e["activa"], cambio, e["mala"] = True, True, None
                else: e["mala"] = None
            if cambio:
                esperadas.append({"tick": k, "codigo": CODIGOS[i], "prioridad": "M" if i == 0 else "A",
                                  "estado": int(e["activa"]), "valor": redondear(v) if valido else None,
                                  "limite": disparo if e["activa"] or suprimida else recuperado})
        if sup: supresiones.append(k)
    if observadas != esperadas: errores.append("Transiciones FiO2 difieren del oraculo")
    if contextos != supresiones: errores.append("Falta o sobra contexto de supresion por GAS_FALLA")
    return {"ok": not errores, "firmware": VERSION, "muestras": len(muestras),
            "habilitaciones": habilitaciones, "supresiones_por_gas": supresiones,
            "esperadas": esperadas, "observadas": observadas,
            "activas_finales": [e["activa"] for e in estados], "comunicacion": com,
            "advertencias": avisos, "errores": errores[:30]}


def verificar(captura, fw, perfil="estricto"):
    with Path(captura).open(encoding="utf-8") as f:
        rows = [json.loads(l) for l in f if l.strip()]
    return {"captura": str(captura), **analizar(rows, constantes(fw), perfil)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("captura", type=Path)
    p.add_argument("--firmware", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--perfil-comunicacion", choices=("estricto", "banco"), default="estricto")
    p.add_argument("--salida", type=Path)
    a = p.parse_args()
    r = verificar(a.captura, a.firmware, a.perfil_comunicacion)
    if a.salida: a.salida.write_text(json.dumps(r, indent=2) + "\n", encoding="utf-8")
    print("OK" if r["ok"] else "FALLO", json.dumps(r))
    raise SystemExit(0 if r["ok"] else 1)
