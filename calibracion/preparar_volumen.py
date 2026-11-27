"""Selecciona el perfil de las regresiones de volumen sin cambiar rutas ni constantes."""
import argparse
from pathlib import Path
import re
import subprocess
import sys


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'))
    p.add_argument('--perfil',choices=('banco','clinico'),required=True)
    p.add_argument('--caso',choices=('adicional2','sano_encadenados'),default='adicional2')
    a=p.parse_args();repo=a.repo.resolve()
    cmd=[sys.executable,str(repo/'calibracion/preparar_desconexion.py'),'--repo',str(repo),
         '--perfil',a.perfil]
    if a.perfil=='banco':cmd+=['--escenario','epoc' if a.caso=='adicional2' else 'sano']
    subprocess.run(cmd,check=True)
    if a.perfil=='banco':
        sys.path.insert(0,str(repo/'firmware/tests'))
        from bateria_final import plan
        c=next(c for c in plan() if c['id']==a.caso)
        archivo=repo/'firmware/firmware_base/configuracion.cpp'
        texto=archivo.read_text(encoding='utf-8-sig')
        for nombre,v in zip(('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct'),c['parametros']):
            texto,n=re.subn(r'(?m)^(int '+nombre+r'\s*=\s*)\d+(\s*;)',
                            lambda m:m[1]+str(v)+m[2],texto)
            if n!=1:raise ValueError('Parametro ausente o duplicado: '+nombre)
        archivo.write_text(texto,encoding='utf-8',newline='\n')
        print('Caso',a.caso,'parametros',c['parametros'])
        print('Semilla4 y R/C los configura probar_volumen_wokwi.py en la PC.')
    print('Recompilar y exportar para Uno OBL2 compacto; las rutas de Wokwi se conservan.')


if __name__=='__main__':main()
