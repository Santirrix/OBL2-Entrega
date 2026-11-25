"""Sketch real: omitir inicios, mantener S/A y observar APNEA y cierre seguro."""
import argparse,json,re,subprocess,sys
from pathlib import Path

def probar(repo,exe,salida,caso,transporte=None):
 sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"))
 from banco_lib.protocolo import armar,parsear
 fw=Path(__file__).resolve().parents[1]
 h=(fw/"firmware_base/calibracion_sensores.h").read_text()
 def c(n):return float(re.search(r"\b"+n+r"\s*=\s*([-+\d.eE]+)f",h).group(1))
 tabla={"primer_inicio":(1800,[(450,1),(1100,0)]),"en_marcha":(2700,[(1350,1),(2100,0)]),
        "persistente":(1800,[(450,1)]),"llenado":(1800,[]),"presion":(1800,[(450,1),(1100,0)]),
        "inhibiciones":(3600,[(2250,1),(3300,0)])}
 n,esperadas=tabla[caso];entrada=armar("K",1,10,60)
 for k in range(n):
  bajo=caso=="inhibiciones" and (1800<=k<2100 or k>=3000)
  p=34 if caso=="presion" else (11 if bajo and k%300>=290 else 15)
  dp=(-900 if bajo else -1200) if k%300>=100 else 0
  entrada+=armar("S",k,dp,round(c("PAW_CERO_MV")+p*44.129925),round(c("PRES_CERO_MV")+(0 if caso=="llenado" else .81)*4500),10000,1)
 entrada+=armar("X",n-1,"FIN")
 out=transporte(entrada) if transporte else subprocess.run([str(exe.resolve())],input=entrada,capture_output=True,check=True).stdout
 salida.mkdir(parents=True,exist_ok=True);(salida/(caso+".txt")).write_bytes(out)
 lines=out.splitlines();assert all(len(l)+1<=64 for l in lines)
 frames=[parsear(l.decode()) for l in lines];alarmas=[c for t,c in frames if t=="L" and c["codigo"]=="APNEA"]
 assert any(t=="H" and c["fw"]=="0.9.11-com" for t,c in frames)
 assert [(c["tick"],c["estado"]) for c in alarmas]==esperadas,alarmas
 assert all(c["prioridad"]=="A" and c["limite"]==45 for c in alarmas)
 assert all(c["valor"]==45 for c in alarmas if c["estado"]==1)
 assert any(t=="D" and ("seq_fault=1" in c["texto"] or (caso=="llenado" and "seq_fault=0" in c["texto"])) for t,c in frames)
 actos={c["tick"]:c for t,c in frames if t=="A"};assert len(actos)==n
 for c in alarmas:
  if c["estado"]==1:
   assert actos[c["tick"]]["vinsp"]==0
   assert actos[c["tick"]]["piloto"]==51
   assert any(t=="E" and x["tick"]==c["tick"] and x["codigo"]=="SECUENCIADOR" for t,x in frames)
 if caso in ("presion","persistente","llenado"):assert all(c["vinsp"]==0 for c in actos.values())
 if caso=="inhibiciones":assert not any(t=="L" and c["codigo"] in ("VT_BAJO","PEEP_BAJA") for t,c in frames)
 ultimo=None;total=0;maximo=0
 for l,(t,campo) in zip(lines,frames):
  if t=="A":maximo=max(maximo,total);total=0;ultimo=campo["tick"]
  total+=len(l)+1
  if t=="L":assert campo["tick"]==ultimo
 maximo=max(maximo,total);assert maximo<=250,maximo
 assert not any(t=="E" and c["codigo"] in ("WATCHDOG","TRAMA_INVALIDA") for t,c in frames)
 r={"ok":True,"firmware":"0.9.11-com","caso":caso,"alarmas":alarmas,"max_bytes_tick":maximo}
 (salida/(caso+".json")).write_text(json.dumps(r,indent=2)+"\n")
 print("APNEA",caso,"OK",alarmas)
 return r
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--firmware",type=Path,required=True);p.add_argument("--salida",type=Path,required=True);p.add_argument("--caso",required=True);a=p.parse_args();probar(a.repo.resolve(),a.firmware,a.salida,a.caso)
