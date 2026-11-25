"""Prueba el sketch real con entradas sinteticas y expectativas temporales."""
import argparse,re,subprocess,sys
from pathlib import Path

def probar(repo,exe):
 sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"))
 from banco_lib.protocolo import armar,parsear
 h=(Path(__file__).resolve().parents[1]/"firmware_base/calibracion_sensores.h").read_text()
 def c(n):return float(re.search(r"\b"+n+r"\s*=\s*([-+\d.eE]+)f",h).group(1))
 def s(k,p,res=.81,dp=0):return armar("S",k,dp,round(c("PAW_CERO_MV")+44.129925*p),round(c("PRES_CERO_MV")+4500*res),10000,1)
 def run(frames):
  out=subprocess.run([str(exe.resolve())],input=armar("K",1,10,60)+b"".join(frames)+armar("X",9999,"FIN"),capture_output=True,check=True).stdout.splitlines(keepends=True)
  assert all(len(l)<=64 for l in out)
  parsed=[parsear(l.decode()) for l in out]
  ultimo=None
  for t,campo in parsed:
   if t=="A":ultimo=campo["tick"]
   if t=="L":assert campo["tick"]==ultimo,"A debe preceder a L"
  return [c for t,c in parsed if t=="L" and c["codigo"]=="PAW_BAJA"]
 def firma(a):return [(x["tick"],x["estado"]) for x in a]
 assert run([s(k,0,res=0) for k in range(400)])==[],"Llenado no es ventilacion"
 assert firma(run([s(k,0) for k in range(30)]))==[(29,1)],"Desconexion desde arranque"
 assert run([s(k,0 if k<29 else 15) for k in range(250)])==[],"Transitorio de 290 ms"
 assert firma(run([s(k,0 if k<30 else 15) for k in range(130)]))==[(29,1),(129,0)]
 # Gap reinicia persistencia; duplicado no cuenta como tiempo adicional.
 assert firma(run([s(k,0) for k in list(range(20))+list(range(40,70))]))==[(69,1)]
 assert run([s(0,0)]*40)==[],"Duplicados no acumulan tiempo"
 assert firma(run([s(k,0,dp=30000) for k in range(30)]))==[(29,1)],"Flujo saturado no inhibe presion"
 # Umbral de regimen se aplica desde primer R, sin nueva gracia.
 assert firma(run([s(k,15 if k<300 else 10) for k in range(330)]))==[(329,1)]
 # Banda de histeresis no resuelve, y la recuperacion requiere 100 muestras seguidas.
 assert firma(run([s(k,0 if k<30 else 13) for k in range(200)]))==[(29,1)]
 data=armar("K",1,10,60)+b"".join(s(k,0) for k in range(30))+armar("X",29,"FIN")
 data+=armar("K",1,10,60)+b"".join(s(k,0) for k in range(29))+armar("X",28,"FIN")
 out=subprocess.run([str(exe.resolve())],input=data,capture_output=True,check=True).stdout.splitlines()
 bajas=[c for t,c in (parsear(l.decode()) for l in out) if t=="L" and c["codigo"]=="PAW_BAJA"]
 assert len(bajas)==1 and bajas[0]["estado"]==1,"Nueva sesion limpia persistencia sin resolucion ficticia"
 print("OK: PAW_BAJA arranque, llenado, transitorio, 300 ms/1 s, huecos, duplicados, saturacion, regimen, histeresis, XOR y A primero")
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--firmware",type=Path,required=True);a=p.parse_args();probar(a.repo.resolve(),a.firmware)
