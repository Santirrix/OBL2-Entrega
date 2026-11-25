"""X/K limpia ALIM, sin inventar una resolucion entre sesiones."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--firmware",type=Path,required=True);p.add_argument("--salida",type=Path,required=True);a=p.parse_args()
sys.path.insert(0,str(a.repo.resolve()/"banco_pruebas_estudiantes/banco_pruebas"))
from banco_lib.protocolo import armar,parsear
entrada=bytearray()
for n,din in ((50,0),(250,1)):
    entrada.extend(armar("K",1,10,60))
    for k in range(n):entrada.extend(armar("S",k,0,865,3840,50000,din))
    entrada.extend(armar("X",n-1,"FIN"))
out=subprocess.run([str(a.firmware.resolve())],input=entrada,capture_output=True,check=True).stdout
frames=[parsear(l.decode("ascii")) for l in out.splitlines()]
alarmas=[c for t,c in frames if t=="L" and c["codigo"]=="ALIM_FALLA"]
assert [(c["tick"],c["estado"]) for c in alarmas]==[(10,1)],alarmas
sesion=0
for t,c in frames:
    if t=="P":sesion+=1
    if t=="A":assert c["buzzer"]==int(sesion==1 and c["tick"]>=10),c
a.salida.mkdir(parents=True,exist_ok=True)
(a.salida/"transporte_recibido.txt").write_bytes(out)
(a.salida/"verificacion_sesion_alimentacion.json").write_text(json.dumps({"ok":True,"sesiones":sesion,"alarmas":alarmas},indent=2)+"\n",encoding="utf-8")
print("OK: ALIM nueva sesion; buzzer limpio, sin resolucion ficticia por X/K")
