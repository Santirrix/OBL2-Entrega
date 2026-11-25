"""Compila sketch, prueba inhibiciones, matriz y desconexiones con recuperacion."""
import argparse,json,subprocess,sys
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--repo",type=Path,default=Path("."));p.add_argument("--fuentes",type=Path)
 p.add_argument("--salida",type=Path,default=Path("resultados/fase5_paw_baja"))
 p.add_argument("--duracion",type=int,default=300);a=p.parse_args()
 if a.duracion<120:p.error("Duracion minima 120 s")
 repo=a.repo.resolve();fw=a.fuentes.resolve() if a.fuentes else repo/"firmware"
 build=fw/"tests/build";build.mkdir(exist_ok=True,parents=True);exe=build/"control_host.exe"
 def ejecutar(*cmd):subprocess.run([str(x) for x in cmd],check=True)
 ejecutar("g++","-std=c++11","-Wall","-Wextra","-Werror","-I"+str(fw/"tests"),fw/"tests/firmware_host.cpp",*sorted((fw/"firmware_base").glob("*.cpp")),"-o",exe)
 unit=build/"paw_baja.exe"
 ejecutar("g++","-std=c++11","-Wall","-Wextra","-Werror",fw/"tests/paw_baja.cpp",fw/"firmware_base/alarma_paw_baja.cpp","-o",unit)
 ejecutar(unit)
 for script in ("protocolo_paw_baja.py","protocolo_paw_alta.py"):
  ejecutar(sys.executable,fw/"tests"/script,"--repo",repo,"--firmware",exe)
 ejecutar(sys.executable,fw/"tests/matriz_host.py","--repo",repo,"--fuentes",fw,"--ejecutable",exe,"--duracion",a.duracion,"--salida",a.salida/"matriz")
 sys.path.insert(0,str(fw/"simulacion"))
 ejecutar(sys.executable,fw/"simulacion/test_verificar_paw_baja.py")
 from verificar_paw_baja import verificar
 resultados=[]
 for cap in sorted((a.salida/"matriz").glob("*/banco_*.jsonl")):
  r=verificar(cap,None);resultados.append(r)
  assert r["ok"],r
 # Distintas fases y desconexion ya presente antes del primer pulso.
 for nombre,esc,param,inicio in [
  ("arranque","sano",[400,200,20,150,350,100],0),
  ("inspiracion","sano",[400,200,20,150,350,100],60.8),
  ("espiracion","sano",[400,200,20,150,350,100],62),
  ("epoc_arranque","epoc",[400,120,30,50,350,40],0),
  ("epoc_estable","epoc",[400,120,30,50,350,40],62)]:
  destino=a.salida/nombre
  ejecutar(sys.executable,fw/"tests/banco_host.py","--repo",repo,"--firmware",exe,
   "--escenario",esc,"--parametros",*param,"--duracion",a.duracion,
   "--evento",f"desconexion@{inicio}","--evento","fin_evento@90","--salida",destino)
  cap=max(destino.glob("banco_*.jsonl"),key=lambda x:x.stat().st_mtime)
  r=verificar(cap,inicio);resultados.append(r)
  (destino/"verificacion_paw_baja.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
  print(nombre,"OK" if r["ok"] else "FALLO",r)
 from verificar_paw_alta import verificar as verificar_alta
 altas=[]
 for factor in (5,10):
  destino=a.salida/f"paw_alta_r{factor}"
  ejecutar(sys.executable,fw/"tests/banco_host.py","--repo",repo,"--firmware",exe,"--duracion",a.duracion,
   "--evento",f"aumento_r:{factor}@60","--evento","fin_evento@90","--salida",destino)
  cap=max(destino.glob("banco_*.jsonl"),key=lambda x:x.stat().st_mtime)
  r=verificar_alta(cap,"recuperacion");altas.append(r)
  resultados.append(verificar(cap,None))
 resumen={"ok":all(r["ok"] for r in resultados) and all(r["ok"] for r in altas),"regresion_paw_alta":altas,"firmware":"0.9.11-com","casos":resultados}
 (a.salida/"verificacion_paw_baja.json").write_text(json.dumps(resumen,indent=2)+"\n",encoding="utf-8")
 print("OK: PAW_BAJA, desconexion <=3 s, arranque e inhibiciones" if resumen["ok"] else "FALLO: revisar verificacion_paw_baja.json")
 return 0 if resumen["ok"] else 1
if __name__=="__main__":raise SystemExit(main())
