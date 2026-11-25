"""Sketch real: PEEP baja al final de ciclo y desconexion inhibida."""
import argparse,json,re,subprocess,sys
from pathlib import Path

def probar(repo,exe,salida,transporte=None):
 sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"))
 from banco_lib.protocolo import armar,parsear
 h=(Path(__file__).resolve().parents[1]/"firmware_base/calibracion_sensores.h").read_text()
 def c(n):return float(re.search(r"\b"+n+r"\s*=\s*([-+\d.eE]+)f",h).group(1))
 def s(k,p):return armar("S",k,0,round(c("PAW_CERO_MV")+44.129925*p),round(c("PRES_CERO_MV")+4500*.81),10000,1)
 def ejecutar(nombre,presiones):
  entrada=armar("K",1,10,60)+b"".join(s(k,p) for k,p in enumerate(presiones))+armar("X",len(presiones)-1,"FIN")
  datos=transporte(entrada) if transporte else subprocess.run([str(exe.resolve())],input=entrada,capture_output=True,check=True).stdout
  salida.mkdir(parents=True,exist_ok=True);(salida/(nombre+".txt")).write_bytes(datos)
  lineas=datos.splitlines();assert all(len(l)+1<=64 for l in lineas)
  frames=[parsear(l.decode()) for l in lineas];ultimo=None
  for t,campo in frames:
   if t=="A":ultimo=campo["tick"]
   if t=="L":assert campo["tick"]==ultimo
  return [c for t,c in frames if t=="L"]
 def peep(a):return [(x["tick"],x["estado"]) for x in a if x["codigo"]=="PEEP_BAJA"]
 # PEEP baja solo al final espiratorio: no llega a la persistencia temporal PAW_BAJA.
 a=ejecutar("activacion_recuperacion",[11 if k<600 and k%300>=290 else 15 for k in range(1200)])
 assert peep(a)==[(599,1),(1199,0)],a
 assert [(x["valor"],x["limite"]) for x in a if x["codigo"]=="PEEP_BAJA"]==[(110,120),(150,135)]
 assert all(x["prioridad"]=="M" for x in a if x["codigo"]=="PEEP_BAJA")
 assert not any(x["codigo"]=="PAW_BAJA" for x in a)
 # PAW_BAJA ya activa al cerrar R: no crear PEEP_BAJA redundante.
 b=ejecutar("desconexion_inhibida",[0 if k<900 else 15 for k in range(1500)])
 assert peep(b)==[],b
 assert [(x["tick"],x["estado"]) for x in b if x["codigo"]=="PAW_BAJA"]==[(29,1),(999,0)]
 # Si PEEP_BAJA precede a PAW_BAJA, no inventar resolucion al inhibir.
 d=ejecutar("activa_antes_de_desconexion",[11 if k<600 and k%300>=290 else (0 if 600<=k<1200 else 15) for k in range(1800)])
 assert peep(d)==[(599,1),(1799,0)],d
 r={"ok":True,"firmware":"0.9.4-peep","activacion_recuperacion":a,"desconexion_inhibida":b,"activa_antes_de_desconexion":d}
 (salida/"verificacion_protocolo_peep.json").write_text(json.dumps(r,indent=2)+"\n")
 print("OK: sketch real PEEP_BAJA activa/resuelta, prioridad M, inhibicion PAW_BAJA, conservacion de activa, XOR y A primero")
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--firmware",type=Path,required=True);p.add_argument("--salida",type=Path,required=True);a=p.parse_args();probar(a.repo.resolve(),a.firmware,a.salida)
