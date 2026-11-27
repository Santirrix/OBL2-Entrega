"""Selecciona receptor normal/ensayo externo de Wokwi; no agrega codigo al Uno."""
import argparse,json,re,shutil
from pathlib import Path

def preparar(repo,perfil):
    repo=Path(repo).resolve();sim=repo/'firmware/simulacion';f=sim/'wokwi.toml'
    name='procesamiento_ensayo.chip.wasm' if perfil=='ensayo' else 'procesamiento.chip.wasm'
    s=f.read_text(encoding='utf-8-sig') if f.exists() else '[wokwi]\nversion=1\nfirmware="build/firmware_base.ino.hex"\nrfc2217ServerPort=4000\n\n[[chip]]\nname="procesamiento"\nbinary="procesamiento_chip/procesamiento.chip.wasm"\n'
    chip=sim/'procesamiento_chip'
    wasm=chip/name;modelo=chip/'procesamiento.chip.json'
    if not wasm.is_file() or not modelo.is_file():raise ValueError('Faltan archivos del receptor procesamiento')
    sidecar=wasm.with_suffix('.json')
    if sidecar!=modelo:shutil.copy2(modelo,sidecar)
    s,n=re.subn(r'(?m)^(binary\s*=\s*")procesamiento_chip/procesamiento(?:_ensayo)?\.chip\.wasm(".*)$',r'\g<1>procesamiento_chip/'+name+r'\2',s)
    if n!=1:raise ValueError('Revisar [[chip]] procesamiento en wokwi.toml')
    f.write_text(s,encoding='utf-8')
    if perfil=='ensayo':
        d=sim/'diagram.json';j=json.loads(d.read_text(encoding='utf-8-sig'))
        if not {'uno','procesamiento'}<={p['id'] for p in j['parts']}:raise ValueError('El diagrama necesita IDs uno y procesamiento')
        par={'uno:1','procesamiento:USB'}
        if not any(set(c[:2])==par for c in j['connections']):j['connections'].append(['uno:1','procesamiento:USB','blue',[]])
        d.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
    print('Receptor',perfil,'; firmware del Uno y constantes conservados.')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--perfil',choices=['normal','ensayo'],required=True);a=p.parse_args();preparar(a.repo,a.perfil)
if __name__=='__main__':main()
