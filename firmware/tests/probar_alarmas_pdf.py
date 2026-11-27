"""0.10.4: alarmas del PDF, inhibiciones, conservacion de activas y regresion enfocada."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys

VERSION='0.10.4-alm'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--puerto');p.add_argument('--caso',choices=('todas','normal','fio2','regresion'),default='todas')
    p.add_argument('--continuar',action='store_true');a=p.parse_args()
    if a.puerto and (not a.puerto.startswith('rfc2217://') or a.caso not in ('normal','fio2')):
        p.error('Para Wokwi indicar puerto RFC2217 y --caso normal o fio2')
    repo=a.repo.resolve();fw=Path(__file__).resolve().parents[1];out=a.salida.resolve()
    out.mkdir(parents=True,exist_ok=True);diario=out/'continuacion_alarmas_pdf.json';resumen=out/'verificacion_alarmas_pdf.json'
    def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
    fuentes={str(f.relative_to(fw)):sha(f) for f in (fw/'firmware_base').iterdir() if f.suffix in ('.cpp','.h','.ino')}
    nombres=('probar_alarmas_pdf.py','protocolo_alarmas_pdf.py','alarmas_pdf.cpp','secuenciador_pdf.cpp',
             'r2_r6_unitario.cpp','compilar_adc_host.py','ensayar_adc_host.py','protocolo_r26.py',
             'ensayo_r26_banco.py','verificar_r26.py','transporte_r26_wokwi.py')
    fuentes.update({'tests/'+n:sha(fw/'tests'/n) for n in nombres})
    fuentes['equipo.json']=sha(repo/'equipo.json')
    for f in (repo/'banco_pruebas_estudiantes/banco_pruebas/banco_lib').glob('*.py'):fuentes['banco/'+f.name]=sha(f)
    identidad=dict(fuentes=fuentes,repo=str(repo),caso=a.caso,puerto=a.puerto)
    if a.continuar:
        estado=json.loads(diario.read_text(encoding='utf-8'))
        if estado['identidad']!=identidad:raise ValueError('Fuentes/perfil distintos: elegir salida nueva')
        for s in estado['pasos'].values():
            if any(not Path(n).is_file() or sha(Path(n))!=h for n,h in s['archivos'].items()):
                raise ValueError('Binario o evidencia modificada; no se reutiliza')
    else:
        if any(out.iterdir()):p.error('Elegir salida nueva o --continuar')
        estado=dict(identidad=identidad,pasos={});diario.write_text(json.dumps(estado,indent=2)+'\n',encoding='utf-8')
    def paso(nombre,accion):
        if nombre in estado['pasos']:
            print('REUTILIZADO',nombre,flush=True);return estado['pasos'][nombre]['resultado']
        resumen.write_text(json.dumps(dict(ok=False,firmware=VERSION,pendiente=nombre))+'\n',encoding='utf-8')
        d=out/(nombre+'_'+datetime.datetime.now().strftime('%H%M%S_%f'));d.mkdir();print('PASO',nombre,flush=True)
        r=accion(d)
        estado['pasos'][nombre]=dict(resultado=r,archivos={str(f):sha(f) for f in d.rglob('*') if f.is_file()})
        diario.write_text(json.dumps(estado,indent=2)+'\n',encoding='utf-8');return r
    def run(cmd,log):
        with log.open('w',encoding='utf-8') as f:
            try:subprocess.run([str(v) for v in cmd],check=True,stdout=f,stderr=subprocess.STDOUT)
            finally:f.flush();print(log.read_text(encoding='utf-8',errors='replace'),end='',flush=True)
    flags=['-std=c++11','-Wall','-Wextra','-Werror','-I'+str(fw/'tests')]
    def compilar_unidad(d,nombre):
        cpp=['alarma_peep_baja.cpp','alarma_apnea.cpp','alarma_vt_alto.cpp','alarmas_fio2.cpp'] if nombre=='alarmas_pdf' else [
            'gestion_gases.cpp','alarma_apnea.cpp','alarma_paw_baja.cpp','compensacion_peep.cpp','configuracion.cpp',
            'calibracion_mezclador.cpp','medicion_flujo.cpp','capa_sensores.cpp']
        exe=d/'unidad.exe';run(['g++',*flags,fw/'tests'/(nombre+'.cpp'),*[fw/'firmware_base'/n for n in cpp],'-o',exe],d/'compilacion.txt')
        return str(exe)
    def compilar_host(d):
        exe=d/'control.exe';run([sys.executable,fw/'tests/compilar_adc_host.py','--modo','Control','--destino',exe],d/'compilacion.txt');return str(exe)
    try:
        if not a.puerto:
            for nombre in ('alarmas_pdf','r2_r6_unitario','secuenciador_pdf'):
                exe_unit=paso('compilar_'+nombre,lambda d,n=nombre:compilar_unidad(d,n))
                paso(nombre,lambda d,e=exe_unit:run([e],d/'resultado.txt'))
            exe=Path(paso('compilar_host',compilar_host))
        from protocolo_alarmas_pdf import probar
        for grupo in ('normal','fio2'):
            if a.caso not in ('todas',grupo):continue
            def protocolo(d,g=grupo):
                if not a.puerto:
                    return probar(repo,fw,d,lambda data:subprocess.run([str(exe),'400','200','20','150','350','50' if g=='fio2' else '100'],input=data,capture_output=True,check=True).stdout,g)
                import serial
                sys.path.insert(0,str(repo/'banco_pruebas_estudiantes/banco_pruebas'))
                from banco_lib.protocolo import parsear
                from transporte_r26_wokwi import SerieR26
                with serial.serial_for_url(a.puerto,baudrate=250000,timeout=.02) as ser:
                    tr=SerieR26(ser,parsear,VERSION)
                    try:return probar(repo,fw,d,lambda data:tr.ejecutar(data,[400,200,20,150,350,50 if g=='fio2' else 100]),g)
                    finally:(d/'transporte_recibido.txt').write_bytes(tr.raw+tr.buffer)
            paso(grupo,protocolo)
        if a.caso in ('todas','regresion'):
            from protocolo_r26 import probar as probar_r26
            paso('r26_protocolo',lambda d:probar_r26(repo,fw,d,lambda data:subprocess.run([str(exe),'400','200','20','150','350','100'],input=data,capture_output=True,check=True).stdout,VERSION))
            from ensayo_r26_banco import ensayar
            from ensayar_adc_host import TransporteHost
            paso('aspiracion',lambda d:ensayar(repo,TransporteHost(exe,[100,60,10,100,350,21]),d,'aspiracion',90,parametros=[100,60,10,100,350,21],firmware_esperado=VERSION))
            paso('sano300',lambda d:ensayar(repo,TransporteHost(exe,[400,200,20,150,350,100]),d,'normal',300,parametros=[400,200,20,150,350,100],firmware_esperado=VERSION))
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError,AssertionError) as e:
        resumen.write_text(json.dumps(dict(ok=False,firmware=VERSION,error=str(e),reanudable=True),indent=2)+'\n',encoding='utf-8')
        print('INCOMPLETA:',e,'\nReintentar MISMO comando/salida con --continuar; no se omite ni aprueba el paso.',flush=True);return 1
    resultados={n:v['resultado'] for n,v in estado['pasos'].items()}
    aprobados=sum(len(resultados[g]['casos']) for g in ('normal','fio2') if g in resultados)
    esperado=10 if a.caso=='todas' else 7 if a.caso=='normal' else 3 if a.caso=='fio2' else 0
    r=dict(ok=aprobados==esperado,firmware=VERSION,tipo='Wokwi' if a.puerto else 'Escritorio',caso=a.caso,
           casos_aprobados=aprobados,casos_esperados=esperado,resultados=resultados,errores=[],tiempo_real_validado=False)
    resumen.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    lineas=[f"ESTADO: {'APROBADO' if r['ok'] else 'INCOMPLETO'}",'Firmware: '+VERSION,
            f'Alarmas: {aprobados}/{esperado} casos aprobados','Errores: ninguno','Tiempo real: pendiente de placa fisica']
    for g in ('normal','fio2'):
        if g in resultados:
            lineas += [f"  {c['caso']}: OK" for c in resultados[g]['casos']]
    (out/'LEER_RESULTADO.txt').write_text('\n'.join(lineas)+'\n',encoding='utf-8')
    print('\n'.join(lineas),flush=True);print('Informe:',resumen,flush=True);return 0 if r['ok'] else 1

if __name__=='__main__':raise SystemExit(main())
