"""Comprueba que Arduino vaya a leer los cinco archivos del parche compacto2."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));a=p.parse_args()
    repo=a.repo.resolve();m=json.loads((repo/'calibracion/parche_gases0123.json').read_text())
    errores=[]
    for nombre,h in m['fuentes_normalizadas'].items():
        f=repo/nombre
        if not f.is_file():errores.append('Falta '+nombre);continue
        contenido=f.read_text(encoding='utf-8-sig').replace('\r\n','\n').rstrip()+'\n'
        if hashlib.sha256(contenido.encode()).hexdigest()!=h:errores.append('Difiere '+nombre)
    if errores:raise SystemExit('PARCHE INCOMPLETO:\n'+'\n'.join(errores)+'\nCerrar Arduino IDE y volver a extraer en la raiz correcta.')
    print('OK: 5/5 archivos del compacto2; sin ultimoGas, con marca GAS reutilizada y temporizador reducido.')
    print('Abrir en Arduino IDE:',repo/'firmware/firmware_base/firmware_base.ino')

if __name__=='__main__':main()
