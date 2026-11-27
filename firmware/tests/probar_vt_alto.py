"""VT_ALTO y regresion de PEEP_BAJA y PAW."""
import argparse,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,default=Path("."));p.add_argument("--fuentes",type=Path);p.add_argument("--salida",type=Path,default=Path("resultados/fase5_vt_alto"));p.add_argument("--duracion",type=int,default=300);a=p.parse_args()
repo=a.repo.resolve();fw=a.fuentes.resolve() if a.fuentes else repo/"firmware"
def run(*cmd):subprocess.run([str(x) for x in cmd],check=True)
run(sys.executable,fw/"tests/probar_peep_baja.py","--repo",repo,"--fuentes",fw,"--duracion",a.duracion,"--salida",a.salida/"regresion")
unit=fw/"tests/build/vt_alto.exe"
run("g++","-std=c++11","-Wall","-Wextra","-Werror",fw/"tests/vt_alto.cpp",fw/"firmware_base/alarma_vt_alto.cpp","-o",unit)
run(unit)
run(sys.executable,fw/"tests/protocolo_vt_alto.py","--repo",repo,"--firmware",fw/"tests/build/control_host.exe","--salida",a.salida/"protocolo")
revisadas=0
for cap in (a.salida/"regresion").rglob("banco_*.jsonl"):
 for l in cap.open(encoding="utf-8"):
  r=json.loads(l)
  if r["tipo"]=="rx" and r["trama"]=="L" and r["campos"]["codigo"]=="VT_ALTO":raise SystemExit("VT_ALTO inesperado en "+str(cap))
 revisadas+=1
res={"ok":True,"firmware":"0.9.11-com","capturas_sin_vt_alto_inesperado":revisadas,"regresion":str(a.salida/"regresion/verificacion_peep_baja.json"),"protocolo":json.loads((a.salida/"protocolo/verificacion_protocolo_vt_alto.json").read_text())}
(a.salida/"verificacion_vt_alto.json").write_text(json.dumps(res,indent=2)+"\n",encoding="utf-8")
print("OK: VT_ALTO activacion, recuperacion, invalidez y regresion")
