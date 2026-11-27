"""Perfiles de pruebas0.10.4: control normal o consigna FiO2=50. Respalda antes de editar."""
import argparse
from pathlib import Path
import re
import shutil
from preparar_fm_adc import preparar

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--perfil',choices=('normal','fio2'),required=True)
    a=p.parse_args();fw=a.repo/'firmware/firmware_base';cpp=fw/'configuracion.cpp'
    if '"0.10.4-alm"' not in (fw/'configuracion.h').read_text(encoding='utf-8-sig'):
        raise ValueError('Instalar primero el ZIP0.10.4 final')
    valores=[400,200,20,150,350,50 if a.perfil=='fio2' else 100]
    s=cpp.read_text(encoding='utf-8-sig')
    for nombre,v in zip(('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct'),valores):
        s,n=re.subn(r'(\bint\s+'+nombre+r'\s*=\s*)\d+(\s*;)',lambda m:m[1]+str(v)+m[2],s)
        if n!=1:raise ValueError('Configuracion incompatible: '+nombre)
    b,_=preparar(a.repo,'prueba02','control',a.repo/'calibracion/juegos/prueba02/adc_fm0102_escritorio')
    shutil.copyfile(cpp,b/cpp.name);cpp.write_text(s,encoding='utf-8',newline='\n')
    print('OK:',a.perfil,'parametros',valores,'respaldo',b)
    print('Compilar Uno, registrar flash/SRAM, exportar HEX sin bootloader y reiniciar Wokwi.')

if __name__=='__main__':main()
