"""Copia un HEX clinico al destino YA configurado en Wokwi, sin cambiar su ruta."""
import argparse,hashlib,re,shutil,json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--hex',type=Path,required=True);a=p.parse_args()
repo=a.repo.resolve();src=a.hex.resolve();mem={};base=0
sidecar=src.with_suffix('.json')
if sidecar.is_file():
 meta=json.loads(sidecar.read_text(encoding='utf-8-sig'))
 if meta.get('sha256_hex')!=hashlib.sha256(src.read_bytes()).hexdigest():raise ValueError('HEX distinto del registrado')
 for rel,h in meta['fuentes_normalizadas'].items():
  f=(repo/rel).resolve()
  if not f.is_relative_to(repo) or not f.is_file():raise ValueError('Fuente ausente/invalida: '+rel)
  contenido=f.read_text(encoding='utf-8-sig').replace('\r\n','\n').rstrip()+'\n'
  if hashlib.sha256(contenido.encode('utf-8')).hexdigest()!=h:raise ValueError('Fuente/constante diferente: '+rel+'; recompilar y exportar tu propio HEX')
for linea in src.read_text(encoding='ascii').splitlines():
 if not linea:continue
 if not linea.startswith(':'):raise ValueError('HEX invalido')
 b=bytes.fromhex(linea[1:])
 if len(b)!=b[0]+5 or sum(b)&255:raise ValueError('Longitud/checksum HEX invalido')
 off=int.from_bytes(b[1:3],'big');tipo=b[3];datos=b[4:-1]
 if tipo==0:
  for i,x in enumerate(datos):mem[base+off+i]=x
 elif tipo==4:base=int.from_bytes(datos,'big')<<16
 elif tipo==2:base=int.from_bytes(datos,'big')<<4
if not mem or max(mem)>=32256:raise ValueError('El HEX supera32256bytes: usar exportacion SIN bootloader')
raw=bytes(mem.get(i,255) for i in range(max(mem)+1))
if b'CLINICO_10MS' not in raw:raise ValueError('No es el perfil clinico: recompilar con MODO_INGENIERIA=0')
cfg=(repo/'firmware/firmware_base/configuracion.h').read_text(encoding='utf-8-sig')
version=re.search(r'(?m)^#define VERSION_CLINICA "([^"]+)"',cfg)
if version and version[1].encode('ascii') not in raw:raise ValueError('HEX anterior: exportar la compilacion '+version[1]+' desde Arduino IDE')
sim=repo/'firmware/simulacion';s=(sim/'wokwi.toml').read_text(encoding='utf-8-sig');m=re.search(r'(?m)^\s*firmware\s*=\s*"([^"]+)"',s)
if not m:raise ValueError('Falta firmware en wokwi.toml')
dst=(sim/m[1]).resolve()
if not dst.is_relative_to(repo):raise ValueError('El destino configurado esta fuera del repo')
dst.parent.mkdir(parents=True,exist_ok=True)
if src!=dst:shutil.copy2(src,dst)
print('HEX clinico instalado:',dst);print('SHA256:',hashlib.sha256(dst.read_bytes()).hexdigest());print('Ruta de Wokwi conservada:',m[1])
