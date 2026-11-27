"""Repite en Wokwi las pruebas de presion sintetica del sketch de escritorio."""
import argparse,sys,time
from pathlib import Path

def ejecutar_serie(ser,entrada,parsear,registro,validar=None):
 def recibir(hasta,segundos=5):
  fin=time.monotonic()+segundos
  while time.monotonic()<fin:
   linea=ser.readline()
   if not linea:continue
   registro.extend(linea)
   tipo,campos=parsear(linea.decode("ascii"))
   if validar:validar(tipo,campos)
   if tipo=="H" and campos.get("fw")!="0.9.11-com":
    raise RuntimeError("HEX incorrecto: "+str(campos))
   if hasta(tipo,campos):return tipo,campos
  raise TimeoutError("No se recibio la respuesta esperada. Revisar simulacion, HEX y puerto.")
 # H tambien delimita la finalizacion de la sesion anterior.
 recibir(lambda t,c:t=="H",20)
 inicio=len(registro)
 for trama in entrada.splitlines(keepends=True):
  tipo,campos=parsear(trama.decode("ascii"))
  ser.write(trama)
  if tipo=="K":
   _,p=recibir(lambda t,c:t=="P")
   valores=[p[k] for k in ("vt_ml","fr_x10","ie_x10","peep_x10","plim_x10","fio2_pct")]
   if valores!=[400,200,20,150,350,100]:raise RuntimeError("Parametros incorrectos: "+str(p))
  elif tipo=="S":
   _,a=recibir(lambda t,c:t in ("A","H"))
   if a.get("tick")!=campos["tick"]:raise RuntimeError("A ausente, desordenada o reinicio: "+str(a))
  elif tipo=="X":
   # Recoger L/R posteriores a la ultima A antes de aceptar la nueva presentacion.
   recibir(lambda t,c:t=="H")
 return bytes(registro[inicio:])

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--repo",type=Path,default=Path("."))
 p.add_argument("--puerto",default="rfc2217://localhost:4000")
 p.add_argument("--salida",type=Path,default=Path("resultados/wokwi094_peep_baja"))
 a=p.parse_args();repo=a.repo.resolve();fw=Path(__file__).resolve().parents[1]
 if not a.puerto.startswith("rfc2217://"):p.error("Usar el puerto RFC2217 de Wokwi")
 sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"))
 sys.path.insert(0,str(fw/"tests"))
 from banco_lib.protocolo import parsear
 from protocolo_peep_baja import probar
 import serial
 registro=bytearray();a.salida.mkdir(parents=True,exist_ok=True)
 with serial.serial_for_url(a.puerto,baudrate=250000,timeout=.1) as ser:
  try:probar(repo,None,a.salida,lambda entrada:ejecutar_serie(ser,entrada,parsear,registro))
  finally:(a.salida/"transporte_recibido.txt").write_bytes(registro)
 print("OK: Wokwi PEEP_BAJA activacion, recuperacion e inhibicion")
if __name__=="__main__":main()
