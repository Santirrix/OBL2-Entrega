"""VT_ALTO: flujo espiratorio inyectado, VTe real del sketch y saturacion."""
import argparse,json,re,subprocess,sys
from pathlib import Path

def probar(repo,exe,salida,transporte=None):
 sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"))
 from banco_lib.protocolo import armar,parsear
 h=(Path(__file__).resolve().parents[1]/"firmware_base/calibracion_sensores.h").read_text()
 def c(n):return float(re.search(r"\b"+n+r"\s*=\s*([-+\d.eE]+)f",h).group(1))
 def ejecutar(nombre,modos):
  datos=armar("K",1,10,60)
  for k in range(len(modos)*300):
   modo=modos[k//300];dp=(-2400 if modo=="alto" else (-30000 if modo=="invalido" else -900)) if k%300>=100 else 0
   datos+=armar("S",k,dp,round(c("PAW_CERO_MV")+15*44.129925),round(c("PRES_CERO_MV")+.81*4500),10000,1)
  datos+=armar("X",len(modos)*300-1,"FIN")
  out=transporte(datos) if transporte else subprocess.run([str(exe.resolve())],input=datos,capture_output=True,check=True).stdout
  salida.mkdir(parents=True,exist_ok=True);(salida/(nombre+".txt")).write_bytes(out)
  lines=out.splitlines();assert all(len(l)+1<=64 for l in lines)
  frames=[parsear(l.decode()) for l in lines];ultimo=None;total=0;maximo=0
  for t,campo in frames:
   if t=="A":ultimo=campo["tick"]
   if t=="L":assert campo["tick"]==ultimo
  # Presupuesto total de bytes entre dos A, incluyendo eventos simultaneos.
  for line,(t,campo) in zip(lines,frames):
   if t=="A":maximo=max(maximo,total);total=0
   total+=len(line)+1
  maximo=max(maximo,total);assert maximo<=250,maximo
  resumenes=[c for t,c in frames if t=="R"]
  assert len(resumenes)==len(modos)
  for modo,r in zip(modos,resumenes):
   if modo=="alto":assert r["vte_ml"]>480,r
   elif modo=="bajo":assert 0<=r["vte_ml"]<=440,r
   else:assert r["vte_ml"] is None,r
  return [c for t,c in frames if t=="L" and c["codigo"]=="VT_ALTO"],maximo
 def firma(a):return [(x["tick"],x["estado"]) for x in a]
 a,m=ejecutar("activacion_recuperacion",["alto"]*7+["bajo"]*2)
 assert firma(a)==[(2099,1),(2699,0)],a
 assert all(x["prioridad"]=="A" for x in a)
 b,n=ejecutar("invalidez",["alto"]*6+["invalido"]+["alto"]*2+["invalido"]+["bajo"]*2)
 assert firma(b)==[(2699,1),(3599,0)],b
 r={"ok":True,"firmware":"0.9.11-com","activacion_recuperacion":a,"invalidez":b,"max_bytes_tick":max(m,n)}
 (salida/"verificacion_protocolo_vt_alto.json").write_text(json.dumps(r,indent=2)+"\n")
 print("OK: sketch VT_ALTO activa/resuelta, VTe vacio, arranque, XOR, A primero y presupuesto serie")
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--firmware",type=Path,required=True);p.add_argument("--salida",type=Path,required=True);a=p.parse_args();probar(a.repo.resolve(),a.firmware,a.salida)
