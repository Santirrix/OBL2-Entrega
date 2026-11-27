"""PEEP_BAJA y regresion completa PAW_BAJA/PAW_ALTA."""
import argparse,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,default=Path("."));p.add_argument("--fuentes",type=Path);p.add_argument("--salida",type=Path,default=Path("resultados/fase5_peep_baja"));p.add_argument("--duracion",type=int,default=300);a=p.parse_args()
repo=a.repo.resolve();fw=a.fuentes.resolve() if a.fuentes else repo/"firmware"
def run(*cmd):subprocess.run([str(x) for x in cmd],check=True)
# Orquestador anterior compila el host y exige OK en matriz, desconexiones y R5/R10.
run(sys.executable,fw/"tests/probar_paw_baja.py","--repo",repo,"--fuentes",fw,"--duracion",a.duracion,"--salida",a.salida/"regresion")
unit=fw/"tests/build/peep_baja.exe"
run("g++","-std=c++11","-Wall","-Wextra","-Werror",fw/"tests/peep_baja.cpp",fw/"firmware_base/alarma_peep_baja.cpp","-o",unit)
run(unit)
run(sys.executable,fw/"tests/protocolo_peep_baja.py","--repo",repo,"--firmware",fw/"tests/build/control_host.exe","--salida",a.salida/"protocolo")
# Ninguna activacion PEEP_BAJA en escenarios normales ni desconexiones dominadas por PAW_BAJA.
revisadas=0
for cap in (a.salida/"regresion").rglob("banco_*.jsonl"):
 for l in cap.open(encoding="utf-8"):
  r=json.loads(l)
  if r["tipo"]=="rx" and r["trama"]=="L" and r["campos"]["codigo"]=="PEEP_BAJA":raise SystemExit("PEEP_BAJA inesperada en "+str(cap))
 revisadas+=1
res={"ok":True,"firmware":"0.9.11-com","capturas_sin_peep_inesperada":revisadas,"regresion":str(a.salida/"regresion/verificacion_paw_baja.json"),"protocolo":json.loads((a.salida/"protocolo/verificacion_protocolo_peep.json").read_text())}
(a.salida/"verificacion_peep_baja.json").write_text(json.dumps(res,indent=2)+"\n",encoding="utf-8")
print("OK: PEEP_BAJA activacion, recuperacion, inhibicion y regresion")
