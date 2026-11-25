"""Selecciona perfil/juego para compilar en Arduino IDE; respalda solo los archivos activos."""
import argparse
import datetime
from pathlib import Path
import re
import shutil
from calibrar_fm_adc import constantes_header


def preparar(repo,juego,perfil,carpeta=None,o2=None):
    repo=Path(repo).resolve();fw=repo/'firmware/firmware_base';cfg=fw/'configuracion.h'
    base=Path(carpeta)/'calibracion_sensores.h' if carpeta else repo/f'calibracion/juegos/{juego}/calibracion_sensores.h'
    constantes_header(base,juego)
    ox=Path(o2) if o2 else fw/'calibracion_o2_adc.h'
    texto=ox.read_text(encoding='utf-8-sig')
    juego_ox=re.search(r'O2_ADC_JUEGO\[\]\s*=\s*"([^"]+)"',texto)
    ox_listo=juego_ox and juego_ox[1]==juego and re.search(r'O2_ADC_CALIBRADA\s*=\s*true',texto)
    if (perfil=='control' or o2) and not ox_listo:
        raise ValueError('Control requiere un header O2 ADC calibrado del mismo juego; indicar --o2-header si corresponde')
    s=cfg.read_text(encoding='utf-8-sig')
    flags={'MODO_CONTROL_VENTILACION':int(perfil=='control'),'ENSAYO_CALIBRACION_JERINGA':int(perfil=='jeringa'),
           'ENSAYO_CALIBRACION_MEZCLADOR':int(perfil=='mezclador'),'ENSAYO_O2_ADC_AIRE':int(perfil=='o2')}
    for nombre,valor in flags.items():
        s,n=re.subn(r'^#define\s+'+nombre+r'\s+.*$',f'#define {nombre} {valor}',s,flags=re.M)
        if n!=1:raise ValueError('Configuracion incompatible; instalar primero firmware0.10.2: '+nombre)
    respaldo=repo/'calibracion/respaldo_perfiles'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    respaldo.mkdir(parents=True)
    for nombre in ('configuracion.h','calibracion_sensores.h','calibracion_o2_adc.h'):
        shutil.copyfile(fw/nombre,respaldo/nombre)
    # Todo se valido antes de reemplazar los activos. No copiar builds ni evidencias.
    shutil.copyfile(base,fw/'calibracion_sensores.h')
    if o2 and ox.resolve()!=(fw/'calibracion_o2_adc.h').resolve():shutil.copyfile(ox,fw/'calibracion_o2_adc.h')
    cfg.write_text(s,encoding='utf-8',newline='\n')
    return respaldo,bool(ox_listo)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--juego',choices=('lote01','prueba02'),required=True)
    p.add_argument('--perfil',choices=('jeringa','mezclador','control','o2'),required=True)
    p.add_argument('--constantes',type=Path,help='Carpeta con calibracion_sensores.h generado; si falta usa base historica')
    p.add_argument('--o2-header',type=Path,help='Opcional: instalar O2 ADC calibrado de ese juego')
    a=p.parse_args()
    try:
        b,o=preparar(a.repo,a.juego,a.perfil,a.constantes,a.o2_header)
        print('OK:',a.juego,a.perfil,'respaldo',b)
        cab=(a.repo/'firmware/firmware_base/calibracion_sensores.h').read_text(encoding='utf-8-sig')
        m=re.search(r'#define\s+CAL_FM_ID\s+0x([0-9A-Fa-f]{8})UL',cab)
        print('ID de constantes FM:',m[1].upper() if m else '00000000 (base historica)')
        print('O2 ADC del juego activa:',o,'(jeringa usa aire conocido; mezclador mide presion ADC)')
        print('Compilar/exportar HEX nuevo y reiniciar Wokwi antes del ensayo.')
    except (ValueError,OSError) as e:p.exit(1,f'Perfil no preparado: {e}\n')


if __name__=='__main__':main()
