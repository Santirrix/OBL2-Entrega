"""Selecciona backend clinico/ingenieria; conserva constantes y ruta HEX de Wokwi."""
import argparse,re,shutil
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--perfil',choices=('clinico','ingenieria'),required=True);p.add_argument('--wokwi',action='store_true');a=p.parse_args()
fw=a.repo.resolve()/'firmware';h=fw/'firmware_base/configuracion.h';s=h.read_text(encoding='utf-8-sig')
flags=dict(MODO_INGENIERIA=int(a.perfil=='ingenieria'),MODO_CONTROL_VENTILACION=1,ENSAYO_EQUIPO=0,ENSAYO_COM_PROCESAMIENTO=0,ENSAYO_TIEMPOS_MCU=0,ENSAYO_DIAGNOSTICO_USB=0,ENSAYO_CALIBRACION_MEZCLADOR=0,ENSAYO_O2_ADC_AIRE=0,ENSAYO_CALIBRACION_JERINGA=0,ENSAYO_FALLO_SECUENCIADOR=0,ENSAYO_UART_SOFTWARE=1)
for nombre,valor in flags.items():
 s,n=re.subn(r'(?m)^#define '+nombre+r' \d+\s*$',f'#define {nombre} {valor}',s)
 if n!=1:raise ValueError('Seleccion de perfil ambigua/ausente: '+nombre)
if re.search(r'ENSAYO_BLOQUEO_WATCHDOG\s*=\s*true',s):raise ValueError('Restaurar primero ENSAYO_BLOQUEO_WATCHDOG=false')
h.write_text(s,encoding='utf-8',newline='\n')
if a.wokwi:
 sim=fw/'simulacion';toml=sim/'wokwi.toml';diagram=sim/'diagram.json'
 if a.perfil=='clinico':
  anterior=toml.read_text(encoding='utf-8-sig');rutas=[]
  for nombre in ('firmware','elf','rfc2217ServerPort'):
   m=re.search(r'(?m)^\s*'+nombre+r'\s*=.*$',anterior)
   if m:rutas.append(m[0].strip())
  if not any(x.startswith('firmware') for x in rutas):raise ValueError('Falta ruta firmware en wokwi.toml')
  for f in (toml,diagram):
   b=f.with_name(f.stem+'_antes_clinico'+f.suffix)
   if not b.exists():shutil.copy2(f,b)
  plantilla=(sim/'clinico/wokwi-clinico.toml').read_text()
  toml.write_text('[wokwi]\nversion=1\n'+'\n'.join(rutas)+'\nvcdFile="clinico012.vcd"\n'+plantilla,encoding='utf-8',newline='\n')
  shutil.copy2(sim/'clinico/diagram-clinico.json',diagram)
 else:
  for f in (toml,diagram):
   b=f.with_name(f.stem+'_antes_clinico'+f.suffix)
   if not b.is_file():raise ValueError('No existe respaldo: '+str(b))
   shutil.copy2(b,f)
print('Perfil:',a.perfil,'MODO_INGENIERIA=',flags['MODO_INGENIERIA'])
print('Constantes y ruta firmware de Wokwi conservadas. Recompilar el sketch.')
