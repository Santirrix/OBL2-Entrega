"""GAS_FALLA: regresion, unitario, cuatro fixtures y cinco eventos del banco."""
import argparse,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,default=Path("."));p.add_argument("--fuentes",type=Path);p.add_argument("--salida",type=Path,default=Path("resultados/fase5_gases"));p.add_argument("--duracion",type=int,default=300)
p.add_argument("--continuar",action="store_true",help="Reutilizar regresion aprobada y binarios existentes; comprobar compatibilidad antes de ejecutar")
a=p.parse_args()
if a.duracion<180:p.error("Usar al menos180s para sondeos y recuperacion")
repo=a.repo.resolve();fw=a.fuentes.resolve() if a.fuentes else repo/"firmware"
a.salida.mkdir(parents=True,exist_ok=True);resumen=a.salida/"verificacion_gases.json";resumen.write_text(json.dumps({"ok":False,"estado":"Iniciado, no finalizado"})+"\n")
def run(*cmd):
 try:subprocess.run([str(x) for x in cmd],check=True)
 except OSError as error:
  estado="App Control bloqueo un ejecutable; prueba NO aprobada" if getattr(error,"winerror",None)==4551 else str(error)
  resumen.write_text(json.dumps({"ok":False,"estado":estado,"comando":[str(x) for x in cmd]},indent=2)+"\n",encoding="utf-8")
  print(estado,flush=True)
  print("No se omitio la prueba ni se cambio la politica de Windows.",flush=True)
  raise SystemExit(1)
from continuacion_gases import preparar_continuacion,guardar_estado
build=fw/"tests/build";exe=build/"control_host.exe";unit=build/"gases.exe"
try:
 if a.continuar:
  preparar_continuacion(fw,a.salida,a.duracion)
  print("CONTINUACION: regresion aprobada y compatible; se reutilizan los mismos binarios, sin recompilar.",flush=True)
 else:
  run(sys.executable,fw/"tests/probar_apnea.py","--repo",repo,"--fuentes",fw,"--duracion",a.duracion,"--salida",a.salida/"regresion")
  run("g++","-std=c++11","-Wall","-Wextra","-Werror",fw/"tests/gases.cpp",fw/"firmware_base/gestion_gases.cpp","-o",unit)
  guardar_estado(fw,a.salida,a.duracion)
except (RuntimeError,ValueError,KeyError,OSError) as error:
 resumen.write_text(json.dumps({"ok":False,"estado":"No se puede continuar: "+str(error)},indent=2)+"\n",encoding="utf-8")
 print("No se puede continuar:",error,flush=True);raise SystemExit(1)
run(unit)
run(sys.executable,fw/"tests/test_verificar_gases.py")
run(sys.executable,fw/"tests/test_enlace_gases.py",repo)
run(sys.executable,fw/"tests/protocolo_gases_host.py","--repo",repo,"--firmware",exe,"--salida",a.salida/"fixture")
sys.path.insert(0,str(fw/"simulacion"));from verificar_gases import verificar
normales=[]
for cap in (a.salida/"regresion").rglob("banco_*.jsonl"):
 r=verificar(cap,fw,"ninguna");assert r["ok"] and r["estados_finales"]==[1,1],r;normales.append(r)
casos=[]
for nombre,evt,fio,eventos in [
 ("o2_bloqueada","caida_o2@60",100,["fin_evento@90"]),
 ("aire_bloqueada","caida_aire@60",21,["fin_evento@90"]),
 ("aire_sin_uso","caida_aire@60",100,["fin_evento@90"]),
 ("o2_degradada","caida_o2:1.2@60",100,["fin_evento@90"]),
 ("ambas","caida_o2@60",100,["caida_aire@70","fin_evento@90","fin_evento@110"])]:
 dest=a.salida/"banco"/nombre
 cmd=[sys.executable,fw/"tests/banco_host.py","--repo",repo,"--firmware",exe,"--duracion",a.duracion,
      "--parametros",400,200,20,150,350,fio,"--salida",dest,"--evento",evt]
 for e in eventos:cmd.extend(["--evento",e])
 run(*cmd);cap=max(dest.glob("banco_*.jsonl"),key=lambda x:x.stat().st_mtime);r=verificar(cap,fw);r["caso"]=nombre
 if nombre=="o2_degradada" and not any(c["linea"]==2 and c["estado"]==2 for c in r["cambios_lineas"]):r["ok"]=False;r["errores"].append("No confirma degradada")
 if nombre=="ambas" and not all(r["bloqueos"]):r["ok"]=False;r["errores"].append("No confirma ambas bloqueadas")
 (dest/"verificacion_gases.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8");casos.append(r)
 assert r["ok"],r
 print("BANCO GAS",nombre,"OK",r["observadas"])
res={"ok":True,"firmware":"0.9.11-com","regresion_reutilizada":a.continuar,"capturas_normales":len(normales),"banco":casos,
     "fixture":json.loads((a.salida/"fixture/verificacion_gases_host.json").read_text()),"regresion":str(a.salida/"regresion/verificacion_apnea.json"),
     "pendiente":"FiO2 integrada; sus pruebas especificas se ejecutan en probar_fio2.py"}
resumen.write_text(json.dumps(res,indent=2)+"\n",encoding="utf-8")
print("OK: GAS_FALLA estados, fallback, sondeos, recuperacion global y regresion")
