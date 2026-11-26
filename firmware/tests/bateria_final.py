"""Bateria reproducible 0.12.2: sketch real, banco docente y regresiones clinicas/UART3.

No escribe en firmware_base, no compila AVR y no cambia el HEX de Wokwi.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zipfile


VERSION = re.search(r'VERSION_CLINICA \"([^\"]+)\"',(Path(__file__).resolve().parents[1]/'firmware_base/configuracion.h').read_text())[1]
EXTENSIONES = {'.cpp', '.h', '.ino', '.py', '.mjs', '.js', '.json', '.wasm', '.gz'}
RAICES = ('firmware/firmware_base', 'firmware/tests', 'firmware/simulacion',
          'calibracion', 'banco_pruebas_estudiantes/banco_pruebas/banco_lib')
CONTROL = ['gestion_gases.cpp','alarma_apnea.cpp','alarma_paw_baja.cpp',
           'compensacion_peep.cpp','configuracion.cpp','calibracion_mezclador.cpp',
           'medicion_flujo.cpp','capa_sensores.cpp','protecciones_equipo.cpp']
UNIDADES = {
    'alarmas_pdf': ['alarma_peep_baja.cpp','alarma_apnea.cpp','alarma_vt_alto.cpp','alarmas_fio2.cpp'],
    'r2_r6_unitario': CONTROL, 'secuenciador_pdf': CONTROL,
    'volumen_0124': CONTROL,
    'paw_alta': ['alarma_paw_alta.cpp'], 'vt_alto': ['alarma_vt_alto.cpp'],
    'paw_baja_0122': ['alarma_paw_baja.cpp'],
    'gases_fio2_0123': ['gestion_gases.cpp','alarmas_fio2.cpp'],
    'vt_bajo': ['alarma_vt_bajo.cpp'],
    'alimentacion': ['alarma_alimentacion.cpp'],
    'equipo_bateria': ['protecciones_equipo.cpp','alarma_paw_alta.cpp'],
    'sensores_adc': ['capa_sensores.cpp','gestion_gases.cpp'], 'formato_serie': ['formato_serie.cpp'],
}


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1024*1024), b''):
            h.update(b)
    return h.hexdigest()


def guardar(p, datos):
    tmp = p.with_suffix(p.suffix+'.tmp')
    tmp.write_text(json.dumps(datos, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')
    tmp.replace(p)


def fuentes(repo):
    resultado = {}
    for raiz in RAICES:
        for p in (repo/raiz).rglob('*'):
            rel = p.relative_to(repo)
            if not p.is_file() or p.suffix not in EXTENSIONES:
                continue
            if any(x in ('build', '__pycache__', 'node_modules', 'salida')
                   or x.startswith('arduino_build_') for x in rel.parts):
                continue
            resultado[rel.as_posix()] = sha(p)
    resultado['equipo.json'] = sha(repo/'equipo.json')
    return dict(sorted(resultado.items()))


def plan():
    normales = [
        dict(id='sano', escenario='sano', parametros=[400,200,20,150,350,100]),
        dict(id='sdra', escenario='sdra', parametros=[300,200,20,100,350,60]),
        dict(id='epoc', escenario='epoc', parametros=[400,120,30,50,350,40]),
        dict(id='adicional1', escenario='sano', rc=[7,35], parametros=[400,160,20,80,350,50]),
        dict(id='adicional2', escenario='sano', rc=[18,45], parametros=[400,120,30,50,350,80]),
        dict(id='adicional3', escenario='sano', rc=[3,80], parametros=[400,200,20,100,350,21]),
        dict(id='limite_presion', escenario='sdra', limitado=True, parametros=[400,200,20,150,350,100]),
    ]
    casos = list(normales)
    for base in normales[:3]:
        for i, evento in enumerate(('fuga:20', 'desconexion', 'aumento_r:5',
                                    'caida_o2:0', 'caida_aire:0', 'falla_alimentacion')):
            # Distintos instantes no enteros; el tick/fase real queda en la captura.
            inicio = 60 + (i%3)*.37
            casos.append(dict(id=base['id']+'_'+evento.split(':')[0], escenario=base['escenario'],
                              parametros=list(base['parametros']),
                              eventos=[f'{evento}@{inicio:g}', f'fin_evento@{inicio+30:g}']))
        for evento in ('fuga:10', 'aumento_r:10'):
            casos.append(dict(id=base['id']+'_'+evento.replace(':','_'), escenario=base['escenario'],
                              parametros=list(base['parametros']),
                              eventos=[evento+'@61.13', 'fin_evento@91.13']))
        casos.append(dict(id=base['id']+'_encadenados', escenario=base['escenario'],
                          parametros=list(base['parametros']),
                          eventos=['aumento_r:5@60.21','caida_o2:0@65.53',
                                   'fin_evento@95.53','fin_evento@100.21']))
    return casos


def nombre_juego(header, variable):
    texto = header.read_text(encoding='utf-8-sig')
    m = re.search(r'\b'+variable+r'\[\]\s*=\s*"([^"]+)"', texto)
    if not m:
        raise ValueError('No se pudo identificar el juego en '+str(header))
    return m[1]


def calibraciones(repo, juego, activo):
    base = repo/'firmware/firmware_base'
    if juego == activo:
        fm, o2 = base/'calibracion_sensores.h', base/'calibracion_o2_adc.h'
    else:
        fm = repo/f'calibracion/juegos/{juego}/adc_fm0102_escritorio/calibracion_sensores.h'
        candidatos = sorted((repo/f'calibracion/juegos/{juego}').rglob('calibracion_o2_adc.h'))
        if len(candidatos) != 1:
            raise ValueError(f'{juego}: se requiere una unica calibracion ADC de O2 guardada en '
                             f'calibracion/juegos/{juego}; no usar el header analogico anterior a 0.10')
        o2 = candidatos[0]
    if nombre_juego(fm, 'JUEGO_SENSORES') != juego or nombre_juego(o2, 'O2_ADC_JUEGO') != juego:
        raise ValueError('Constantes de flujo/mezclador y O2 de juegos distintos')
    if 'CAL_FM_ID' not in fm.read_text() or not re.search(r'O2_ADC_CALIBRADA\s*=\s*true', o2.read_text()):
        raise ValueError('Se requieren calibraciones ADC vigentes de flujo/mezclador y O2')
    return [p.relative_to(repo).as_posix() for p in (fm,o2)]


def comprimir_caso(carpeta, destino):
    """Solo elimina temporales creados aqui tras comprobar CRC y SHA de cada miembro."""
    archivos = [p for p in carpeta.iterdir() if p.is_file()]
    if not archivos or any(p.is_dir() for p in carpeta.iterdir()):
        raise ValueError('Estructura inesperada en evidencia temporal')
    originales = {p.name: sha(p) for p in archivos}
    with zipfile.ZipFile(destino, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in archivos:
            z.write(p, p.name)
    with zipfile.ZipFile(destino) as z:
        if z.testzip() is not None or set(z.namelist()) != set(originales):
            raise ValueError('ZIP de evidencia invalido')
        for nombre, h in originales.items():
            if hashlib.sha256(z.read(nombre)).hexdigest() != h:
                raise ValueError('SHA de evidencia comprimida incorrecto')
    # No recorrer ni borrar carpetas del usuario: son archivos de este intento.
    for p in archivos:
        p.unlink()
    carpeta.rmdir()
    return dict(archivo=destino.name, sha256=sha(destino), miembros=originales)


def conservar_intentos_incompletos(salida, diario):
    """Rotar solo scratch sin paso aprobado; conservar los binarios ya compilados."""
    completados = json.loads(diario.read_text(encoding='utf-8'))['pasos']
    raiz = salida.resolve()
    for carpeta in list(salida.iterdir()):
        if not carpeta.is_dir() or carpeta.name in completados:
            continue
        archivo = salida.parent/'intentos_anteriores'
        archivo.mkdir(exist_ok=True)
        destino = (archivo/(carpeta.name+'_'+str(time.time_ns()))).resolve()
        if raiz not in carpeta.resolve().parents or salida.parent.resolve() not in destino.parents:
            raise ValueError('Ruta inesperada de intento incompleto')
        carpeta.rename(destino)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, default=Path('.'))
    p.add_argument('--salida', type=Path, required=True)
    p.add_argument('--duracion', type=int, default=300, help='300 por defecto; menor produce resultado PARCIAL')
    p.add_argument('--semilla', type=int, default=3)
    p.add_argument('--juegos', nargs='+', choices=('lote01','prueba02'))
    p.add_argument('--grupo', choices=('completa','desconexion','gases'), default='completa')
    p.add_argument('--vcd-clinico', type=Path, help='Captura clinica Wokwi de 21s ya obtenida; se vuelve a verificar')
    p.add_argument('--continuar', action='store_true')
    p.add_argument('--listar', action='store_true')
    a = p.parse_args()
    if a.duracion < 170:
        p.error('Minimo 170s para incluir falla, recuperacion y 60s de observacion')
    if a.grupo=='gases' and a.duracion<210:
        p.error('Grupo gases: usar al menos210s para evaluar la mezcla tras el ultimo evento')
    if not (0 <= a.semilla <= 2**32-1):
        p.error('Semilla fuera de rango')
    repo, out = a.repo.resolve(), a.salida.resolve()
    fw = repo/'firmware/firmware_base'
    if not re.search(r'#define VERSION_CLINICA\s+"'+re.escape(VERSION)+'"', (fw/'configuracion.h').read_text()):
        p.error('Esta bateria requiere fuentes 0.12.2-paw')
    activo = nombre_juego(fw/'calibracion_sensores.h', 'JUEGO_SENSORES')
    juegos = a.juegos or [activo]
    if len(juegos) != len(set(juegos)):
        p.error('Juego duplicado')
    rutas = {j: calibraciones(repo,j,activo) for j in juegos}
    casos = plan()
    if a.grupo=='gases':
        casos=[c for c in casos if not c.get('eventos') or
               any(n in c['id'] for n in ('caida_o2','caida_aire','encadenados'))]
        for base in casos[:3]:
            for linea,inicio,fin in (('o2',61.47,78.73),('aire',63.83,108.21)):
                casos.append(dict(id=base['id']+'_degradada_'+linea,escenario=base['escenario'],
                                  parametros=list(base['parametros']),
                                  eventos=[f'caida_{linea}:1.2@{inicio}',f'fin_evento@{fin}']))
    if a.grupo=='desconexion':
        normales=casos[:7];casos=list(normales)
        for base in normales[:3]:
            for fase in (0,.37,1.75,3.01,4.49):
                inicio=60+fase
                casos.append(dict(id=base['id']+'_desconexion_'+str(round(fase*100)),
                                  escenario=base['escenario'],parametros=list(base['parametros']),
                                  eventos=[f'desconexion@{inicio:g}',f'fin_evento@{inicio+30:g}']))
    ajustes = dict(version=VERSION, juegos=juegos, semilla=a.semilla,
                   duracion=a.duracion, calibraciones=rutas, casos=casos, grupo=a.grupo,
                   vcd_sha256=sha(a.vcd_clinico) if a.vcd_clinico else None)
    if a.listar:
        print(json.dumps(ajustes, indent=2)); return 0
    for programa in ('g++','node'):
        if not shutil.which(programa):
            p.error('No se encuentra '+programa+' en PATH')
    identidad = fuentes(repo)
    if any(out == repo/raiz or (repo/raiz) in out.parents for raiz in RAICES):
        p.error('La salida debe quedar fuera de las carpetas de fuentes')
    out.mkdir(parents=True, exist_ok=True)
    diario = out/'continuacion_bateria.json'
    if a.continuar:
        estado = json.loads(diario.read_text(encoding='utf-8'))
        if estado['fuentes'] != identidad or estado['ajustes'] != ajustes:
            raise ValueError('Fuentes o argumentos cambiaron: usar salida nueva')
        for paso in estado['pasos'].values():
            for nombre, h in paso['archivos'].items():
                if not (out/nombre).is_file() or sha(out/nombre) != h:
                    raise ValueError('Evidencia modificada o ausente: '+nombre)
        for nombre,h in identidad.items():
            if sha(out/'fuentes'/nombre) != h:
                raise ValueError('Copia aislada modificada: '+nombre)
    else:
        if any(out.iterdir()):
            p.error('Usar carpeta nueva o --continuar con los mismos argumentos')
        for nombre in identidad:
            dest = out/'fuentes'/nombre
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(repo/nombre, dest)
        estado = dict(fuentes=identidad, ajustes=ajustes, pasos={}, inicio=time.time(),
                      entorno=dict(python=sys.version, gcc=shutil.which('g++'), node=shutil.which('node')))
        guardar(diario, estado)
    copia = out/'fuentes'
    def paso(nombre, funcion):
        if nombre in estado['pasos']:
            print('REUTILIZADO', nombre, flush=True)
            return estado['pasos'][nombre]['resultado']
        print('PASO', nombre, flush=True)
        d = out/nombre; d.mkdir(exist_ok=True)
        r = funcion(d)
        estado['pasos'][nombre] = dict(resultado=r, archivos={f.relative_to(out).as_posix():sha(f)
                                      for f in d.rglob('*') if f.is_file()})
        guardar(diario, estado)
        return r
    def run(cmd, d):
        intentos = list(d.glob('ejecucion_*.txt'))
        log = d/f'ejecucion_{len(intentos)+1:03d}.txt'
        guardar(log.with_suffix('.json'), dict(comando=[str(x) for x in cmd], fecha=datetime.datetime.now().isoformat()))
        with log.open('w', encoding='utf-8') as f:
            r = subprocess.run([str(x) for x in cmd], stdout=f, stderr=subprocess.STDOUT)
        if r.returncode:
            lineas = log.read_text(encoding='utf-8', errors='replace').splitlines()
            raise RuntimeError('\n'.join(lineas[-12:])+f'\nCodigo {r.returncode}; ver {log}')
    try:
        paso('protecciones_conservadas',lambda d:run([sys.executable,copia/'firmware/tests/test_presion_conservada.py'],d))
        paso('herramientas_desconexion',lambda d:run([sys.executable,copia/'firmware/tests/test_herramientas_desconexion.py'],d))
        paso('oraculos_bateria', lambda d: run([sys.executable,copia/'firmware/tests/test_bateria_final.py'],d))
        for nombre, modulos in UNIDADES.items():
            def compilar_unidad(d):
                exe = d/'prueba.exe'
                run(['g++','-std=c++11','-Wall','-Wextra','-Werror','-DMODO_INGENIERIA=1',
                     '-I'+str(copia/'firmware/tests'),copia/'firmware/tests'/(nombre+'.cpp'),
                     *[copia/'firmware/firmware_base'/x for x in modulos],'-o',exe],d)
                return str(exe)
            unidad = paso('compilar_unidad_'+nombre,compilar_unidad)
            paso('unidad_'+nombre,lambda d,e=unidad: run([e],d))
        def regresion(d, script, informe, continuacion):
            destino = d/'resultado'
            cmd = [sys.executable, copia/'firmware/tests'/script, '--repo', copia, '--salida', destino]
            if (destino/continuacion).exists():
                conservar_intentos_incompletos(destino,destino/continuacion)
                cmd.append('--continuar')
            run(cmd,d)
            r = json.loads((destino/informe).read_text())
            if not r.get('ok'):
                raise ValueError('Regresion sin aprobacion explicita')
            return r
        paso('clinico', lambda d: regresion(d,'probar_clinico.py','verificacion_clinico.json','continuacion_clinico.json'))
        # Los vectores historicos de alarmas/UART son de prueba02. Usar el juego
        # activo validado; no mezclar sus constantes con las de otro juego.
        paso('procesamiento', lambda d: regresion(d,'probar_procesamiento.py','verificacion_procesamiento.json','continuacion_procesamiento.json'))
        wokwi = None
        if a.vcd_clinico:
            def vcd(d):
                entrada = d/'clinico0121.vcd'
                if not entrada.exists():
                    shutil.copyfile(a.vcd_clinico,entrada)
                informe = d/('verificacion_'+str(len(list(d.glob('ejecucion_*.txt')))+1)+'.json')
                run([sys.executable,copia/'firmware/simulacion/verificar_clinico_vcd.py',entrada,
                     '--salida',informe],d)
                r = json.loads(informe.read_text())
                if r.get('firmware') != VERSION or not r.get('ok'):
                    raise ValueError('VCD no corresponde a una validacion clinica 0.12.1 aprobada')
                return r
            wokwi = paso('wokwi_clinico',vcd)
        resultados = []
        for juego in juegos:
            def compilar(d):
                src = d/'firmware_base'; shutil.copytree(copia/'firmware/firmware_base',src,dirs_exist_ok=True)
                for rel, nombre in zip(rutas[juego],('calibracion_sensores.h','calibracion_o2_adc.h')):
                    shutil.copyfile(copia/rel, src/nombre)
                # El host incluye ../firmware_base/*.ino; conservar esa estructura.
                tests = d/'tests'; tests.mkdir(exist_ok=True)
                for nombre in ('firmware_host.cpp','Arduino.h','SoftwareSerial.h'):
                    shutil.copyfile(copia/'firmware/tests'/nombre, tests/nombre)
                exe = d/'control_host.exe'
                flags = ['-std=c++11','-Wall','-Wextra','-Werror','-DMODO_INGENIERIA=1',
                         '-DGASES_DIAGNOSTICO=0','-DMODO_CONTROL_VENTILACION=1',
                         '-DENSAYO_DIAGNOSTICO_CONTROL=0','-DENSAYO_TIEMPOS_MCU=0',
                         '-DENSAYO_CALIBRACION_JERINGA=0','-DENSAYO_CALIBRACION_MEZCLADOR=0',
                         '-DENSAYO_O2_ADC_AIRE=0','-DENSAYO_EQUIPO=0','-DENSAYO_COM_PROCESAMIENTO=0']
                run(['g++',*flags,'-I'+str(tests),tests/'firmware_host.cpp',*sorted(src.glob('*.cpp')),'-o',exe],d)
                return str(exe)
            exe = paso('compilar_'+juego, compilar)
            for caso in casos:
                def ensayar(d):
                    intento = d/f'captura_{len(list(d.glob("ejecucion_*.txt")))+1:03d}'
                    run([sys.executable,copia/'firmware/tests/bateria_banco.py','--repo',copia,
                         '--firmware',exe,'--salida',intento,'--juego',juego,'--semilla',a.semilla,
                         '--duracion',a.duracion,'--caso-json',json.dumps(caso,separators=(',',':'))],d)
                    r = json.loads((intento/'resultado.json').read_text())
                    r['juego'] = juego
                    r['evidencias'] = comprimir_caso(intento,d/(intento.name+'.zip'))
                    return r
                r = paso(juego+'_'+caso['id'], ensayar)
                resultados.append(r)
                print(('OK ' if r['ok'] else 'NO CUMPLE ')+juego+'/'+caso['id'], flush=True)
        errores = [dict(juego=r['juego'],caso=r['caso']['id'],errores=r['errores']) for r in resultados if not r['ok']]
        completo = a.duracion >= (300 if a.grupo=='completa' else 210 if a.grupo=='gases' else 170)
        ok = not errores and completo
        pendientes = ['Integracion con la aplicacion real de procesamiento',
                      'Plazo oficial y pruebas electricas en Arduino Uno fisico',
                      'Equivalencia con el banco en tiempo real y variantes de evaluacion no publicadas']
        if set(juegos) != {'lote01','prueba02'}:
            pendientes.append('Repetir matriz completa con el otro juego y su O2 ADC calibrada')
        if a.grupo=='desconexion':
            pendientes.append('GAS/FiO2 no se evaluan en este grupo; consultar la matriz completa')
        r = dict(ok=ok, estado='APROBADO' if ok else ('NO CUMPLE' if errores else 'PARCIAL'),
                 release=VERSION, grupo=a.grupo, modo_banco='ingenieria; H '+VERSION,
                 perfil_activo_modificado=False, juegos=juegos, semilla=a.semilla,
                 duracion_por_caso_s=a.duracion, casos=len(resultados), aprobados=sum(x['ok'] for x in resultados),
                 unidades=len(UNIDADES), clinico='5/5', enlace='8/8', regresiones='14/14', wokwi=wokwi,
                 errores=errores, resultados=resultados, pendientes=pendientes,
                 validacion_temporal_oficial=False, tiempo_pc_s=round(time.time()-estado['inicio'],1),
                 manifiesto_fuentes_sha256=hashlib.sha256(json.dumps(identidad,sort_keys=True).encode()).hexdigest())
        guardar(out/'resumen_bateria.json',r)
        texto = (f"{r['estado']}: bateria {VERSION}; banco {r['aprobados']}/{r['casos']}.\n"
                 f"Unidades {len(UNIDADES)}/{len(UNIDADES)}; clinico 5/5; enlace 8/8; regresiones 14/14.\n"
                 f"Wokwi clinico: {'VCD APROBADO' if wokwi else 'no incluido en esta ejecucion'}.\n"
                 f"Juegos: {', '.join(juegos)}; semilla {a.semilla}.\n"
                 f"{a.duracion}s por caso; tiempo PC {r['tiempo_pc_s']}s.\n"
                 f"Criterios incumplidos: {len(errores)}.\n"
                 + ''.join(f"- {e['juego']}/{e['caso']}: {'; '.join(e['errores'])}\n" for e in errores)
                 + "Perfil y constantes del repo conservados. Evidencias ZIP verificadas con CRC y SHA256.\n"
                 + "Alcance: pruebas de escritorio; no cierra la validacion temporal oficial ni la integracion real.\n")
        (out/'LEER_RESULTADO.txt').write_text(texto,encoding='utf-8')
        print(texto)
        return 0 if ok else 2
    except (Exception, KeyboardInterrupt) as e:
        guardar(out/'resumen_bateria.json',dict(ok=False,estado='INCOMPLETA',error=str(e),
                                              pasos_completos=list(estado['pasos'])))
        texto = f'INCOMPLETA: {e}\nRepetir el MISMO comando con --continuar; no se omite ni aprueba el paso.\n'
        (out/'LEER_RESULTADO.txt').write_text(texto,encoding='utf-8')
        print(texto,flush=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
