"""Verifica eventos de desconexion y latencia en capturas del banco."""
import json
from pathlib import Path

def verificar(captura,inicio):
 rows=[json.loads(l) for l in Path(captura).read_text(encoding="utf-8").splitlines() if l.strip()]
 errores=[];alarmas=[];fin=None;primer=None;version=None
 for r in rows:
  if r["tipo"]=="presentacion":version=r["fw"]
  if r["tipo"]=="fin":fin=r
  if r["tipo"]=="tick" and r["a"][2] and primer is None:primer=r["k"]
  if r["tipo"]=="rx" and r["trama"]=="L" and r["campos"]["codigo"]=="PAW_BAJA":alarmas.append(r["campos"])
 if version!="0.9.11-com":errores.append("Firmware inesperado")
 if not fin or fin.get("motivo")!="FIN":errores.append("Captura incompleta")
 if fin and any(fin.get(k,0) for k in ("tramas_invalidas","a_atrasadas","reinicios")):errores.append("Errores de comunicacion/reinicio")
 demora=None
 if inicio is None:
  if alarmas:errores.append("Falso positivo sin desconexion")
 else:
  if [x["estado"] for x in alarmas]!=[1,0]:errores.append("Se esperaba una activacion y una resolucion")
  if alarmas:
   # Se mide desde evento, incluido llenado en los casos de arranque ensayados.
   origen=round(inicio*100)
   demora=(alarmas[0]["tick"]-origen)/100
   if not 0<=demora<=3:errores.append("Activacion fuera del limite de 3 s")
   if alarmas[-1]["estado"]==0 and alarmas[-1]["tick"]<9000:errores.append("Resolucion antes de reconexion")
   if any(x["prioridad"]!="A" for x in alarmas):errores.append("Prioridad incorrecta")
 return {"ok":not errores,"captura":str(captura),"demora_s":demora,"alarmas":alarmas,"errores":errores}

if __name__=="__main__":
 import argparse
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("captura",type=Path);p.add_argument("--inicio",type=float,help="Segundo de desconexion; omitir para esperar ausencia de alarma")
 p.add_argument("--salida",type=Path);a=p.parse_args();r=verificar(a.captura,a.inicio)
 if a.salida:
  a.salida.parent.mkdir(parents=True,exist_ok=True);a.salida.write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
 print("OK" if r["ok"] else "FALLO",json.dumps(r));raise SystemExit(0 if r["ok"] else 1)
