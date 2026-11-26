"""Comprueba las fuentes MCU y el perfil normal del congelamiento0.12.4."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));a=p.parse_args();repo=a.repo.resolve()
    manifiesto=repo/'docs/evidencias/congelamiento0124/fuentes_mcu.json'
    m=json.loads(manifiesto.read_text(encoding='utf-8'))
    errores=[]
    for nombre,h in m['fuentes_normalizadas_sha256'].items():
        f=repo/nombre
        if not f.is_file():errores.append('Falta '+nombre);continue
        texto=f.read_text(encoding='utf-8-sig').replace('\r\n','\n').rstrip()+'\n'
        if hashlib.sha256(texto.encode()).hexdigest()!=h:errores.append(nombre)
    if errores:
        raise SystemExit('CONGELAMIENTO NO VERIFICADO:\n'+'\n'.join(errores)+
            '\nRestaurar primero el perfil clinico normal con preparar_volumen.py; no sobrescribir cambios del equipo.')
    print(f"OK: {len(m['fuentes_normalizadas_sha256'])}/{len(m['fuentes_normalizadas_sha256'])} fuentes MCU de0.12.4-vol.")
    print('Perfil guardado: clinico, MODO_INGENIERIA=0; parametros400/200/20/150/350/100.')
    print('Esto verifica las fuentes; la aceptacion fisica y la integracion siguen pendientes.')


if __name__=='__main__':main()
