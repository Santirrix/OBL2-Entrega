"""Perfil normal o ensayo R6; conserva O2 ADC y respalda los cuatro archivos editados."""
import argparse
from pathlib import Path
import re
import shutil
from preparar_fm_adc import preparar


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--perfil',choices=('normal','aspiracion'),required=True)
    a=p.parse_args();fw=a.repo/'firmware/firmware_base';cpp=fw/'configuracion.cpp'
    valores=[400,200,20,150,350,100] if a.perfil=='normal' else [100,60,10,100,350,21]
    texto=cpp.read_text(encoding='utf-8-sig')
    for nombre,v in zip(('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct'),valores):
        texto,n=re.subn(r'(\bint\s+'+nombre+r'\s*=\s*)\d+(\s*;)',lambda m:m[1]+str(v)+m[2],texto)
        if n!=1:raise ValueError('Configuracion incompatible: '+nombre)
    respaldo,_=preparar(a.repo,'prueba02','control',a.repo/'calibracion/juegos/prueba02/adc_fm0102_escritorio')
    shutil.copyfile(cpp,respaldo/cpp.name);cpp.write_text(texto,encoding='utf-8',newline='\n')
    print('OK:',a.perfil,'parametros',valores,'respaldo',respaldo)
    print('Compilar para Uno, exportar HEX sin bootloader, actualizar y reiniciar Wokwi.')


if __name__=='__main__':main()
