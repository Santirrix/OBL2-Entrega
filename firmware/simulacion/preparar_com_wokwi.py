"""Agrega el peer de UART al diagrama existente, conservando el HEX configurado."""
import argparse,json,re,shutil,tomllib
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,default=Path("."));a=p.parse_args()
sim=a.repo.resolve()/"firmware/simulacion";diagrama=sim/"diagram.json";toml=sim/"wokwi.toml"
d=json.loads(diagrama.read_text(encoding="utf-8-sig"));t=toml.read_text(encoding="utf-8-sig")
uno=next(x["id"] for x in d["parts"] if x["type"]=="wokwi-arduino-uno")
for archivo in (diagrama,toml):
    backup=archivo.with_name(archivo.stem+".pre_com"+archivo.suffix)
    if not backup.exists():shutil.copy2(archivo,backup)
if not any(x["id"]=="procesamiento" for x in d["parts"]):d["parts"].append({"type":"chip-procesamiento","id":"procesamiento","top":160,"left":350,"attrs":{}})
for origen,destino in (("9","RX"),("8","TX"),("4","FAULT"),("5","CRC"),("6","OLD"),("7","ACK"),("GND.1","GND")):
    par=[uno+":"+origen,"procesamiento:"+destino]
    if not any(set(x[:2])==set(par) for x in d["connections"]):d["connections"].append([*par,"green",[]])
if not any(x.get("name")=="procesamiento" for x in tomllib.loads(t).get("chip",[])):
    t+='\n[[chip]]\nname = "procesamiento"\nbinary = "procesamiento_chip/procesamiento.chip.wasm"\n'
tomllib.loads(t)
diagrama.write_text(json.dumps(d,indent=2)+"\n",encoding="utf-8");toml.write_text(t,encoding="utf-8")
print("OK: peer COM conectado; HEX actual conservado. Respaldos .pre_com creados.")
