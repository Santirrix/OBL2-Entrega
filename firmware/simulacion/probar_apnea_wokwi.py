"""APNEA en Uno simulado: verifica el perfil de fallo antes de aceptar las A."""
import argparse,json,re,sys
from pathlib import Path
from probar_peep_wokwi import ejecutar_serie
PERFILES={"en_marcha":(1,1000,1800),"primer_inicio":(1,0,800),"presion":(1,0,800),
          "persistente":(1,0,6000),"inhibiciones":(1,2000,3000),"llenado":(0,None,None)}
class ValidarPerfil:
 def __init__(self,caso):self.esperado=PERFILES[caso];self.visto=False
 def __call__(self,t,c):
  if t=="D" and c["texto"].startswith("seq_fault="):
   m=re.fullmatch(r"seq_fault=([01])(?: from=(\d+) to=(\d+))?",c["texto"])
   perfil=tuple(int(x) if x is not None else None for x in m.groups()) if m else None
   if perfil!=self.esperado:raise RuntimeError("HEX de ensayo incorrecto: "+c["texto"]+"; esperado "+str(self.esperado))
   self.visto=True
  if t=="A" and not self.visto:raise RuntimeError("Falta D de identificacion del ensayo")

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--repo",type=Path,default=Path("."));p.add_argument("--puerto",default="rfc2217://localhost:4000")
 p.add_argument("--caso",choices=PERFILES,default="en_marcha")
 p.add_argument("--salida",type=Path,default=Path("resultados/wokwi097_apnea_marcha"))
 a=p.parse_args();repo=a.repo.resolve();fw=Path(__file__).resolve().parents[1]
 if not a.puerto.startswith("rfc2217://"):p.error("Usar RFC2217 de Wokwi")
 sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"));sys.path.insert(0,str(fw/"tests"))
 from banco_lib.protocolo import parsear
 from protocolo_apnea import probar
 import serial
 registro=bytearray();a.salida.mkdir(parents=True,exist_ok=True)
 destino=a.salida/"verificacion_apnea_wokwi.json"
 destino.write_text(json.dumps({"ok":False,"estado":"Ensayo iniciado, no finalizado","caso":a.caso},indent=2)+"\n")
 validar=ValidarPerfil(a.caso)
 with serial.serial_for_url(a.puerto,baudrate=250000,timeout=.1) as ser:
  def transporte(entrada):
   inicio=len(registro)
   ejecutar_serie(ser,entrada,parsear,registro,validar)
   # Incluir la presentacion H real, requerida por el verificador del sketch.
   return bytes(registro[inicio:])
  try:r=probar(repo,None,a.salida,a.caso,transporte)
  finally:(a.salida/"transporte_recibido.txt").write_bytes(registro)
 destino.write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
 print("OK: Wokwi APNEA",a.caso)
if __name__=="__main__":main()
