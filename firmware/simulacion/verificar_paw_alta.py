"""Reproduce la regla 2/2 desde R+D y exige las L exactas de PAW_ALTA."""
import argparse
import json
import math
from pathlib import Path
import re

VERSION="0.9.11-com"
DIAG=re.compile(r"^prev=([01]) corte=([01]) fin=([0-6]) pulso=([01]) autopeep=([01]) cont=([01])$")


def verificar(ruta,esperar="ninguna"):
    rs={};ds={};ps=[];alarmas=[];errores=[];version=None;fin=None
    with Path(ruta).open(encoding="utf-8-sig") as f:
        for linea in f:
            x=json.loads(linea)
            if x.get("tipo")=="presentacion":version=x.get("fw")
            if x.get("tipo")=="fin":fin=x
            if x.get("tipo")!="rx":continue
            t=x["trama"];c=x["campos"]
            if t=="R":
                if c["tick"] in rs:errores.append("R duplicada")
                rs[c["tick"]]=c
            elif t=="D" and c.get("texto","").startswith("prev="):
                m=DIAG.fullmatch(c["texto"])
                if not m:
                    errores.append("D de presion incompleta o invalida");continue
                if c["tick"] in ds:errores.append("D duplicado")
                ds[c["tick"]]=dict(zip(("prev","corte","fin","pulso","autopeep","cont"),map(int,m.groups())))
            elif t=="P":ps.append(c)
            elif t=="L" and c["codigo"]=="PAW_ALTA":alarmas.append(c)
    if version!=VERSION:errores.append(f"Version inesperada: {version}")
    if not fin or fin.get("motivo")!="FIN":errores.append("No termino FIN")
    if fin and (fin.get("tramas_invalidas",0) or fin.get("reinicios",0)):
        errores.append("Tramas invalidas o reinicios")
    if not rs or set(rs)!=set(ds):errores.append("Se requiere un D de presion por R")
    if not ps:errores.append("Sin parametros P")
    activa=False;con=sin=0;firma=None;esperadas=[];detalle=[]
    for tick,r in sorted(rs.items()):
        d=ds.get(tick)
        p=next((p for p in reversed(ps) if p["tick"]<=tick),None)
        if d is None or p is None:continue
        nueva=tuple(p[k] for k in ("vt_ml","fr_x10","ie_x10","peep_x10","plim_x10","fio2_pct"))
        if firma is not None and nueva!=firma:con=sin=0
        firma=nueva
        if bool(d["corte"])!=(d["fin"] in (4,6)) or d["corte"] and not d["prev"]:
            errores.append(f"Diagnostico incoherente en {tick}")
        antes=activa
        valor=r.get("ppico_x10")
        valido=d["cont"] and isinstance(valor,(int,float)) and math.isfinite(valor) and p["plim_x10"]>0
        if not valido:
            con=sin=0
        elif d["corte"]:
            con=min(2,con+1);sin=0
            if not activa and con==2:activa=True
        else:
            con=0;sin=min(2,sin+1)
            if activa and sin==2:activa=False
        if antes!=activa:
            esperadas.append({"tick":tick,"codigo":"PAW_ALTA","prioridad":"A",
                              "estado":1 if activa else 0,"valor":valor,"limite":p["plim_x10"]})
        detalle.append({"tick":tick,"preventivo":d["prev"],"corte":d["corte"],
                        "continuo":d["cont"],"activa_esperada":activa})
    if alarmas!=esperadas:errores.append("Las transiciones L no coinciden con la regla 2/2, sus ticks o unidades")
    activaciones=sum(a["estado"]==1 for a in alarmas)
    resoluciones=sum(a["estado"]==0 for a in alarmas)
    if esperar=="ninguna" and alarmas:errores.append("PAW_ALTA inesperada en caso normal")
    if esperar=="activa" and (not activaciones or not activa):
        errores.append("No se demostro activacion persistente")
    if esperar=="recuperacion" and (not activaciones or not resoluciones or activa):
        errores.append("No se demostro activacion y recuperacion")
    return {"ok":not errores,"firmware":version,"expectativa":esperar,
            "ciclos":len(rs),"activaciones":activaciones,"resoluciones":resoluciones,
            "activa_final":activa,"esperadas":esperadas,"observadas":alarmas,
            "detalle":detalle,"errores":errores}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("captura",type=Path)
    p.add_argument("--esperar",choices=["ninguna","activa","recuperacion"],default="ninguna")
    p.add_argument("--salida",type=Path)
    args=p.parse_args()
    r=verificar(args.captura,args.esperar)
    if args.salida:args.salida.write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
    resumen={k:v for k,v in r.items() if k!="detalle"}
    print("OK" if r["ok"] else "FALLO",json.dumps(resumen))
    return 0 if r["ok"] else 1


if __name__=="__main__":raise SystemExit(main())
