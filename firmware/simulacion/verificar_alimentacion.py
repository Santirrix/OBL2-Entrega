"""ALIM_FALLA: replay independiente del bit0, persistencias y A.buzzer."""
import argparse
import json
from pathlib import Path
from comunicacion_gases import evaluar

VERSION="0.9.11-com"


def analizar(rows, watchdog=False):
    muestras=[r for r in rows if r["tipo"] in ("tick","muestra")]
    rx=[r for r in rows if r["tipo"]=="rx"]
    finales=[r for r in rows if r["tipo"]=="fin"]
    fin=finales[-1] if finales else {}
    errores=[]
    comunicacion, fallos, avisos=evaluar(fin,"estricto",len(muestras))
    errores.extend(fallos)
    versiones={r["fw"] for r in rows if r["tipo"]=="presentacion"}
    versiones.update(r["campos"]["fw"] for r in rx if r["trama"]=="H")
    if versiones!={VERSION}: errores.append("Firmware inesperado")
    if fin.get("motivo")!="FIN": errores.append("Captura incompleta")
    if not muestras or any(m["k"]!=i for i,m in enumerate(muestras)):
        errores.append("Muestras incompletas o desordenadas")
    eventos_wd=[r["campos"] for r in rx if r["trama"]=="E" and r["campos"]["codigo"]=="WATCHDOG"]
    if watchdog:
        if len(eventos_wd)!=1 or eventos_wd[0]["tick"]!=0: errores.append("Falta causa watchdog simulada inicial")
    elif eventos_wd: errores.append("Watchdog inesperado")
    if any(r["trama"]=="E" and r["campos"]["codigo"]=="TRAMA_INVALIDA" for r in rx):
        errores.append("Tramas invalidas")
    activa=False
    desde=None
    esperadas=[]
    zumbador=[]
    for m in muestras:
        k,din=m["k"],m["s"][4]
        if type(din) is not int or not 0<=din<=255:
            errores.append(f"din invalido en {k}");desde=None;continue
        presente=bool(din & 1)
        if presente!=activa: desde=None
        else:
            if desde is None: desde=k
            if k-desde >= (100 if activa else 10):
                activa=not presente;desde=None
                esperadas.append({"tick":k,"codigo":"ALIM_FALLA","prioridad":"A","estado":int(activa),"valor":int(presente),"limite":1})
        esperado=int(activa or watchdog)
        if m["a"][4]!=esperado: errores.append(f"Buzzer={m['a'][4]} en {k}, esperado {esperado}")
        zumbador.append(esperado)
    observadas=[r["campos"] for r in rx if r["trama"]=="L" and r["campos"]["codigo"]=="ALIM_FALLA"]
    if observadas!=esperadas: errores.append("Transiciones ALIM_FALLA difieren del oraculo")
    return {"ok":not errores,"firmware":VERSION,"muestras":len(muestras),"watchdog_simulado":watchdog,
            "esperadas":esperadas,"observadas":observadas,"activa_final":activa,
            "ticks_buzzer_activo":sum(zumbador),"comunicacion":comunicacion,"advertencias":avisos,"errores":errores[:30]}


def verificar(captura,watchdog=False):
    with Path(captura).open(encoding="utf-8") as f: rows=[json.loads(l) for l in f if l.strip()]
    return {"captura":str(captura),**analizar(rows,watchdog)}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("captura",type=Path);p.add_argument("--salida",type=Path)
    a=p.parse_args();r=verificar(a.captura)
    if a.salida:a.salida.write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
    print("OK" if r["ok"] else "FALLO",json.dumps(r));raise SystemExit(0 if r["ok"] else 1)
