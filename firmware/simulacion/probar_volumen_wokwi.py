"""Regresiones dirigidas de volumen, semilla4, con el banco docente sincronizado.

La espera ampliada de PC no certifica los plazos oficiales del enlace fisico.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import time

VERSION=re.search(r'VERSION_CLINICA "([^"]+)"',
    (Path(__file__).resolve().parents[1]/'firmware_base/configuracion.h').read_text())[1]
DURACIONES={'adicional2':300,'sano_encadenados':180}
REVISION_ENSAYO='vol0124-pc2'


def ensayar(repo,transporte,salida,caso,espera_a=2):
    from banco_funcional_wokwi import clase_prueba
    from registro_transporte_volumen import RegistroTransporte
    repo=Path(repo).resolve();salida=Path(salida).resolve()
    if salida.exists() and any(salida.iterdir()):raise ValueError('Usar salida nueva')
    salida.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(repo/'banco_pruebas_estudiantes/banco_pruebas'))
    sys.path.insert(0,str(repo/'firmware/tests'))
    from banco_lib.escenarios import PUBLICADOS,Escenario,parsear_evento
    from banco_lib.simulacion import Equipo,Paciente
    from banco_lib.sensores import JuegoSensores
    from banco_lib import informe
    from bateria_final import plan
    from bateria_banco import evaluar
    c=next(c for c in plan() if c['id']==caso)
    original=PUBLICADOS[c['escenario']]
    paciente=Paciente(caso,original.paciente.sexo,original.paciente.talla_cm,*c['rc']) if 'rc' in c else original.paciente
    esc=Escenario(caso,paciente);duracion=DURACIONES[caso]
    Base=clase_prueba(repo,espera_a,firmware_esperado=VERSION,parametros=c['parametros'])
    class Clase(Base):
        def _registrar(self,tipo,**datos):
            if tipo=='fin':datos['fallos_espera_a']=self.sin_a
            super()._registrar(tipo,**datos)
            if tipo=='tick' and (datos['k']+1)%3000==0:
                print(f'S/A: {len(self.latencias)}/{duracion*100}; '
                      f'sobre2s de PC: {sum(x>2 for x in self.latencias)}',flush=True)
    registro=RegistroTransporte(transporte)
    p=Clase(registro,Equipo.desde_archivo(repo/'equipo.json'),esc,JuegoSensores('prueba02',4),
            'prueba',duracion,[parsear_evento(e) for e in c.get('eventos',[])],salida,
            rapido=True,sin_procesamiento=True,mostrar=lambda _:None)
    errores=[];inicio=time.perf_counter()
    try:res=p.ejecutar()
    except Exception as e:
        errores.append(str(e));res=p.res;res.motivo_fin='ERROR_FUNCIONAL'
        if not p.log.closed:p._registrar('error_funcional',k=p.k,detalle=str(e));p._cerrar()
    informe.generar(res,p.ruta_informe,p.ruta_ciclos)
    ciclos=informe.ciclos(res)
    completa=(res.motivo_fin=='FIN' and len(res.ticks)==duracion*100
              and len(p.latencias)==duracion*100 and all(t['a_recibida'] for t in res.ticks))
    diag=registro.guardar(salida,p.k,completa)
    if completa:
        r=evaluar(res,ciclos,c,duracion,aceptar_confirmacion_paw_alta=True)
        errores.extend(r['errores'])
    else:
        if not errores:errores.append('Captura incompleta: '+res.motivo_fin)
        r=dict(error_vt_max_ml=None,pico_real_max_cmh2o=max((t['paw'] for t in res.ticks),default=None),
               vt_bajo_por_resistencia=[],alarmas=[x for _,t,x in res.tramas if t=='L'],
               criterios_no_evaluados=['VT de la corrida completa','telemetria total',
                                      'FiO2 final','activacion/recuperacion de todos los eventos'],
               error_vt_parcial_ml=max((abs(x['vt_real_ml']-c['parametros'][0]) for x in ciclos[5:]),default=None))
    secundarias=r['vt_bajo_por_resistencia']
    if completa and caso=='sano_encadenados':
        for codigo in ('VT_BAJO','PAW_ALTA','GAS_FALLA'):
            if [c['estado'] for c in r['alarmas'] if c['codigo']==codigo]!=[1,0]:
                errores.append(codigo+': se requiere activacion/resolucion [1,0]')
        if len(secundarias)!=1:errores.append('VT_BAJO sin prueba de dos ciclos bajos/corte y dos buenos')
        finales=[x for x in ciclos if x['inicio_s']>=115.21][-5:]
        if len(finales)<5 or any(abs(x['vt_real_ml']-400)>10 for x in finales):
            errores.append('VT final fuera de400+/-10mL tras recuperacion')
    r.update(ok=completa and not errores,estado='INCOMPLETA' if not completa else ('FALLIDA' if errores else 'APROBADO'),
             errores=errores,firmware=VERSION,semilla=4,revision_ensayo=REVISION_ENSAYO,
             tipo='FUNCIONAL_SIN_CALIFICACION_TEMPORAL',validacion_temporal_oficial=False,
             ticks=len(res.ticks),respuestas_a=len(p.latencias),
             espera_a_pc_s=espera_a,respuestas_sobre2s=sum(x>2 for x in p.latencias),sin_a=p.sin_a,
             diagnostico_transporte=diag,
             respuestas_sobre100ms=sum(x>.1 for x in p.latencias),
             tiempo_pc_s=round(time.perf_counter()-inicio,2))
    (salida/'verificacion_volumen_wokwi.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    texto=(r['estado']+f': {VERSION} {caso}; semilla4; '
           f'S/A={len(p.latencias)}/{duracion*100}; pico={r["pico_real_max_cmh2o"]}.\n'
           + (f'VT error maximo tras cinco ciclos={r["error_vt_max_ml"]}mL (limite10).\n'
              if completa and caso=='adicional2' else
              f'VT_BAJO con causa verificada: {secundarias}.\n' if completa else
              f'VT parcial={r["error_vt_parcial_ml"]}mL; criterios finales NO EVALUADOS.\n')
           +f'Espera funcional PC={espera_a}s; respuestas sobre2s={r["respuestas_sobre2s"]}.\n'
           +'Errores: '+str(errores)+'\nPlazos oficiales en placa: PENDIENTES.\n')
    (salida/'LEER_RESULTADO.txt').write_text(texto,encoding='utf-8');print(texto,flush=True)
    return r


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--caso',choices=tuple(DURACIONES),required=True)
    p.add_argument('--espera-a',type=float,default=2,help='Ventana funcional PC, mayor que0.1 y hasta10s; no plazo oficial')
    p.add_argument('--puerto',default='rfc2217://localhost:4000');a=p.parse_args()
    if a.salida.exists() and any(a.salida.iterdir()):p.error('Usar una carpeta nueva')
    if not a.puerto.startswith('rfc2217://'):p.error('Usar el puerto RFC2217 de Wokwi')
    if not .1<a.espera_a<=10:p.error('--espera-a debe ser mayor que0.1 y hasta10s')
    sys.path.insert(0,str(a.repo.resolve()/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.transporte import TransporteSerie
    import serial
    class Puerto(TransporteSerie):
        def __init__(self):
            self.ser=serial.serial_for_url(a.puerto,baudrate=250000,timeout=0)
            self.descripcion=f'Wokwi funcional; S/A sincronizados; ventana PC{a.espera_a}s'
    tr=None
    try:
        print(f'Ensayo {REVISION_ENSAYO}; firmware {VERSION}; espera funcional PC{a.espera_a}s',flush=True)
        tr=Puerto();r=ensayar(a.repo,tr,a.salida,a.caso,a.espera_a);return 0 if r['ok'] else 2
    except Exception as e:
        if tr:tr.cerrar()
        a.salida.mkdir(parents=True,exist_ok=True)
        texto='INCOMPLETA: '+str(e)+'\n'
        (a.salida/'LEER_RESULTADO.txt').write_text(texto,encoding='utf-8');print(texto);return 1


if __name__=='__main__':sys.exit(main())
