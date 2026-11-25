"""GAS_FALLA en Wokwi, deposito sintetico adaptado a los actuadores reales."""
import argparse,json,sys
from pathlib import Path
from ensayo_gases import CASOS,Enlace,probar
p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,default=Path("."));p.add_argument("--puerto",default="rfc2217://localhost:4000");p.add_argument("--caso",choices=[*CASOS,"todas"],default="todas");p.add_argument("--salida",type=Path,default=Path("resultados/wokwi098_gases"));a=p.parse_args()
if not a.puerto.startswith("rfc2217://"):p.error("Usar RFC2217 de Wokwi")
fw=Path(__file__).resolve().parents[1];sys.path.insert(0,str(a.repo.resolve()/"banco_pruebas_estudiantes/banco_pruebas"))
from banco_lib.protocolo import armar,parsear
import serial
resultados=[];a.salida.mkdir(parents=True,exist_ok=True)
resumen=a.salida/"verificacion_gases_wokwi.json";resumen.write_text(json.dumps({"ok":False,"estado":"Ensayo iniciado, no finalizado"})+"\n")
with serial.serial_for_url(a.puerto,baudrate=250000,timeout=.1) as ser:
 for caso in CASOS if a.caso=="todas" else [a.caso]:
  raw=bytearray();rows=[];e=Enlace(ser.readline,ser.write,parsear,raw,rows);dest=a.salida/caso
  try:resultados.append(probar(e,armar,fw,dest,caso,lambda e:e.hasta(lambda t,c:t=="H")))
  finally:
   dest.mkdir(parents=True,exist_ok=True);(dest/"transporte_recibido.txt").write_bytes(raw)
resumen.write_text(json.dumps({"ok":True,"firmware":"0.9.11-com","modo":"deposito_sintetico","casos":resultados},indent=2)+"\n",encoding="utf-8")
print("OK: Wokwi GAS_FALLA",a.caso)
