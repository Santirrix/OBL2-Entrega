"""APNEA con fallo inyectado de secuenciador, respuesta e inhibiciones."""
import argparse,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,default=Path("."));p.add_argument("--fuentes",type=Path);p.add_argument("--salida",type=Path,default=Path("resultados/fase5_apnea"));p.add_argument("--duracion",type=int,default=300);a=p.parse_args()
repo=a.repo.resolve();fw=a.fuentes.resolve() if a.fuentes else repo/"firmware"
a.salida.mkdir(parents=True,exist_ok=True)
(a.salida/"verificacion_apnea.json").write_text(json.dumps({"ok":False,"firmware":"0.9.11-com","estado":"Ensayo iniciado, no finalizado"},indent=2)+"\n")
def run(*cmd):subprocess.run([str(x) for x in cmd],check=True)
run(sys.executable,fw/"tests/probar_vt_bajo.py","--repo",repo,"--fuentes",fw,"--duracion",a.duracion,"--salida",a.salida/"regresion")
build=fw/"tests/build";unit=build/"apnea.exe"
run("g++","-std=c++11","-Wall","-Wextra","-Werror",fw/"tests/apnea.cpp",fw/"firmware_base/alarma_apnea.cpp","-o",unit);run(unit)
nombres=["control.cpp","gestion_gases.cpp","alarma_apnea.cpp","configuracion.cpp","calibracion_mezclador.cpp","medicion_flujo.cpp","medicion_o2.cpp"]
control_unit=build/"control_unitario.exe"
run("g++","-std=c++11","-Wall","-Wextra","-Werror","-I"+str(fw/"tests"),fw/"tests/control_unitario.cpp",*[fw/"firmware_base"/n for n in nombres],"-o",control_unit);run(control_unit)
from protocolo_apnea import probar
resultados=[probar(repo,build/"control_host.exe",a.salida/"protocolo","llenado")]
for nombre,desde,hasta,casos in [
 ("primero",0,800,["primer_inicio","presion"]),
 ("marcha",1000,1800,["en_marcha"]),
 ("permanente",0,6000,["persistente"]),
 ("inhibiciones",2000,3000,["inhibiciones"])]:
 exe=build/("apnea_"+nombre+".exe")
 run("g++","-std=c++11","-Wall","-Wextra","-Werror","-I"+str(fw/"tests"),
     "-DENSAYO_FALLO_SECUENCIADOR=1",f"-DENSAYO_APNEA_DESDE={desde}UL",f"-DENSAYO_APNEA_HASTA={hasta}UL",
     fw/"tests/firmware_host.cpp",*sorted((fw/"firmware_base").glob("*.cpp")),"-o",exe)
 for caso in casos:resultados.append(probar(repo,exe,a.salida/"protocolo",caso))
revisadas=0
for cap in (a.salida/"regresion").rglob("banco_*.jsonl"):
 normal=False
 for l in cap.open(encoding="utf-8"):
  r=json.loads(l)
  if r["tipo"]=="rx" and r["trama"]=="D" and "seq_fault=0" in r["campos"]["texto"]:normal=True
  if r["tipo"]=="rx" and r["trama"]=="L" and r["campos"]["codigo"]=="APNEA":raise SystemExit("APNEA inesperada en "+str(cap))
 if not normal:raise SystemExit("Falta identificacion seq_fault=0 en "+str(cap))
 revisadas+=1
res={"ok":True,"firmware":"0.9.11-com","capturas_sin_apnea_inesperada":revisadas,"regresion":str(a.salida/"regresion/verificacion_vt_bajo.json"),"casos":resultados,"ensayo_fallo_en_firmware_normal":False}
(a.salida/"verificacion_apnea.json").write_text(json.dumps(res,indent=2)+"\n",encoding="utf-8")
print("OK: APNEA arranque, plazo, recuperacion, respuesta segura, inhibiciones y regresion")
