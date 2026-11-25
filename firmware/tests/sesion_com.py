"""Una nueva K no oculta COM_FALLA ni reinicia su temporizador."""
import argparse,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--firmware",type=Path,required=True);p.add_argument("--salida",type=Path,required=True);a=p.parse_args()
sys.path.insert(0,str(a.repo.resolve()/"banco_pruebas_estudiantes/banco_pruebas"))
from banco_lib.protocolo import armar,parsear
entrada=armar("K",1,10,60)+armar("S",0,0,865,3840,50000,3)+b"@T,2000\n"+armar("X",0,"FIN")
entrada+=armar("K",1,10,60)+armar("S",0,0,865,3840,50000,3)+armar("X",0,"FIN")
out=subprocess.run([str(a.firmware.resolve())],input=entrada,capture_output=True,check=True).stdout
frames=[parsear(l.decode()) for l in out.splitlines()]
com=[c for t,c in frames if t=="L" and c["codigo"]=="COM_FALLA"]
assert len(com)==2 and all(c["estado"]==1 for c in com),com
act=[c for t,c in frames if t=="A"]
assert [c["buzzer"] for c in act]==[0,1],act
a.salida.mkdir(parents=True,exist_ok=True);(a.salida/"transporte_recibido.txt").write_bytes(out)
(a.salida/"verificacion_sesion_com.json").write_text(json.dumps({"ok":True,"com":com},indent=2)+"\n")
print("OK: COM independiente de X/K, conserva buzzer y publica estado vigente en nueva sesion")
