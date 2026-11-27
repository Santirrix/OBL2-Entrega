"""Verifica las dos fuentes de0.12.4; permite cambiar solamente el perfil 0/1."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def normalizar(p):
    s=p.read_text(encoding='utf-8-sig').replace('\r\n','\n').rstrip()+'\n'
    if p.name=='configuracion.h':
        s,n=re.subn(r'(?m)^#define MODO_INGENIERIA [01]$',
                    '#define MODO_INGENIERIA 0',s)
        if n!=1:raise ValueError('Perfil ausente o duplicado')
    return s


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));a=p.parse_args();repo=a.repo.resolve()
    m=json.loads((repo/'calibracion/parche_volumen0124.json').read_text(encoding='utf-8'))
    errores=[]
    for rel,h in m['fuentes_normalizadas'].items():
        f=repo/rel
        if not f.is_file() or hashlib.sha256(normalizar(f).encode()).hexdigest()!=h:
            errores.append(rel)
    if errores:raise SystemExit('PARCHE INCOMPLETO: '+', '.join(errores)+'; cerrar Arduino IDE y volver a extraer')
    print('OK: 2/2 fuentes de0.12.4-vol; cuota redondeada y extrapolacion solo en cinco ciclos iniciales.')
    print('Sketch:',repo/'firmware/firmware_base/firmware_base.ino')


if __name__=='__main__':main()
