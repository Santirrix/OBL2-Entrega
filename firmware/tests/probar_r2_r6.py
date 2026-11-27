"""R2/R6: unitarios, sketch real, aspiracion y matriz. --puerto ejecuta el caso en Wokwi."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--puerto');p.add_argument('--caso',choices=('todas','protocolo','aspiracion','normal'),default='todas')
    p.add_argument('--continuar',action='store_true');a=p.parse_args()
    if a.puerto and (not a.puerto.startswith('rfc2217://') or a.caso=='todas'):
        p.error('En Wokwi indicar --caso protocolo, aspiracion o normal y puerto RFC2217')
    repo=a.repo.resolve();fw=Path(__file__).resolve().parents[1];out=a.salida.resolve()
    out.mkdir(parents=True,exist_ok=True);diario=out/'continuacion_r26.json';resumen=out/'verificacion_r2_r6.json'
    def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
    fuentes={str(f.relative_to(fw)):sha(f) for f in (fw/'firmware_base').iterdir() if f.suffix in ('.cpp','.h','.ino')}
    for f in (Path(__file__),fw/'tests/protocolo_r26.py',fw/'tests/ensayo_r26_banco.py',fw/'tests/verificar_r26.py',fw/'tests/r2_r6_unitario.cpp',
              fw/'tests/transporte_r26_wokwi.py',fw/'tests/compilar_adc_host.py',fw/'tests/ensayar_adc_host.py',fw/'tests/test_verificar_r26.py'):
        fuentes[str(f.relative_to(fw))]=sha(f)
    fuentes['equipo.json']=sha(repo/'equipo.json')
    # Un cambio del banco tambien invalida la continuacion.
    for f in (repo/'banco_pruebas_estudiantes/banco_pruebas/banco_lib').glob('*.py'):
        fuentes['banco_lib/'+f.name]=sha(f)
    identidad=dict(fuentes=fuentes,repo=str(repo),caso=a.caso,puerto=a.puerto)
    if a.continuar:
        estado=json.loads(diario.read_text(encoding='utf-8'))
        if estado['identidad']!=identidad:raise ValueError('Fuentes/perfil/banco distintos; elegir salida nueva')
        for paso in estado['pasos'].values():
            if any(not Path(f).is_file() or sha(Path(f))!=h for f,h in paso['archivos'].items()):
                raise ValueError('Evidencia o binario modificado; no se reutiliza')
    else:
        if any(out.iterdir()):p.error('Usar salida nueva o --continuar')
        estado=dict(identidad=identidad,pasos={})
        diario.write_text(json.dumps(estado,indent=2)+'\n',encoding='utf-8')
    def paso(nombre,accion):
        if nombre in estado['pasos']:
            print('REUTILIZADO',nombre,flush=True);return estado['pasos'][nombre]['resultado']
        resumen.write_text(json.dumps(dict(ok=False,pendiente=nombre))+'\n',encoding='utf-8')
        carpeta=out/(nombre+'_'+datetime.datetime.now().strftime('%H%M%S_%f'));carpeta.mkdir()
        print('PASO',nombre,flush=True)
        r=accion(carpeta)
        archivos={str(f):sha(f) for f in carpeta.rglob('*') if f.is_file()}
        estado['pasos'][nombre]=dict(archivos=archivos,resultado=r)
        diario.write_text(json.dumps(estado,indent=2)+'\n',encoding='utf-8');return r
    def ejecutar(cmd,log):
        with log.open('w',encoding='utf-8') as f:
            try:subprocess.run([str(x) for x in cmd],check=True,stdout=f,stderr=subprocess.STDOUT)
            finally:f.flush();print(log.read_text(encoding='utf-8',errors='replace'),end='',flush=True)
    flags=['-std=c++11','-Wall','-Wextra','-Werror','-I'+str(fw/'tests')]
    def compilar_unidad(d):
        cpp=['gestion_gases.cpp','alarma_apnea.cpp','alarma_paw_baja.cpp','compensacion_peep.cpp',
             'configuracion.cpp','calibracion_mezclador.cpp','medicion_flujo.cpp','capa_sensores.cpp']
        exe=d/'unidad.exe'
        ejecutar(['g++',*flags,fw/'tests/r2_r6_unitario.cpp',*[fw/'firmware_base'/n for n in cpp],'-o',exe],d/'compilacion.txt')
        return str(exe)
    def compilar_host(d):
        exe=d/'control.exe'
        ejecutar([sys.executable,fw/'tests/compilar_adc_host.py','--modo','Control','--destino',exe],d/'compilacion.txt')
        return str(exe)
    from ensayo_r26_banco import ensayar
    from protocolo_r26 import probar
    try:
        if not a.puerto:
            unit=paso('compilar_unidad',compilar_unidad)
            paso('unidad',lambda d:ejecutar([unit],d/'unidad.txt'))
            exe=Path(paso('compilar_host',compilar_host))
        if a.caso in ('todas','protocolo'):
            def protocolo(d):
                if not a.puerto:
                    return probar(repo,fw,d,lambda data:subprocess.run([str(exe),'400','200','20','150','350','100'],input=data,capture_output=True,check=True).stdout)
                import serial
                sys.path.insert(0,str(repo/'banco_pruebas_estudiantes/banco_pruebas'))
                from banco_lib.protocolo import parsear
                from transporte_r26_wokwi import SerieR26
                with serial.serial_for_url(a.puerto,baudrate=250000,timeout=.02) as ser:
                    transporte=SerieR26(ser,parsear)
                    try:return probar(repo,fw,d,transporte.ejecutar)
                    finally:(d/'recibido_completo.txt').write_bytes(transporte.raw+transporte.buffer)
            paso('protocolo',protocolo)
        def banco(d,caso,params,escenario='sano',paciente=None,exigir=True):
            if a.puerto:
                sys.path.insert(0,str(fw/'simulacion'))
                from banco_wokwi import TransporteWokwi
                transporte=TransporteWokwi(a.puerto)
            else:
                from ensayar_adc_host import TransporteHost
                transporte=TransporteHost(exe,params)
            return ensayar(repo,transporte,d,caso,90 if caso=='aspiracion' else 300,escenario,params,paciente,exigir)
        if a.caso in ('todas','aspiracion'):
            aspiracion=paso('aspiracion',lambda d:banco(d,'aspiracion',[100,60,10,100,350,21]))
            if not a.puerto:
                paso('rechazos_verificador',lambda d:ejecutar([sys.executable,fw/'tests/test_verificar_r26.py',aspiracion['captura']],d/'tests.txt'))
        if a.caso in ('todas','normal'):
            casos=[('sano','sano',[400,200,20,150,350,100],None,True)]
            if not a.puerto:
                casos += [('sdra','sdra',[300,200,20,100,350,60],None,True),
                          ('epoc','epoc',[400,120,30,50,350,40],None,True),
                          ('adicional1','sano',[400,160,20,80,350,50],[7,35],True),
                          ('adicional2','sano',[400,120,30,50,350,80],[18,45],True),
                          ('flujo_alto','sano',[400,200,20,100,350,21],[3,80],True),
                          ('limite_presion','sdra',[400,200,20,150,350,100],None,False)]
            for nombre,esc,params,paciente,exigir in casos:
                paso('normal_'+nombre,lambda d,pa=params,e=esc,pc=paciente,ex=exigir:banco(d,'normal',pa,e,pc,ex))
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError,AssertionError) as error:
        resumen.write_text(json.dumps(dict(ok=False,error=str(error),reanudable=True),indent=2)+'\n',encoding='utf-8')
        print('INCOMPLETA:',error,'\nReintentar misma salida con --continuar; no se omite ni aprueba el paso.',flush=True)
        return 1
    r=dict(ok=True,firmware='0.10.3-r26',tipo='Wokwi' if a.puerto else 'Escritorio',
           resultados={n:v['resultado'] for n,v in estado['pasos'].items()},tiempo_real_validado=False,
           alcance='R2/R6 y regresion indicada; pendientes otras reglas de alarmas y modo clinico del PDF')
    resumen.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print('OK: R2/R6; informe',resumen,flush=True);return 0


if __name__=='__main__':raise SystemExit(main())
