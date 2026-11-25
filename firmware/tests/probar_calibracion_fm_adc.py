"""Banco docente + sketch C++ real: ajuste semilla1 y validacion semilla2 de ambos juegos."""
import argparse
from pathlib import Path
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--juegos',nargs='+',choices=('lote01','prueba02'),default=['lote01','prueba02'])
    a=p.parse_args();repo=a.repo.resolve();fw=repo/'firmware';out=a.salida.resolve()
    if out.exists() and any(out.iterdir()):p.error('Usar una carpeta nueva')
    out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(repo/'calibracion'))
    from calibrar_fm_adc import generar,validar
    def run(*cmd):subprocess.run([str(c) for c in cmd],check=True)
    flags=['-std=c++11','-Wall','-Wextra','-Werror']
    prueba=out/'mezclador_adc.exe'
    run('g++',*flags,fw/'tests/calibracion_mezclador_adc.cpp',fw/'firmware_base/calibracion_mezclador.cpp',fw/'firmware_base/capa_sensores.cpp','-o',prueba)
    run(prueba)
    run(sys.executable,repo/'calibracion/test_calibrar_fm_adc.py')
    resultados=[]
    tmp=Path(tempfile.mkdtemp(prefix='fm_adc_',dir=out))
    try:
        tmp=Path(tmp);tempfw=tmp/'firmware';src=tempfw/'firmware_base'
        src.mkdir(parents=True);(tempfw/'tests').mkdir()
        for f in (fw/'firmware_base').iterdir():
            if f.is_file() and f.suffix in ('.h','.cpp','.ino'):shutil.copyfile(f,src/f.name)
        for n in ('Arduino.h','SoftwareSerial.h','firmware_host.cpp','compilar_adc_host.py'):
            shutil.copyfile(fw/'tests'/n,tempfw/'tests'/n)
        # Antes/despues de las modificaciones de calibracion, con constantes identicas.
        ref=fw/'tests/referencia0101';old=tmp/'referencia/firmware';(old/'firmware_base').mkdir(parents=True);(old/'tests').mkdir()
        for f in src.iterdir():shutil.copyfile(f,old/'firmware_base'/f.name)
        for n in ('Arduino.h','SoftwareSerial.h','firmware_host.cpp'):shutil.copyfile(fw/'tests'/n,old/'tests'/n)
        for f in ref.glob('*'):
            if f.suffix in ('.h','.cpp'):shutil.copyfile(f,old/'firmware_base'/f.name)
        for n,h in json.loads((ref/'fuentes-protegidas.json').read_text()).items():
            if hashlib.sha256((src/n).read_bytes()).hexdigest()!=h:raise ValueError('Fuente de control modificada fuera del alcance: '+n)
        exes=[]
        for nombre,base in (('antes',old),('despues',tempfw)):
            exe=tmp/(nombre+'.exe')
            run('g++',*flags,'-DMODO_CONTROL_VENTILACION=1','-DENSAYO_O2_ADC_AIRE=0',
                '-DENSAYO_CALIBRACION_JERINGA=0','-DENSAYO_CALIBRACION_MEZCLADOR=0',
                '-I'+str(base/'tests'),base/'tests/firmware_host.cpp',*sorted((base/'firmware_base').glob('*.cpp')),'-o',exe)
            exes.append(exe)
        entrada=gzip.decompress((ref/'entradas_sano300.txt.gz').read_bytes())
        salidas=[]
        for exe in exes:
            s=subprocess.run([str(exe)],input=entrada,capture_output=True,check=True).stdout.decode('ascii')
            lineas=[]
            for l in s.splitlines():
                cuerpo=l[1:].rsplit('*',1)[0];crc=0
                for byte in cuerpo.encode('ascii'):crc^=byte
                if not l.startswith('$') or not l.endswith(f'*{crc:02X}'):raise ValueError('XOR incorrecto')
                c=cuerpo.split(',')
                if c[0]=='H':c[3]='VERSION'
                lineas.append(','.join(c))
            salidas.append(lineas)
        if salidas[0]!=salidas[1]:raise ValueError('El control normal cambio en la regresion de30000ticks')
        if sum(s.startswith('R,') for s in salidas[1])<5 or not any(s.startswith('A,') and s.split(',')[4]=='1' for s in salidas[1]):
            raise ValueError('La regresion requiere el juego activo con O2 ADC calibrada; no aceptar una comparacion con control inhibido')
        print('OK: control normal 30000ticks, salidas identicas salvo version',flush=True)
        for juego in a.juegos:
            destino=out/juego;destino.mkdir()
            base=repo/f'calibracion/juegos/{juego}/calibracion_sensores.h'
            shutil.copyfile(base,src/'calibracion_sensores.h')
            # Preservar O2 activa original. J/M no requieren su calibracion para otro juego.
            rutas={}
            for etapa,semilla in (('ajuste',1),('validacion',2)):
                for perfil,modo_banco,duracion in (('Jeringa','jeringa',72),('Mezclador','prueba',15)):
                    exe=tmp/f'{juego}_{etapa}_{perfil}.exe'
                    run(sys.executable,tempfw/'tests/compilar_adc_host.py','--modo',perfil,'--destino',exe)
                    carpeta=tmp/f'{juego}_{etapa}_{perfil}'
                    run(sys.executable,fw/'tests/ensayar_adc_host.py','--repo',repo,'--firmware',exe,
                        '--juego',juego,'--semilla',semilla,'--modo',modo_banco,'--duracion',duracion,'--salida',carpeta)
                    rutas[(etapa,perfil)]=next(carpeta.glob('banco*.jsonl'))
                if etapa=='ajuste':
                    generar(juego,rutas[('ajuste','Jeringa')],rutas[('ajuste','Mezclador')],base,repo/'equipo.json',destino/'constantes')
                    shutil.copyfile(destino/'constantes/calibracion_sensores.h',src/'calibracion_sensores.h')
            resultado=validar(juego,rutas[('validacion','Jeringa')],rutas[('validacion','Mezclador')],
                              destino/'constantes/coeficientes_fm_adc.json',repo/'equipo.json')
            (destino/'verificacion_fm_adc.json').write_text(json.dumps(resultado,indent=2)+'\n',encoding='utf-8')
            # Preservar todos los originales comprimidos; no borrar archivos del usuario.
            z=destino/'fuentes_escritorio.zip'
            with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as arc:
                for (etapa,perfil),log in rutas.items():
                    for f in log.parent.iterdir():
                        if f.is_file():arc.write(f,f'{etapa}/{perfil}/{f.name}')
                arc.write(base,'base_usada/calibracion_sensores.h')
            with zipfile.ZipFile(z) as arc:
                if arc.testzip() is not None:raise ValueError('ZIP de evidencias corrupto')
                for (etapa,perfil),log in rutas.items():
                    if hashlib.sha256(arc.read(f'{etapa}/{perfil}/{log.name}')).digest()!=hashlib.sha256(log.read_bytes()).digest():
                        raise ValueError('SHA de evidencia comprimida no coincide')
            resultados.append(dict(juego=juego,id_fm=resultado['id_fm'],error_volumen_max_ml=resultado['error_volumen_max_ml'],
                                   mezclador=resultado['mezclador'],evidencias_zip_sha256=hashlib.sha256(z.read_bytes()).hexdigest()))
            print('OK:',juego,'18emboladas; max',round(resultado['error_volumen_max_ml'],3),'mL; mezclador',resultado['mezclador'],flush=True)
    except BaseException:
        print('Ensayo incompleto; diagnostico conservado en',tmp,flush=True)
        raise
    else:
        if tmp.resolve().parent!=out or not tmp.name.startswith('fm_adc_'):
            raise ValueError('Ruta de trabajo inesperada; no se elimina')
        shutil.rmtree(tmp)
    resumen=dict(ok=True,modelo='adc_fm1',juegos=resultados,control_normal_sin_cambios=True,
                 semillas=dict(ajuste=1,validacion=2),fuente='Sketch C++ real y banco docente, no controlador Python de referencia',
                 pendientes=['Compilacion Uno y memoria','Validacion Wokwi de ambos juegos','O2 se conserva; fuera de esta validacion FM'])
    (out/'resumen_calibracion_fm_adc.json').write_text(json.dumps(resumen,indent=2)+'\n',encoding='utf-8')
    print('OK: ambos juegos solicitados validados; constantes activas del repo sin modificar')


if __name__=='__main__':main()
