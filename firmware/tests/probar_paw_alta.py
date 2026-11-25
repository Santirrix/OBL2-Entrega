"""Compila, prueba PAW_ALTA y ejecuta regresion y dos eventos con recuperacion."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path("."))
    p.add_argument("--fuentes",type=Path)
    p.add_argument("--referencia",type=Path)
    p.add_argument("--salida",type=Path,default=Path("resultados/fase5_paw_alta"))
    p.add_argument("--duracion",type=int,default=300)
    args=p.parse_args()
    if args.duracion<120:p.error("Usar al menos 120 s para incluir evento60, fin90 y recuperacion.")
    repo=args.repo.resolve()
    firmware=args.fuentes.resolve() if args.fuentes else repo/"firmware"
    cmd=[sys.executable,str(firmware/"tests/matriz_host.py"),"--repo",str(repo),
         "--fuentes",str(firmware),"--duracion",str(args.duracion),"--salida",str(args.salida/"matriz")]
    if args.referencia:cmd += ["--referencia",str(args.referencia)]
    subprocess.run(cmd,check=True)
    sys.path.insert(0,str(firmware/"simulacion"))
    from verificar_paw_alta import verificar
    for test in ("test_verificar_paw_alta.py","test_verificar_cortes_presion.py"):
        subprocess.run([sys.executable,str(firmware/"simulacion"/test)],check=True)
    eventos=[]
    for factor in (5,10):
        destino=args.salida/f"aumento_r{factor}"
        subprocess.run([sys.executable,str(firmware/"tests/banco_host.py"),"--repo",str(repo),
            "--firmware",str(firmware/"tests/build/control_host.exe"),"--duracion",str(args.duracion),
            "--evento",f"aumento_r:{factor}@60","--evento","fin_evento@90", "--salida",str(destino)],check=True)
        captura=max(destino.glob("banco_*.jsonl"),key=lambda p:p.stat().st_mtime)
        r=verificar(captura,"recuperacion")
        r["captura"]=str(captura)
        r["factor_r"]=factor
        (destino/"verificacion_paw_alta.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
        eventos.append(r)
        print("PAW_ALTA aumento_r",factor,"OK" if r["ok"] else "FALLO",
              "activaciones",r["activaciones"],"resoluciones",r["resoluciones"])
    matriz=json.loads((args.salida/"matriz/resumen_matriz.json").read_text(encoding="utf-8"))
    ok=all(r["paw_alta"]["ok"] for r in matriz) and all(r["ok"] for r in eventos)
    resumen={"ok":ok,"firmware":"0.9.11-com","matriz":str(args.salida/"matriz/resumen_matriz.json"),
             "eventos":eventos}
    (args.salida/"verificacion_paw_alta.json").write_text(json.dumps(resumen,indent=2)+"\n",encoding="utf-8")
    print("OK: PAW_ALTA activa con 2 cortes y resuelve con 2 ciclos sin corte; regresion OK." if ok else
          "VALIDACION PENDIENTE: revisar verificacion_paw_alta.json.")
    return 0 if ok else 1


if __name__=="__main__":raise SystemExit(main())
