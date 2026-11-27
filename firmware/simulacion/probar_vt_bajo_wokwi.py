"""VT_BAJO en Wokwi mediante flujo inyectado, sin cambiar el firmware."""
import argparse,sys
from pathlib import Path
from probar_peep_wokwi import ejecutar_serie

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--repo",type=Path,default=Path("."))
 p.add_argument("--puerto",default="rfc2217://localhost:4000")
 p.add_argument("--salida",type=Path,default=Path("resultados/wokwi096_vt_bajo"))
 a=p.parse_args();repo=a.repo.resolve();fw=Path(__file__).resolve().parents[1]
 if not a.puerto.startswith("rfc2217://"):p.error("Usar RFC2217 de Wokwi")
 sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"));sys.path.insert(0,str(fw/"tests"))
 from banco_lib.protocolo import parsear
 from protocolo_vt_bajo import probar
 import serial
 registro=bytearray();a.salida.mkdir(parents=True,exist_ok=True)
 with serial.serial_for_url(a.puerto,baudrate=250000,timeout=.1) as ser:
  try:probar(repo,None,a.salida,lambda entrada:ejecutar_serie(ser,entrada,parsear,registro))
  finally:(a.salida/"transporte_recibido.txt").write_bytes(registro)
 print("OK: Wokwi VT_BAJO activacion, recuperacion e invalidez")
if __name__=="__main__":main()
