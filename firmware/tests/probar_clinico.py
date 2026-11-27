"""Modo clinico real con HAL simulada; no sustituye el plazo oficial en Uno."""
import argparse,hashlib,json,subprocess,sys,re
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--salida',type=Path,required=True);p.add_argument('--continuar',action='store_true');a=p.parse_args()
 fw=Path(__file__).resolve().parents[1];out=a.salida.resolve();out.mkdir(parents=True,exist_ok=True)
 sys.path.insert(0,str(fw/'simulacion'));from protocolo_procesamiento import Decodificador
 def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
 fuentes=[*(fw/'firmware_base').glob('*'),fw/'tests/bus_sdp810.cpp',fw/'tests/procesamiento.cpp',fw/'tests/test_sensores_clinicos.mjs',fw/'tests/test_verificar_clinico.py',fw/'simulacion/procesamiento_chip/sensores_clinicos.chip.wasm',fw/'simulacion/verificar_clinico_vcd.py',fw/'simulacion/verificar_uart_vcd.py',fw/'simulacion/protocolo_procesamiento.py',*(fw/'tests/clinico_hal').glob('*'),Path(__file__),fw/'tests/clinico_host.cpp',fw/'tests/planificador_clinico.cpp',fw/'tests/SoftwareSerial.h']
 identidad={str(f):sha(f) for f in fuentes if f.is_file()}
 diario=out/'continuacion_clinico.json';resumen=out/'verificacion_clinico.json'
 if a.continuar:
  estado=json.loads(diario.read_text())
  if estado['fuentes']!=identidad:raise ValueError('Fuentes distintas: salida nueva')
  for paso in estado['pasos'].values():
   for f,h in paso['archivos'].items():
    if not Path(f).is_file() or sha(Path(f))!=h:raise ValueError('Evidencia modificada: '+f)
 else:
  if any(out.iterdir()):p.error('Salida nueva o --continuar')
  estado=dict(fuentes=identidad,pasos={});diario.write_text(json.dumps(estado,indent=2))
 def paso(nombre,fn):
  if nombre in estado['pasos']:print('REUTILIZADO',nombre,flush=True);return estado['pasos'][nombre]['resultado']
  print('PASO',nombre,flush=True);resumen.write_text(json.dumps(dict(ok=False,pendiente=nombre)))
  d=out/nombre;d.mkdir(exist_ok=True);r=fn(d)
  estado['pasos'][nombre]=dict(resultado=r,archivos={str(f):sha(f) for f in d.rglob('*') if f.is_file()});diario.write_text(json.dumps(estado,indent=2));return r
 def ejecutar(cmd,d,entrada=None):
  r=subprocess.run([str(x) for x in cmd],input=entrada,capture_output=True)
  (d/'stdout.txt').write_bytes(r.stdout);(d/'stderr.txt').write_bytes(r.stderr)
  if r.returncode:raise RuntimeError(r.stderr.decode(errors='replace') or r.stdout.decode(errors='replace') or str(r.returncode))
  return r.stdout
 def compilar(d,unit=False):
  exe=d/'prueba.exe';src=[fw/'tests/planificador_clinico.cpp'] if unit else [fw/'tests/clinico_host.cpp',*(fw/'firmware_base').glob('*.cpp')]
  ejecutar(['g++','-std=c++11','-Wall','-Wextra','-Werror','-DMODO_INGENIERIA=0','-I'+str(fw/'tests/clinico_hal'),'-I'+str(fw/'tests'),*src,'-o',exe],d);return str(exe)
 try:
  unit=paso('compilar_planificador',lambda d:compilar(d,True));paso('planificador',lambda d:ejecutar([unit],d).decode())
  def compilar_twi(d):
   exe=d/'prueba.exe';ejecutar(['g++','-std=c++11','-Wall','-Wextra','-Werror',fw/'tests/bus_sdp810.cpp','-o',exe],d);return str(exe)
  twi=paso('compilar_twi',compilar_twi);paso('twi',lambda d:ejecutar([twi],d).decode())
  def compilar_enlace(d):
   exe=d/'prueba.exe';ejecutar(['g++','-std=c++11','-Wall','-Wextra','-Werror','-DMODO_INGENIERIA=0',fw/'tests/procesamiento.cpp',fw/'firmware_base/enlace_procesamiento.cpp',fw/'firmware_base/configuracion.cpp','-o',exe],d);return str(exe)
  enlace=paso('compilar_enlace_clinico',compilar_enlace);paso('enlace_clinico',lambda d:ejecutar([enlace],d).decode())
  exe=paso('compilar_clinico',compilar)
  paso('fixture_wasm',lambda d:ejecutar(['node',fw/'tests/test_sensores_clinicos.mjs'],d).decode())
  paso('verificador_vcd',lambda d:ejecutar([sys.executable,fw/'tests/test_verificar_clinico.py'],d).decode())
  def ensayo(d,caso):
   filas=[];n=1200 if caso=='normal' else (1000 if caso=='com' else 250)
   for k in range(n):
    t=(k+1)*10000
    if caso=='hueco' and k>=100:t+=20000
    fase=(k-50)%300;pres=0 if k<50 else (20 if fase<100 else 15)
    paw=40+round(pres*44.129925*1023/5000);res=40 if k<50 else 800
    dp=0 if k<50 else (12000 if fase<100 else -6000)
    mains=not (caso=='normal' and 150<=k<350)
    fault=(1 if 600<=k<605 else 0) if caso=='normal' else (2 if caso=='sin_sdp' and 100<=k<110 else (3 if caso=='lento' and k==100 else 0))
    if caso=='com' and 150<=k<550:fault=4
    filas.append(f'{t} 650 {paw} {res} 600 {dp} 60 {int(mains)} 1 1 {fault}')
   entrada=('\n'.join(filas)+'\n').encode();(d/'entrada.txt').write_bytes(entrada)
   raw=ejecutar([exe],d,entrada);dec=Decodificador();tramas=[];gpio=[]
   for linea in raw.decode().splitlines():
    if linea.startswith('!'):tramas.extend(dec.recibir(bytes.fromhex(linea[1:])))
    elif linea.startswith('@'):gpio.append([int(v) for v in linea[1:].split(',')])
   assert dec.invalidas==0 and not dec.buffer,'CRC/encuadre UART'
   assert len(gpio)==n and all(g[7]<=1 for g in gpio),'Una lectura SDP por tick'
   assert all(g[9:]==[1,4,1,1] or g[9:]==[0,0,0,0] for g in gpio),'Orden/cantidad ADC'
   assert all(g[1:5]==[0,0,0,0] for g in gpio[:31]),'Salidas durante cero'
   ts=[x.campos['tick'] for x in tramas if x.tipo=='T'];assert len(ts)>10 and all(t%4==0 for t in ts) and ts==sorted(set(ts)),'T25Hz sin duplicados'
   es=[x.campos for x in tramas if x.tipo=='E'];ls=[x.campos for x in tramas if x.tipo=='L'];ss=[x.campos for x in tramas if x.tipo=='S']
   assert any('CLINICO_10MS' in e['texto'] for e in es),'Inicio autonomo'
   assert any(g[3] for g in gpio[50:100]),'Control sin K/S'
   # Ciclos completos segun la FR compilada (el perfil de configuracion.cpp cambia: sano FR20, EPOC FR12).
   fr=int(re.search(r'int fr_x10\s*=\s*(\d+)',(fw/'firmware_base/configuracion.cpp').read_text(encoding='utf-8'))[1])
   if caso in ('normal','com'):assert sum(x.tipo=='R' for x in tramas)>=max(1,(n-50)*fr//60000),'Resumenes R'
   if caso in ('hueco','lento'):
    assert all(g[1:6]==[0,0,0,0,1] for g in gpio[100:]),'Fallo enclavado: valvulas/piloto/buzzer'
    assert sum('TICK_10MS' in e['texto'] for e in es)==1,'Evento unico de tiempo'
    assert any(s['equipo']&64 for s in ss),'Snapshot con bit6'
   elif caso=='normal':
    assert all(g[1:5]==[0,0,0,0] and g[5]==1 for g in gpio[600:605]),'CRC SDP: salidas seguras'
    assert any(g[8] for g in gpio[635:]),'Recuperacion I2C'
    alim=[l for l in ls if l['codigo']=='ALIM_FALLA'];assert len(alim)==2 and [l['estado'] for l in alim]==[1,0],alim
    assert 250<=alim[0]['tick']<=251 and 450<=alim[1]['tick']<=451,alim
    assert any('VBAT_MV' in e['texto'] for e in es),'Bateria A3'
   elif caso=='com':
    com=[l for l in ls if l['codigo']=='COM_FALLA'];assert len(com)==2 and [l['estado'] for l in com]==[1,0],com
    # Durante toda la COM_FALLA (no una ventana fija: el ciclo depende del perfil compilado).
    assert any(g[3] for g in gpio[com[0]['tick']:com[1]['tick']]),'Ventilacion continua sin procesamiento'
    assert all(g[5] for g in gpio[305:500]),'Buzzer COM'
   elif caso=='sin_sdp':
    assert all(g[1:5]==[0,0,0,0] and g[5] for g in gpio[100:110]),'I2C ausente'
    assert any(g[8] for g in gpio[140:]),'Recuperacion sensor ausente'
   r=dict(ok=True,caso=caso,muestras=n,telemetria=len(ts),alarmas=ls,eventos=es)
   (d/'resultado.json').write_text(json.dumps(r,indent=2)+'\n');return r
  casos=[paso(c,lambda d,c=c:ensayo(d,c)) for c in ('normal','sin_sdp','hueco','lento','com')]
  r=dict(ok=True,firmware=re.search(r'VERSION_CLINICA \"([^\"]+)\"',(fw/'firmware_base/configuracion.h').read_text())[1],casos=casos,validacion_temporal_oficial=False)
  resumen.write_text(json.dumps(r,indent=2)+'\n');(out/'LEER_RESULTADO.txt').write_text('APROBADO: 5/5 casos; 10ms, ADC/I2C, GPIO, D2, fallos y recuperacion.\nPlazo oficial y componentes reales: pendientes en placa.\n',encoding='utf-8');print((out/'LEER_RESULTADO.txt').read_text());return 0
 except Exception as e:
  resumen.write_text(json.dumps(dict(ok=False,error=str(e)),indent=2));print('INCOMPLETA:',repr(e),'\nRepetir el mismo comando con --continuar; no se omiten pasos.');return 1
if __name__=='__main__':sys.exit(main())
