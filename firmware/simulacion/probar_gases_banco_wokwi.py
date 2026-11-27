"""GAS_FALLA en Wokwi con el banco docente y sus eventos reales de suministro."""
import argparse,json,subprocess,sys
from pathlib import Path
from ensayo_gases import Enlace
from capturas_gases_wokwi import verificar_caso
CASOS={"o2_bloqueada":["caida_o2@60","fin_evento@90"],
       "aire_sin_uso":["caida_aire@60","fin_evento@90"],
       "o2_degradada":["caida_o2:1.2@60","fin_evento@90"],
       "ambas":["caida_o2@60","caida_aire@70","fin_evento@90","fin_evento@110"]}
p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,default=Path("."));p.add_argument("--puerto",default="rfc2217://localhost:4000");p.add_argument("--caso",choices=[*CASOS,"todas"],default="todas");p.add_argument("--duracion",type=int,default=300);p.add_argument("--salida",type=Path,default=Path("resultados/wokwi098_gases"))
p.add_argument("--perfil-comunicacion",choices=["estricto","banco"],default="estricto")
p.add_argument("--continuar",action="store_true",help="Revalidar capturas existentes y ejecutar solo casos pendientes")
a=p.parse_args()
if a.duracion<180:p.error("Usar al menos180s para sondeos y recuperacion")
if not a.puerto.startswith("rfc2217://"):p.error("Usar RFC2217 de Wokwi")
repo=a.repo.resolve();fw=Path(__file__).resolve().parents[1];sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"))
from banco_lib.protocolo import armar,parsear
import serial
seleccionados=list(CASOS) if a.caso=="todas" else [a.caso]
resultados={};a.salida.mkdir(parents=True,exist_ok=True);resumen=a.salida/"verificacion_gases_wokwi.json"
def guardar():
 orden=[resultados[n] for n in seleccionados if n in resultados]
 resumen.write_text(json.dumps({"ok":len(orden)==len(seleccionados) and all(r["ok"] for r in orden),
   "firmware":"0.9.11-com","modo":"banco_docente","perfil_comunicacion":a.perfil_comunicacion,
   "casos":orden,"pendientes":[n for n in seleccionados if n not in resultados]},indent=2)+"\n",encoding="utf-8")
def evaluar(nombre,cap,reutilizada):
 r=verificar_caso(cap,fw,nombre,CASOS[nombre],a.duracion,a.perfil_comunicacion)
 r["reutilizada"]=reutilizada
 dest=a.salida/nombre
 # Conservar el veredicto antiguo: cada perfil tiene su propio archivo.
 (dest/("verificacion_gases_"+a.perfil_comunicacion+".json")).write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
 resultados[nombre]=r;guardar()
 for aviso in r["advertencias"]:print("AVISO",nombre,aviso,flush=True)
 if not r["ok"]:raise RuntimeError("Verificacion GAS fallida: "+str(r["errores"]))
 print("REUTILIZADA" if reutilizada else "WOKWI BANCO",nombre,"OK",r["observadas"],flush=True)
guardar()
pendientes=[]
for nombre in seleccionados:
 caps=list((a.salida/nombre).glob("banco_*.jsonl"))
 if a.continuar and caps:
  evaluar(nombre,max(caps,key=lambda x:x.stat().st_mtime),True)
 else:pendientes.append(nombre)
if pendientes:
 # Revisar HEX, parametros e inyeccion antes de gastar una corrida completa.
 raw=bytearray();rows=[]
 with serial.serial_for_url(a.puerto,baudrate=250000,timeout=.1) as ser:
  e=Enlace(ser.readline,ser.write,parsear,raw,rows)
  try:
   e.hasta(lambda t,c:t=="H",20);ser.write(armar("K",1,10,60));c=e.hasta(lambda t,c:t=="P")
   if [c[k] for k in ("vt_ml","fr_x10","ie_x10","peep_x10","plim_x10","fio2_pct")]!=[400,200,20,150,350,100]:raise RuntimeError("Parametros incorrectos: "+str(c))
   e.hasta(lambda t,c:t=="D" and c["texto"].startswith("seq_fault="))
  finally:
   ser.write(armar("X",0,"PREVIO"));(a.salida/"preflight.txt").write_bytes(raw)
  e.hasta(lambda t,c:t=="H")
  (a.salida/"preflight.txt").write_bytes(raw)
for nombre in pendientes:
 dest=a.salida/nombre
 cmd=[sys.executable,str(fw/"simulacion/banco_wokwi.py"),"--puerto",a.puerto,"--equipo",str(repo/"equipo.json"),
      "--escenario","sano","--sensores","prueba02","--semilla","2","--duracion",str(a.duracion),"--sin-procesamiento","--rapido","--salida",str(dest)]
 for ev in CASOS[nombre]:cmd.extend(["--evento",ev])
 subprocess.run(cmd,check=True)
 cap=max(dest.glob("banco_*.jsonl"),key=lambda x:x.stat().st_mtime)
 evaluar(nombre,cap,False)
guardar()
print("OK: Wokwi GAS_FALLA banco",a.caso,"perfil",a.perfil_comunicacion)
