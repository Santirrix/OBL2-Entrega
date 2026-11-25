"""Compara el sketch 0.10 de referencia y la optimizacion, con identicas entradas."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import re
import sys
from collections import Counter
from probar_sensores_adc import trama


def paquetes(datos):
    lista=[]
    for l in datos.splitlines():
        cuerpo=l[1:].rsplit('*',1)[0]
        if not l.startswith('$') or trama(cuerpo).strip()!=l:
            raise AssertionError('Trama/XOR invalido: '+l[:100])
        c=cuerpo.split(',')
        if c[0]=='H':c[3]='VERSION' # Unica diferencia de contenido permitida.
        lista.append(','.join(c))
    return lista


def parser():
    validos=['0','-0','00001','2147483647','-2147483648','0000000000000000000000000']
    invalidos=['2147483648','-2147483649','4294967295','99999999999999999999',
               '+1','-','1e2','0x10',' 1','1 ','1.0','--1','- 1','']
    entrada=trama('K,1,10,60');k=0;esperadas=0
    for numero in validos+invalidos:
        # Presiones invalidas mantienen cerrada la calibracion: aislar lexer.
        entrada+=trama(f'S,{k},{numero},-1,-1,10000,1')
        esperadas+=numero in validos;k+=1
        entrada+=trama(f'S,{k},0,-1,-1,10000,1');esperadas+=1;k+=1
    entrada+='$S,1,0,200,200,10000,1*GG\n'+'A'*100+'\n'
    entrada+=trama(f'S,{k},0,-1,-1,10000,1');esperadas+=1;k+=1
    # Trama valida recibida en dos fragmentos, sin agregar LF entre ellos.
    s=trama(f'S,{k},0,-1,-1,10000,1').encode('ascii')
    entrada+='@B,'+s[:9].hex()+'\n@B,'+s[9:].hex()+'\n';esperadas+=1;k+=1
    entrada+=trama(f'X,{k},FIN')+trama('K,1,10,60')+trama('S,0,0,-1,-1,10000,1')
    return entrada,esperadas+1


def perturbadas(entrada):
    lineas=[]
    for l in entrada.splitlines():
        if not l.startswith('$S,'):
            lineas.append(l);continue
        c=l[1:].split('*')[0].split(',');k=int(c[1])
        if 8000<=k<8050:c[3]='-1' # Invalidez de presion/ADC.
        if 10000<=k<14000:c[3]='2200' # Corte efectivo persistente.
        if 17000<=k<20000:c[3]='200' # Perdida de presion sostenida.
        if 21000<=k<21100:c[2]='30000' # Saturacion de flujo.
        if 22000<=k<22500:c[6]='0' # Falla y recuperacion de alimentacion.
        if 23000<=k<23300:c[6]='3' # Peer sin heartbeat, luego recuperacion.
        lineas.append(trama(','.join(c)).strip())
    return '\n'.join(lineas)+'\n'


def ejecutar(exe,entrada):
    r=subprocess.run([str(exe.resolve())],input=entrada,text=True,capture_output=True,check=True)
    return paquetes(r.stdout)


def comparar(a,b):
    if a!=b:
        for i,(x,y) in enumerate(zip(a,b)):
            if x!=y:raise AssertionError(f'Diferencia en trama {i}: {x!r} != {y!r}')
        raise AssertionError(f'Cantidad diferente de tramas: {len(a)} != {len(b)}')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'))
    p.add_argument('--salida',type=Path,required=True)
    a=p.parse_args();fw=a.repo.resolve()/'firmware';ref=fw/'tests/referencia010'
    if a.salida.exists() and any(a.salida.iterdir()):p.error('Elegir una carpeta de salida nueva')
    a.salida.mkdir(parents=True,exist_ok=True)
    cabecera=(fw/'firmware_base/calibracion_sensores.h').read_text(encoding='utf-8')
    adc=(fw/'firmware_base/calibracion_o2_adc.h').read_text(encoding='utf-8')
    if not re.search(r'JUEGO_SENSORES\[\]\s*=\s*"prueba02"',cabecera) or not re.search(r'O2_ADC_JUEGO\[\]\s*=\s*"prueba02"',adc) or not re.search(r'O2_ADC_CALIBRADA\s*=\s*true',adc):
        raise ValueError('Esta referencia usa prueba02 con la calibracion ADC activa; no modificar constantes para ejecutar la prueba')
    protegidos=json.loads((ref/'fuentes-protegidas.json').read_text(encoding='utf-8'))
    for nombre,h in protegidos.items():
        if hashlib.sha256((fw/'firmware_base'/nombre).read_bytes()).hexdigest()!=h:
            raise AssertionError('Cambio en fuente protegida: '+nombre)
    for f in (fw/'firmware_base').glob('*.cpp'):
        for fmt in re.findall(r'FORMATEAR_SERIE\([^,]+,[^,]+,\s*"([^"\n]*)"',f.read_text(encoding='utf-8')):
            if '%' in re.sub(r'%(?:0\d+)?l?[duX]|%[cs%]','',fmt):
                raise AssertionError('Formato no soportado por rutina compacta: '+fmt)
    def run(*cmd):subprocess.run([str(c) for c in cmd],check=True)
    flags=['-std=c++11','-Wall','-Wextra','-Werror']
    formato=a.salida/'formato.exe'
    run('g++',*flags,fw/'tests/formato_serie.cpp',fw/'firmware_base/formato_serie.cpp','-o',formato);run(formato)
    uno=a.salida/'d2.exe'
    run('g++',*flags,'-I'+str(fw/'tests/hardware'),fw/'tests/sensores_uno.cpp','-o',uno);run(uno)
    run(sys.executable,fw/'simulacion/test_comparar_control_flash.py')
    entrada=gzip.decompress((ref/'entradas_sano300.txt.gz').read_bytes()).decode('ascii')
    pm=json.loads((ref/'entradas_sano300.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(entrada.encode('ascii')).hexdigest()==pm['entradas_sha256']
    resultados=[]
    with tempfile.TemporaryDirectory(prefix='referencia010_',dir=a.salida) as temporal:
        copia=Path(temporal)/'firmware'
        (copia/'firmware_base').mkdir(parents=True);(copia/'tests').mkdir()
        # No copiar builds, capturas ni los ejecutables anteriores del repo.
        for f in (fw/'firmware_base').iterdir():
            if f.is_file() and f.suffix in ('.cpp','.h','.ino'):
                shutil.copyfile(f,copia/'firmware_base'/f.name)
        for nombre in ('Arduino.h','SoftwareSerial.h','firmware_host.cpp'):
            shutil.copyfile(fw/'tests'/nombre,copia/'tests'/nombre)
        for nombre in ('configuracion.h','protocolo_sesion.cpp','formato_serie.h'):
            shutil.copyfile(ref/nombre,copia/'firmware_base'/nombre)
        perfiles=[('control',['-DMODO_CONTROL_VENTILACION=1','-DENSAYO_O2_ADC_AIRE=0','-DENSAYO_COM_PROCESAMIENTO=1']),
                  ('parser',['-DMODO_CONTROL_VENTILACION=0','-DENSAYO_O2_ADC_AIRE=1','-DENSAYO_DIAGNOSTICO_USB=1']),
                  ('watchdog',['-DMODO_CONTROL_VENTILACION=1','-DENSAYO_O2_ADC_AIRE=0','-DPRUEBA_HOST=1','-DPRUEBA_WATCHDOG_PERSISTENTE=1'])]
        for perfil,opciones in perfiles:
            exes=[]
            for etiqueta,base in (('antes',copia),('despues',fw)):
                exe=a.salida/f'{perfil}_{etiqueta}.exe';fuentes=sorted((base/'firmware_base').glob('*.cpp'))
                if etiqueta=='antes':fuentes=[f for f in fuentes if f.name!='formato_serie.cpp']
                run('g++',*flags,*opciones,'-I'+str(base/'tests'),base/'tests/firmware_host.cpp',*fuentes,'-o',exe)
                exes.append(exe)
            casos=[('sano300',entrada),('fallas_y_recuperaciones',perturbadas(entrada))] if perfil=='control' else []
            if perfil=='parser':
                inp,esperadas=parser();casos=[('parser_limites_fragmentos_y_sesion',inp)]
            if perfil=='watchdog':casos=[('buzzer_watchdog', '\n'.join(entrada.splitlines()[:3001])+'\n')]
            for nombre,inp in casos:
                x=ejecutar(exes[0],inp);y=ejecutar(exes[1],inp);comparar(x,y)
                cuenta=Counter(t[0] for t in y)
                if perfil=='parser':assert cuenta['A']==esperadas
                if perfil=='watchdog':
                    assert all(t.split(',')[-1]=='1' for t in y if t.startswith('A,'))
                    assert any(',WATCHDOG,' in t for t in y)
                codigos=Counter(t.split(',')[2] for t in y if t.startswith(('L,','E,')))
                resultados.append(dict(caso=nombre,tramas=dict(cuenta),codigos=dict(codigos),iguales=True,
                                       sha256=hashlib.sha256('\n'.join(y).encode('ascii')).hexdigest()))
                print('OK:',nombre,'tramas identicas',dict(cuenta),flush=True)
    r=dict(ok=True,version='0.10.1-flash',fuentes_control_sin_cambios=len(protegidos),casos=resultados,
           alcance='Equivalencia en escritorio; unica diferencia H.version. D2 verificado aparte.',
           memoria_avr='Esta prueba no mide flash: conservar el informe de Arduino IDE por separado.',
           pendientes=['Wokwi','Medicion temporal en placa fisica'])
    (a.salida/'verificacion_optimizacion.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print('OK: equivalencia, parser, formato, watchdog y polaridad D2')


if __name__=='__main__':main()
