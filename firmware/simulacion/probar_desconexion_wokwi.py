"""PAW_BAJA 0.12.2: banco docente sincronizado S/A; plazo de alarma en ticks MCU.

La espera funcional de PC no certifica los plazos oficiales del enlace.
"""
import argparse
import json
from pathlib import Path
import statistics
import re
import sys
import time

VERSION=re.search(r'VERSION_CLINICA \"([^\"]+)\"',(Path(__file__).resolve().parents[1]/'firmware_base/configuracion.h').read_text())[1]
PARAMETROS={
    'sano':[400,200,20,150,350,100],
    'sdra':[300,200,20,100,350,60],
    'epoc':[400,120,30,50,350,40],
}


def ensayar(repo,transporte,salida,escenario,espera_a=2):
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
    Clase=clase_prueba(repo,espera_a,firmware_esperado=VERSION,parametros=PARAMETROS[escenario])
    p=Clase(transporte,Equipo.desde_archivo(repo/'equipo.json'),PUBLICADOS[escenario],
            JuegoSensores('prueba02',3),'prueba',32,
            [parsear_evento('desconexion@10.37'),parsear_evento('fin_evento@15.37')],salida,
            rapido=True,sin_procesamiento=True,mostrar=lambda s:None)
    errores=[];inicio=time.perf_counter()
    try:res=p.ejecutar()
    except Exception as e:
        errores.append(str(e));res=p.res;res.motivo_fin='ERROR_FUNCIONAL'
        if not p.log.closed:p._registrar('error_funcional',k=p.k,detalle=str(e));p._cerrar()
    informe.generar(res,p.ruta_informe,p.ruta_ciclos)
    alarmas=[c for _,t,c in res.tramas if t=='L']
    detalle,problemas=validar_eventos(res.eventos,alarmas);errores.extend(problemas)
    if res.motivo_fin!='FIN' or len(res.ticks)!=3200:errores.append('Captura incompleta')
    if res.tramas_invalidas or res.a_atrasadas or res.reinicios:errores.append('Errores de comunicacion/reinicio')
    if any(not x['a_recibida'] for x in res.ticks) or len(p.latencias)!=3200:
        errores.append('Falta A confirmada; no aceptar avanzar el modelo sin respuesta')
    if len(detalle)!=1:errores.append('No se registro el evento y su reversion')
    despues=[c for c in alarmas if c['codigo']=='PAW_BAJA' and c['tick']>=1037]
    if [c['estado'] for c in despues]!=[1,0]:errores.append('Se requieren exactamente activacion y recuperacion nuevas')
    if any(c['estado'] and c['codigo'] in ('PEEP_BAJA','APNEA','VT_BAJO','VT_ALTO') and 1037<=c['tick']<2537 for c in alarmas):
        errores.append('Alarma secundaria no inhibida durante desconexion/recuperacion')
    pico=max((x['paw'] for x in res.ticks),default=None)
    if pico is None or pico>PARAMETROS[escenario][4]/10:errores.append('Se supero Plim')
    lat=sorted(x*1000 for x in p.latencias)
    r=dict(ok=not errores,firmware=VERSION,escenario=escenario,parametros=PARAMETROS[escenario],
           tipo='FUNCIONAL_SIN_CALIFICACION_TEMPORAL',validacion_temporal_oficial=False,
           segundos_simulados=len(res.ticks)*.01,ticks=len(res.ticks),semilla=3,
           evento=detalle,alarmas=alarmas,pico_max_cmh2o=pico,
           latencia_pc_mediana_ms=round(statistics.median(lat),2) if lat else None,
           respuestas_sobre100ms=sum(x>100 for x in lat),tiempo_pc_s=round(time.perf_counter()-inicio,2),
           errores=errores)
    (salida/'verificacion_desconexion_wokwi.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    texto=(('APROBADO' if r['ok'] else 'INCOMPLETA/FALLIDA')+f': PAW_BAJA {escenario}; '+
           f"demora_s={detalle[0]['demora_s'] if detalle else None}; recuperacion={[c['estado'] for c in despues]}; "+
           f'ticks={len(res.ticks)}/3200; pico={pico}.\n'+
           'Espera PC ampliada; plazo oficial del enlace en placa: PENDIENTE.\n'+
           'Errores: '+str(errores)+'\n')
    (salida/'LEER_RESULTADO.txt').write_text(texto,encoding='utf-8');print(texto,flush=True)
    return r


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'))
    p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--puerto',default='rfc2217://localhost:4000')
    p.add_argument('--escenario',choices=tuple(PARAMETROS),default='epoc')
    a=p.parse_args()
    if not a.puerto.startswith('rfc2217://'):p.error('Usar puerto RFC2217 de Wokwi')
    if a.salida.exists() and any(a.salida.iterdir()):p.error('Salida existente: elegir una carpeta nueva')
    sys.path.insert(0,str(a.repo.resolve()/'banco_pruebas_estudiantes/banco_pruebas'))
    import serial
    from banco_lib.transporte import TransporteSerie
    class Puerto(TransporteSerie):
        def __init__(self):
            self.ser=serial.serial_for_url(a.puerto,baudrate=250000,timeout=0)
            self.descripcion='Wokwi RFC2217 funcional; ventana PC2s, alarma medida en ticks10ms'
    tr=None
    try:
        tr=Puerto();r=ensayar(a.repo,tr,a.salida,a.escenario);return 0 if r['ok'] else 2
    except Exception as e:
        if tr:tr.cerrar()
        a.salida.mkdir(parents=True,exist_ok=True)
        (a.salida/'LEER_RESULTADO.txt').write_text('INCOMPLETA: '+str(e)+'\n',encoding='utf-8')
        print('INCOMPLETA:',e);return 1


if __name__=='__main__':sys.exit(main())
