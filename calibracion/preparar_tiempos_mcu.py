"""Selecciona normal o medicion conservando constantes. Respaldo en el preparador base."""
import argparse,re,subprocess,sys
from pathlib import Path
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--perfil',choices=('medir','normal'),required=True)
    a=p.parse_args();repo=a.repo.resolve();h=repo/'firmware/firmware_base/configuracion.h'
    if '0.10.5-time' not in h.read_text(encoding='utf-8-sig'):p.error('Instalar primero ZIP de tiempos')
    subprocess.run([sys.executable,Path(__file__).with_name('preparar_protecciones.py'),'--repo',repo,'--perfil','normal'],check=True)
    s=h.read_text(encoding='utf-8-sig');s,n=re.subn(r'^#define ENSAYO_TIEMPOS_MCU \d+$','#define ENSAYO_TIEMPOS_MCU '+str(int(a.perfil=='medir')),s,flags=re.M)
    if n!=1:raise ValueError('Flag de tiempos incompatible')
    h.write_text(s,encoding='utf-8',newline='\n');print('OK perfil',a.perfil,'; compilar/exportar/cargar HEX nuevo. No recalibrar.')
if __name__=='__main__':main()
