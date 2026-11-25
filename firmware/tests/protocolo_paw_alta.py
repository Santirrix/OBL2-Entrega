"""Ejercita el sketch real: checksum, orden A, transiciones L y nueva sesion."""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--firmware",type=Path,required=True)
    args=p.parse_args()
    sys.path.insert(0,str(args.repo/"banco_pruebas_estudiantes/banco_pruebas"))
    from banco_lib.protocolo import armar,parsear
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"firmware_base"))
    import re
    header=(Path(__file__).resolve().parents[1]/"firmware_base/calibracion_sensores.h").read_text()
    def constante(nombre):
        return float(re.search(r"\b"+nombre+r"\s*=\s*([-+\d.eE]+)f",header).group(1))
    def lectura(tick,presion):
        mv=round(constante("PAW_CERO_MV")+presion*44.129925)
        return armar("S",tick,round(constante("DP_CERO_PA")*60),mv,
                     round(constante("PRES_CERO_MV")+.81*4500),10000,1)
    def ejecutar(entrada):
        proc=subprocess.run([str(args.firmware.resolve())],input=entrada,
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
        lineas=proc.stdout.splitlines(keepends=True)
        assert all(len(l)<=64 for l in lineas),"Trama de mas de 64 bytes"
        return [(parsear(l.decode()),len(l)) for l in lineas]
    datos=armar("K",1,10,60)+b"".join(lectura(k,34 if k<600 else 15) for k in range(1200))+armar("X",1199,"FIN")
    frames=ejecutar(datos)
    alarmas=[c for (t,c),_ in frames if t=="L"]
    assert [(c["tick"],c["codigo"],c["prioridad"],c["estado"],c["limite"]) for c in alarmas]==[
        (599,"PAW_ALTA","A",1,350),(1199,"PAW_ALTA","A",0,350)],alarmas
    ultimo_a=None;tam=0;maximo=0
    for (tipo,c),largo in frames:
        if tipo=="A":
            maximo=max(maximo,tam);tam=0;ultimo_a=c["tick"]
        if ultimo_a is not None:tam+=largo
        if tipo=="L":assert ultimo_a==c["tick"],"L se envio antes de A"
    maximo=max(maximo,tam)
    assert maximo<=250, f"Presupuesto por tick excedido: {maximo}"
    # FIN no debe inventar recuperacion; K debe limpiar la persistencia de otra sesion.
    bloque=armar("K",1,10,60)+b"".join(lectura(k,34) for k in range(600))+armar("X",599,"FIN")
    nuevo=armar("K",1,10,60)+b"".join(lectura(k,34) for k in range(300))+armar("X",299,"FIN")
    frames=ejecutar(bloque+nuevo)
    alarmas=[c for (t,c),_ in frames if t=="L"]
    assert len(alarmas)==1 and alarmas[0]["estado"]==1,alarmas
    print("OK: sketch real, L activa/resuelta, XOR, A primero, nueva sesion; max bytes/tick",maximo)


if __name__=="__main__":
    main()
