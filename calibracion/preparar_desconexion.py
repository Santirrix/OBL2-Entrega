"""Selecciona perfil y parametros de PAW_BAJA; conserva constantes y rutas de Wokwi."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

PARAMETROS={'sano':[400,200,20,150,350,100],'sdra':[300,200,20,100,350,60],
            'epoc':[400,120,30,50,350,40]}
NOMBRES=('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'))
    p.add_argument('--perfil',choices=('banco','clinico'),required=True)
    p.add_argument('--escenario',choices=tuple(PARAMETROS),default='epoc')
    a=p.parse_args();repo=a.repo.resolve();fw=repo/'firmware'
    cpp=fw/'firmware_base/configuracion.cpp';s=cpp.read_text(encoding='utf-8-sig')
    backup=repo/'calibracion/parametros_antes_paw0122.json'
    actuales=[]
    for n in NOMBRES:
        m=re.search(r'(?m)^int '+n+r'\s*=\s*(\d+)\s*;',s)
        if not m:raise ValueError('Parametro ausente/ambiguo: '+n)
        actuales.append(int(m[1]))
    if a.perfil=='banco':
        if not backup.exists():backup.write_text(json.dumps(dict(parametros=actuales),indent=2)+'\n',encoding='utf-8')
        valores=PARAMETROS[a.escenario]
    else:
        if not backup.exists():raise ValueError('Falta respaldo de parametros del perfil normal; no adivinar valores')
        valores=json.loads(backup.read_text())['parametros']
        if len(valores)!=6 or not all(isinstance(x,int) for x in valores):raise ValueError('Respaldo invalido')
    for n,v in zip(NOMBRES,valores):
        s,c=re.subn(r'(?m)^(int '+n+r'\s*=\s*)\d+(\s*;)',lambda m:m[1]+str(v)+m[2],s)
        if c!=1:raise ValueError('Parametro duplicado: '+n)
    subprocess.run([sys.executable,repo/'calibracion/preparar_clinico.py','--repo',repo,
                    '--perfil','ingenieria' if a.perfil=='banco' else 'clinico'],check=True)
    cpp.write_text(s,encoding='utf-8',newline='\n')
    print('Perfil',a.perfil,'parametros',valores)
    print('Constantes, diagram.json y rutas HEX/ELF de Wokwi conservados. Recompilar para Uno compacto.')

if __name__=='__main__':main()
