"""Protecciones0.10.5: kernel/GPIO/UART, sketch real y regresiones. No salta fallos."""
import argparse,datetime,hashlib,json,subprocess,sys
from pathlib import Path
from protocolo_equipo import VERSION,BASE,probar

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--puerto');p.add_argument('--caso',choices=('base','apagado'),default='base')
    p.add_argument('--continuar',action='store_true');a=p.parse_args()
    if a.puerto and not a.puerto.startswith('rfc2217://'):p.error('Para Wokwi usar RFC2217')
    if not a.puerto and a.caso!='base':p.error('Escritorio ejecuta todos los casos con --caso base')
    repo=a.repo.resolve();fw=Path(__file__).resolve().parents[1];out=a.salida.resolve()
    out.mkdir(parents=True,exist_ok=True);diario=out/'continuacion_equipo.json';resumen=out/'verificacion_equipo.json'
    def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
    archivos=list((fw/'firmware_base').glob('*'))+list((fw/'tests').glob('*.py'))+list((fw/'tests').glob('*.cpp'))
    archivos+=list((fw/'tests').glob('*.h'))+list((fw/'tests/equipo_hal').glob('*'))
    archivos+=list((fw/'tests/avr_formato').rglob('*.h'))
    archivos+=list((fw/'simulacion/procesamiento_chip').glob('*'))+[fw/'tests/test_peer_equipo.mjs',repo/'equipo.json']
    archivos+=list((repo/'banco_pruebas_estudiantes/banco_pruebas/banco_lib').glob('*.py'))
    identidad=dict(fuentes={str(f.resolve()):sha(f) for f in archivos if f.is_file()},puerto=a.puerto,caso=a.caso)
    if a.continuar:
        estado=json.loads(diario.read_text(encoding='utf-8'))
        if estado['identidad']!=identidad:raise ValueError('Fuentes/perfil distintos: usar salida nueva')
        for s in estado['pasos'].values():
            if any(not Path(f).is_file() or sha(Path(f))!=h for f,h in s['archivos'].items()):raise ValueError('Evidencia modificada; no reutilizar')
    else:
        if any(out.iterdir()):p.error('Elegir salida nueva o --continuar')
        estado=dict(identidad=identidad,pasos={});diario.write_text(json.dumps(estado,indent=2)+'\n',encoding='utf-8')
    def paso(nombre,accion):
        if nombre in estado['pasos']:
            print('REUTILIZADO',nombre,flush=True);return estado['pasos'][nombre]['resultado']
        resumen.write_text(json.dumps(dict(ok=False,firmware=VERSION,pendiente=nombre))+'\n',encoding='utf-8')
        d=out/(nombre+'_'+datetime.datetime.now().strftime('%H%M%S_%f'));d.mkdir();print('PASO',nombre,flush=True)
        r=accion(d);estado['pasos'][nombre]=dict(resultado=r,archivos={str(f):sha(f) for f in d.rglob('*') if f.is_file()})
        diario.write_text(json.dumps(estado,indent=2)+'\n',encoding='utf-8');return r
    def run(cmd,log):
        with log.open('w',encoding='utf-8') as f:
            try:subprocess.run([str(v) for v in cmd],check=True,stdout=f,stderr=subprocess.STDOUT)
            finally:f.flush();print(log.read_text(encoding='utf-8',errors='replace'),end='',flush=True)
    flags=['-std=c++11','-Wall','-Wextra','-Werror','-DENSAYO_EQUIPO=1','-I'+str(fw/'tests')]
    def compilar(d,tipo):
        exe=d/'prueba.exe'
        if tipo=='kernel':src=[fw/'tests/equipo.cpp',*[fw/'firmware_base'/n for n in ('protecciones_equipo.cpp','alarma_paw_alta.cpp','enlace_procesamiento.cpp')]];extra=[]
        elif tipo in ('gpio','normal'):src=[fw/'tests/equipo_gpio.cpp',fw/'firmware_base/equipo_hardware.cpp',fw/'firmware_base/protecciones_equipo.cpp'];extra=['-I'+str(fw/'tests/equipo_hal')]
        elif tipo=='formato':src=[fw/'tests/formato_serie.cpp',fw/'firmware_base/formato_serie.cpp'];extra=[]
        else:
            src=[fw/'tests/firmware_host.cpp',*(fw/'firmware_base').glob('*.cpp')]
            extra=['-DPRUEBA_HOST','-DPRUEBA_WATCHDOG_PERSISTENTE'] if tipo=='watchdog' else []
            if tipo=='compacto':
                obj=d/'protocolo.o'
                run(['g++',*flags,'-D__AVR__','-DENSAYO_WOKWI_TX_USB=0','-I'+str(fw/'tests/avr_formato'),
                    '-c',fw/'firmware_base/protocolo_sesion.cpp','-o',obj],d/'rama_compacta.txt')
                src=[s for s in src if s.name!='protocolo_sesion.cpp']+[obj]
        opciones=[f for f in flags if f!='-DENSAYO_EQUIPO=1']+['-DENSAYO_EQUIPO=0'] if tipo=='normal' else flags
        run(['g++',*extra,*opciones,*src,'-o',exe],d/'compilacion.txt');return str(exe)
    def transporte(exe,data,params=None):return subprocess.run([str(exe),*[str(v) for v in (params or [400,200,20,150,350,100])]],input=data,capture_output=True,check=True).stdout
    try:
        if not a.puerto:
            for nombre in ('kernel','gpio','normal','formato'):
                exe=paso('compilar_'+nombre,lambda d,n=nombre:compilar(d,n))
                paso(nombre,lambda d,e=exe:run([e],d/'resultado.txt'))
            paso('peer_equipo_v3',lambda d:run(['node',fw/'tests/test_peer_equipo.mjs'],d/'resultado.txt'))
            exe=paso('compilar_host',lambda d:compilar(d,'control'))
            from protocolo_arranque_usb import probar as arranque_usb
            paso('arranque_usb',lambda d:arranque_usb(repo,fw,d,exe))
            paso('equipo',lambda d:probar(repo,fw,d,lambda data:transporte(exe,data),(*BASE,'apagado','timeout_sin_vent')))
            wd=paso('compilar_watchdog',lambda d:compilar(d,'watchdog'))
            paso('watchdog_persistencia',lambda d:probar(repo,fw,d,lambda data:transporte(wd,data),('watchdog',)))
            from protocolo_alarmas_pdf import probar as alarmas
            for g in ('normal','fio2'):
                paso('regresion_'+g,lambda d,g=g:alarmas(repo,fw,d,lambda data:transporte(exe,data,[400,200,20,150,350,50 if g=='fio2' else 100]),g,VERSION))
            from protocolo_r26 import probar as r26
            paso('regresion_r26',lambda d:r26(repo,fw,d,lambda data:transporte(exe,data),VERSION))
            compacto=paso('compilar_compacto',lambda d:compilar(d,'compacto'))
            def comparar(d):
                casos=[]
                # Misma entrada, mismas A/T/R/L/E; D de desarrollo se omiten.
                for nombre in ('equipo','regresion_normal','regresion_fio2','regresion_r26'):
                    rutas=estado['pasos'][nombre]['archivos']
                    for f in rutas:
                        entrada=Path(f)
                        if entrada.name!='entrada.txt':continue
                        esperado=(entrada.parent/'salida.txt').read_bytes()
                        raw=transporte(compacto,entrada.read_bytes(),[400,200,20,150,350,50 if nombre=='regresion_fio2' else 100])
                        filtrar=lambda b:[l for l in b.splitlines() if not l.startswith(b'$D,')]
                        if filtrar(raw)!=filtrar(esperado):raise ValueError('Rama compacta distinta: '+str(entrada))
                        casos.append(str(entrada));(d/(nombre+'_'+entrada.parent.name+'.txt')).write_bytes(raw)
                if len(casos)!=20:raise ValueError('Faltan vectores de comparacion compacta: '+str(len(casos)))
                return dict(ok=True,casos=len(casos),tramas='H/P/A/T/R/L/E identicas; solo D de desarrollo omitidas',emulacion_avr=False)
            paso('serializacion_compacta',comparar)
        else:
            import serial
            sys.path.insert(0,str(repo/'banco_pruebas_estudiantes/banco_pruebas'))
            from banco_lib.protocolo import parsear
            from transporte_r26_wokwi import SerieR26
            def wokwi(d):
                with serial.serial_for_url(a.puerto,baudrate=250000,timeout=.02) as ser:
                    tr=SerieR26(ser,parsear,VERSION)
                    try:return probar(repo,fw,d,lambda data:tr.ejecutar(data,[400,200,20,150,350,100]),BASE if a.caso=='base' else ('apagado',))
                    finally:
                        (d/'transporte_recibido.txt').write_bytes(tr.raw+tr.buffer)
                        (d/'transporte_enviado.txt').write_bytes(tr.enviados)
            paso('equipo',wokwi)
    except Exception as e:
        resumen.write_text(json.dumps(dict(ok=False,firmware=VERSION,error=str(e),reanudable=True),indent=2)+'\n',encoding='utf-8')
        print('INCOMPLETA:',e,'\nRepetir MISMO comando con --continuar; ningun paso se omite.',flush=True);return 1
    resultados={k:v['resultado'] for k,v in estado['pasos'].items()}
    aprobados=len(resultados['equipo']['casos'])+(0 if a.puerto else len(resultados['watchdog_persistencia']['casos']))
    esperados=(4 if a.caso=='base' else 1) if a.puerto else 7
    reg=sum(len(resultados[k]['casos']) for k in ('regresion_normal','regresion_fio2','regresion_r26') if k in resultados)
    r=dict(ok=aprobados==esperados and (bool(a.puerto) or reg==14),firmware=VERSION,tipo='Wokwi' if a.puerto else 'Escritorio',casos_aprobados=aprobados,casos_esperados=esperados,
        regresion_casos=reg,resultados=resultados,errores=[],tiempo_real_validado=False)
    resumen.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    txt=f"ESTADO: {'APROBADO' if r['ok'] else 'INCOMPLETO'}\nFirmware: {VERSION}\nEquipo: {aprobados}/{esperados}\nRegresion: {reg}\nErrores: ninguno\nTiempos fisicos: pendientes de placa\n"
    (out/'LEER_RESULTADO.txt').write_text(txt,encoding='utf-8');print(txt,flush=True);return 0 if r['ok'] else 1

if __name__=='__main__':raise SystemExit(main())
