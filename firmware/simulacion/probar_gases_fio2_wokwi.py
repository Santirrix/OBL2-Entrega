"""GAS/FiO2: falla de una linea y retorno al reparto calibrado, banco docente.

Usa espera funcional ampliada; no certifica plazos oficiales del enlace.
"""
import argparse
import json
from pathlib import Path
import re
import statistics
import sys
import time

VERSION=re.search(r'VERSION_CLINICA "([^"]+)"',(Path(__file__).resolve().parents[1]/'firmware_base/configuracion.h').read_text())[1]
PARAMETROS=[300,200,20,100,350,60]
DURACION=110
N_TICKS=DURACION*100


def ensayar(repo,transporte,salida,caso,espera_a=2):
    from banco_funcional_wokwi import clase_prueba
    repo=Path(repo).resolve();salida=Path(salida).resolve()
    if salida.exists() and any(salida.iterdir()):raise ValueError('Usar salida nueva para conservar evidencias')
    salida.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(repo/'banco_pruebas_estudiantes/banco_pruebas'))
    sys.path.insert(0,str(repo/'firmware/tests'))
    from banco_lib.escenarios import PUBLICADOS,parsear_evento
    from banco_lib.simulacion import Equipo
    from banco_lib.sensores import JuegoSensores
    from banco_lib import informe
    from bateria_banco import validar_eventos
    Clase=clase_prueba(repo,espera_a,firmware_esperado=VERSION,parametros=PARAMETROS)
    p=Clase(transporte,Equipo.desde_archivo(repo/'equipo.json'),PUBLICADOS['sdra'],
            JuegoSensores('prueba02',3),'prueba',DURACION,
            [parsear_evento(f'caida_{caso}:0@10.37'),parsear_evento('fin_evento@40.37')],salida,
            rapido=True,sin_procesamiento=True,mostrar=lambda _:None)
    errores=[];inicio=time.perf_counter()
    try:res=p.ejecutar()
    except Exception as e:
        errores.append(str(e));res=p.res;res.motivo_fin='ERROR_FUNCIONAL'
        if not p.log.closed:p._registrar('error_funcional',k=p.k,detalle=str(e));p._cerrar()
    informe.generar(res,p.ruta_informe,p.ruta_ciclos)
    alarmas=[c for _,t,c in res.tramas if t=='L']
    detalle,problemas=validar_eventos(res.eventos,alarmas);errores.extend(problemas)
    if res.motivo_fin!='FIN' or len(res.ticks)!=N_TICKS:errores.append('Captura incompleta')
    if res.tramas_invalidas or res.a_atrasadas or res.reinicios:errores.append('Errores de comunicacion/reinicio')
    if any(not x['a_recibida'] for x in res.ticks) or len(p.latencias)!=N_TICKS:
        errores.append('Falta A confirmada; no aceptar avanzar el modelo sin respuesta')
    gas=[c for c in alarmas if c['codigo']=='GAS_FALLA']
    if [c['estado'] for c in gas]!=[1,0]:errores.append('Se requiere GAS activa/resuelta sin duplicados')
    inesperadas=[c for c in alarmas if c['codigo']!='GAS_FALLA']
    if inesperadas:errores.append('Alarmas no esperadas para la falla de linea: '+str(inesperadas))
    pico=max((x['paw'] for x in res.ticks),default=None)
    if pico is None or pico>35:errores.append('Se supero Plim')
    if any(x['vo2'] and x['vaire'] for x in res.ticks):errores.append('Lineas abiertas simultaneamente')
    if len(gas)==2:
        sana='vo2' if caso=='aire' else 'vaire'
        if not any(x[sana] for x in res.ticks if gas[0]['tick']<x['tick']<gas[1]['tick']):
            errores.append('No se observo suministro por la linea sana')
    ciclos=informe.ciclos(res)
    finales=ciclos[-5:]
    error_fio2=max((abs(c['fio2_real']-60) for c in finales if c['fio2_real'] is not None),default=None)
    if len(finales)<5 or error_fio2 is None or error_fio2>3:
        errores.append('Mezcla real final fuera de60+/-3pp; no aprobar solo por ausencia de alarmas')
    for codigo in set(c['codigo'] for c in alarmas):
        if [c for c in alarmas if c['codigo']==codigo][-1]['estado']:
            errores.append('Alarma activa al terminar: '+codigo)
    lat=sorted(x*1000 for x in p.latencias)
    demora=(gas[1]['tick']*.01-40.37) if len(gas)==2 else None
    r=dict(ok=not errores,firmware=VERSION,caso=caso,parametros=PARAMETROS,
           tipo='FUNCIONAL_SIN_CALIFICACION_TEMPORAL',validacion_temporal_oficial=False,
           segundos_simulados=len(res.ticks)*.01,ticks=len(res.ticks),semilla=3,
           evento=detalle,alarmas=alarmas,recuperacion_gas_s=demora,
           pico_max_cmh2o=pico,error_fio2_final_max_pp=error_fio2,
           latencia_pc_mediana_ms=round(statistics.median(lat),2) if lat else None,
           respuestas_sobre100ms=sum(x>100 for x in lat),tiempo_pc_s=round(time.perf_counter()-inicio,2),errores=errores)
    (salida/'verificacion_gases_fio2_wokwi.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    texto=(('APROBADO' if r['ok'] else 'INCOMPLETA/FALLIDA')+f': GAS/FiO2 {caso}; '+
           f"recuperacion_gas_s={round(demora,2) if demora is not None else None}; "+
           f"estados={[c['estado'] for c in gas]}; ticks={len(res.ticks)}/{N_TICKS}; "+
           f"error_fio2_final_pp={round(error_fio2,2) if error_fio2 is not None else None}.\n"+
           'Espera PC ampliada; plazo oficial del enlace en placa: PENDIENTE.\n'+
           'Errores: '+str(errores)+'\n')
    (salida/'LEER_RESULTADO.txt').write_text(texto,encoding='utf-8');print(texto,flush=True)
    return r


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--puerto',default='rfc2217://localhost:4000')
    p.add_argument('--caso',choices=('aire','o2'),default='aire');a=p.parse_args()
    if not a.puerto.startswith('rfc2217://'):p.error('Usar puerto RFC2217 de Wokwi')
    if a.salida.exists() and any(a.salida.iterdir()):p.error('Salida existente: elegir una carpeta nueva')
    sys.path.insert(0,str(a.repo.resolve()/'banco_pruebas_estudiantes/banco_pruebas'))
    import serial
    from banco_lib.transporte import TransporteSerie
    class Puerto(TransporteSerie):
        def __init__(self):
            self.ser=serial.serial_for_url(a.puerto,baudrate=250000,timeout=0)
            self.descripcion='Wokwi RFC2217 funcional; ventana PC2s; alarmas en ticks10ms'
    tr=None
    try:
        tr=Puerto();r=ensayar(a.repo,tr,a.salida,a.caso);return 0 if r['ok'] else 2
    except Exception as e:
        if tr:tr.cerrar()
        a.salida.mkdir(parents=True,exist_ok=True)
        (a.salida/'LEER_RESULTADO.txt').write_text('INCOMPLETA: '+str(e)+'\n',encoding='utf-8')
        print('INCOMPLETA:',e);return 1


if __name__=='__main__':sys.exit(main())
