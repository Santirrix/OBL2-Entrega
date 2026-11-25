"""Perfiles0.10.5. Conserva las constantes activas; respalda la configuracion."""
import argparse
import datetime
from pathlib import Path
import re
import shutil

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'))
    p.add_argument('--perfil',choices=('normal','ensayo','watchdog'),required=True)
    a=p.parse_args();fw=a.repo/'firmware/firmware_base'
    h=(fw/'configuracion.h').read_text(encoding='utf-8-sig')
    cpp=(fw/'configuracion.cpp').read_text(encoding='utf-8-sig')
    if '"0.10.5-eq2"' not in h:raise ValueError('Instalar primero el ZIP0.10.5')
    flags=dict(ENSAYO_TIEMPOS_MCU=0,ENSAYO_EQUIPO=int(a.perfil=='ensayo'),ENSAYO_COM_PROCESAMIENTO=0,
        ENSAYO_DIAGNOSTICO_RECURSOS=0,ENSAYO_DIAGNOSTICO_CONTROL=0,
        ENSAYO_DIAGNOSTICO_USB=0,ENSAYO_WOKWI_TX_USB=1,ENSAYO_UART_SOFTWARE=1,
        MODO_CONTROL_VENTILACION=1,ENSAYO_CALIBRACION_JERINGA=0,
        ENSAYO_CALIBRACION_MEZCLADOR=0,ENSAYO_O2_ADC_AIRE=0,ENSAYO_FALLO_SECUENCIADOR=0)
    for nombre,v in flags.items():
        h,n=re.subn(r'^#define\s+'+nombre+r'\s+.*$',f'#define {nombre} {v}',h,flags=re.M)
        if n!=1:raise ValueError('Configuracion incompatible: '+nombre)
    h,n=re.subn(r'(const bool ENSAYO_BLOQUEO_WATCHDOG = )(true|false);',
        r'\g<1>'+('true' if a.perfil=='watchdog' else 'false')+';',h)
    if n!=1:raise ValueError('Flag watchdog incompatible')
    for nombre,v in zip(('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct'),(400,200,20,150,350,100)):
        cpp,n=re.subn(r'(\bint\s+'+nombre+r'\s*=\s*)\d+(\s*;)',lambda m:m[1]+str(v)+m[2],cpp)
        if n!=1:raise ValueError('Parametro incompatible: '+nombre)
    # Validar las calibraciones presentes, sin sustituirlas por las del paquete.
    ox=(fw/'calibracion_o2_adc.h').read_text(encoding='utf-8-sig')
    if not re.search(r'O2_ADC_CALIBRADA\s*=\s*true',ox):raise ValueError('Se requiere O2 ADC calibrado activo')
    fm=(fw/'calibracion_sensores.h').read_text(encoding='utf-8-sig')
    if not re.search(r'JUEGO_SENSORES\[\]\s*=\s*"prueba02"',fm) or not re.search(r'O2_ADC_JUEGO\[\]\s*=\s*"prueba02"',ox):
        raise ValueError('Estos ensayos requieren las constantes ADC validadas de prueba02 activas; no se reemplazan automaticamente')
    b=a.repo/'calibracion/respaldo_perfiles'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    b.mkdir(parents=True)
    for nombre in ('configuracion.h','configuracion.cpp'):shutil.copyfile(fw/nombre,b/nombre)
    (fw/'configuracion.h').write_text(h,encoding='utf-8',newline='\n')
    (fw/'configuracion.cpp').write_text(cpp,encoding='utf-8',newline='\n')
    print('OK:',a.perfil,'version0.10.5-eq2; constantes sin cambios; respaldo',b)
    print('Compilar Uno, exportar HEX sin bootloader y reiniciar Wokwi. Actualizar peer HB v2.')

if __name__=='__main__':main()
