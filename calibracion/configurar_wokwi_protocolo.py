"""Verifica el HEX de Wokwi y conserva su ruta salvo --ruta-firmware explicita."""
import argparse,re,json,hashlib
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--perfil',choices=['normal','ensayo'],default='ensayo');p.add_argument('--ruta-firmware',help='Ruta relativa al wokwi.toml; debe existir y coincidir con el HEX elegido');g=p.add_mutually_exclusive_group(required=True);g.add_argument('--hex',type=Path);g.add_argument('--precompilado',action='store_true');a=p.parse_args()
repo=a.repo.resolve();sim=repo/'firmware/simulacion'
if a.precompilado:
    src=sim/'precompilado/firmware-011.hex';m=json.loads((src.parent/'compilacion_avr.json').read_text(encoding='utf-8'))
    if hashlib.sha256(src.read_bytes()).hexdigest()!=m['sha256_hex']:p.error('HEX precompilado modificado')
    for rel,h in m['fuentes'].items():
        f=repo/rel
        if not f.is_file() or hashlib.sha256(f.read_text(encoding='utf-8-sig').replace('\r\n','\n').encode()).hexdigest()!=h:
            p.error('El precompilado no corresponde a las fuentes/calibracion actuales: '+rel+'. Compilar y usar --hex.')
else:src=a.hex.resolve()
if src.name.endswith('with_bootloader.hex') or not src.is_file():p.error('Elegir HEX del sketch, sin bootloader')
sources=list((repo/'firmware/firmware_base').glob('*.cpp'))+list((repo/'firmware/firmware_base').glob('*.h'))+[repo/'firmware/firmware_base/firmware_base.ino']
if not a.precompilado and src.stat().st_mtime<max(f.stat().st_mtime for f in sources):p.error('HEX anterior a las fuentes/perfil: volver a compilar y exportar')
toml=sim/'wokwi.toml'
if not toml.is_file():p.error('No existe firmware/simulacion/wokwi.toml')
s=toml.read_text(encoding='utf-8-sig')
patron=r'(?m)^firmware\s*=\s*([\"\'])(.*?)\1\s*(?:#.*)?$'
linea=re.search(patron,s)
if not linea:p.error('Debe existir una unica ruta firmware en wokwi.toml')
ruta=a.ruta_firmware.replace('\\','/') if a.ruta_firmware else linea[2]
dst=(sim/ruta).resolve()
if not dst.is_file():p.error('El HEX configurado no existe: '+str(dst)+'. Elegir su ruta con --ruta-firmware; no se modifico wokwi.toml.')
if hashlib.sha256(dst.read_bytes()).digest()!=hashlib.sha256(src.read_bytes()).digest():p.error('El HEX de la ruta configurada difiere del elegido. Indicar --ruta-firmware con el archivo correcto; no se modifico wokwi.toml.')
if a.ruta_firmware:s=re.sub(patron,lambda m:'firmware = "'+ruta+'"',s)
if not re.search(r'procesamiento_chip/procesamiento(?:_ensayo)?\.chip\.wasm',s):p.error('Revisar declaracion [[chip]] del receptor procesamiento')
toml.write_text(s,encoding='utf-8');from preparar_protocolo import preparar;preparar(repo,a.perfil);print('HEX:',dst);print('Ruta de firmware conservada/verificada. Detener e iniciar la simulacion.')
