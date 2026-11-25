"""Solo cambia el circuito/captura de Wokwi. Conserva firmware y constantes."""
from pathlib import Path
import argparse,shutil,re
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--restaurar',action='store_true');a=p.parse_args()
sim=a.repo.resolve()/'firmware/simulacion';diagrama=sim/'diagram.json';toml=sim/'wokwi.toml'
if a.restaurar:
 bd=diagrama.with_name('diagram_antes_i2c.json');bt=toml.with_name('wokwi_antes_i2c.toml')
 for b in (bd,bt):
  if not b.is_file():raise ValueError('No existe respaldo: '+str(b))
 actual=toml.read_text(encoding='utf-8-sig');s=bt.read_text(encoding='utf-8-sig')
 # El build puede haber cambiado durante el diagnostico: mantener las rutas vigentes.
 for clave in ('firmware','elf','rfc2217ServerPort'):
  patron=r'(?m)^\s*'+clave+r'\s*=.*$';vigente=re.search(patron,actual)
  if clave=='firmware' and not vigente:raise ValueError('Falta la ruta firmware actual')
  if vigente:
   linea=vigente[0].strip()
   if re.search(patron,s):s=re.sub(patron,lambda _:linea,s)
   else:s=s.replace('[wokwi]','[wokwi]\n'+linea,1)
  else:s=re.sub(patron,'',s)
 toml.write_text(s,encoding='utf-8',newline='\n');shutil.copy2(bd,diagrama)
else:
 for f in (diagrama,toml):
  b=f.with_name(f.stem+'_antes_i2c'+f.suffix)
  if not b.exists():shutil.copy2(f,b)
 s=toml.read_text(encoding='utf-8-sig')
 if re.search(r'(?m)^\s*vcdFile\s*=',s):s=re.sub(r'(?m)^\s*vcdFile\s*=.*$', 'vcdFile="clinico012_i2c.vcd"',s)
 else:s=s.replace('[wokwi]','[wokwi]\nvcdFile="clinico012_i2c.vcd"',1)
 toml.write_text(s,encoding='utf-8',newline='\n')
 shutil.copy2(sim/'clinico/diagram-i2c.json',diagrama)
print('Restaurado' if a.restaurar else 'Diagnostico I2C preparado; firmware y constantes conservados')
