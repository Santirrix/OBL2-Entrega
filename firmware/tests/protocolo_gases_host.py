"""Fixture adaptativa GAS_FALLA con sketch real compilado para PC."""
import argparse,json,queue,subprocess,sys,threading
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--firmware",type=Path,required=True);p.add_argument("--salida",type=Path,required=True);a=p.parse_args()
fw=Path(__file__).resolve().parents[1];sys.path.insert(0,str(fw/"simulacion"));sys.path.insert(0,str(a.repo.resolve()/"banco_pruebas_estudiantes/banco_pruebas"))
from ensayo_gases import CASOS,Enlace,probar
from banco_lib.protocolo import armar,parsear
resultados=[]
for caso in CASOS:
 proc=subprocess.Popen([str(a.firmware.resolve())],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE);cola=queue.Queue()
 def recibir():
  for l in iter(proc.stdout.readline,b""):cola.put(l)
  cola.put(None)
 threading.Thread(target=recibir,daemon=True).start()
 def leer():
  try:
   l=cola.get(timeout=.1)
   if l is None:return b""
   return l
  except queue.Empty:return b""
 def escribir(datos):proc.stdin.write(datos);proc.stdin.flush()
 raw=bytearray();rows=[];enlace=Enlace(leer,escribir,parsear,raw,rows);dest=a.salida/caso
 def terminar(e):
  proc.stdin.close();proc.wait(timeout=5)
  while True:
   l=cola.get(timeout=5)
   if l is None:break
   e.raw.extend(l);t,c=parsear(l.decode());e.rows.append({"tipo":"rx","trama":t,"campos":c})
 try:resultados.append(probar(enlace,armar,fw,dest,caso,terminar))
 finally:
  dest.mkdir(parents=True,exist_ok=True);(dest/"transporte_recibido.txt").write_bytes(raw)
  if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
(a.salida/"verificacion_gases_host.json").write_text(json.dumps({"ok":True,"firmware":"0.9.11-com","casos":resultados},indent=2)+"\n")
