"""Compara intervalos micros() del MCU con espera/avance de reloj de PC. No aprueba plazos oficiales."""
import argparse,json,re
from pathlib import Path
VERSION='0.10.5-time'
PATRON=re.compile(r'm=([0-9A-F]{8})/([0-9A-F]{8})/([0-9A-F]{8})/([0-9A-F]{8})/([0-9A-F]{2})')

def analizar(registros,funcional,origen='AVR simulado en Wokwi'):
    errores=[];ventanas=[];acumulado=0
    if funcional.get('firmware')!=VERSION:errores.append('Firmware de medicion incorrecto')
    for fila in registros:
        if fila.get('tipo')!='rx' or fila.get('trama')!='D':continue
        c=fila['campos'];texto=c.get('texto','')
        if not texto.startswith('m='):continue
        m=PATRON.fullmatch(texto)
        if not m:errores.append('Formato de medida invalido');continue
        calc,a,servicio,reloj,n=[int(v,16) for v in m.groups()]
        if n!=100:errores.append('Ventana distinta de100 muestras')
        if not calc<=a<=servicio:errores.append('Intervalos MCU incoherentes')
        acumulado+=n
        if c['tick']!=acumulado-1:errores.append('Ventana ausente/duplicada/desordenada')
        pc=fila.get('pc_monotonic_s')
        if not isinstance(pc,(int,float)):errores.append('Falta reloj monotono PC');pc=None
        ventanas.append(dict(tick=c['tick'],n=n,calculo_us=calc,hasta_a_us=a,servicio_s_us=servicio,reloj_us=reloj,pc_s=pc))
    if acumulado!=funcional.get('ticks') or not ventanas:errores.append('Faltan medidas MCU: '+str(acumulado)+'/'+str(funcional.get('ticks')))
    if funcional.get('respuestas_a')!=funcional.get('ticks'):errores.append('Faltan respuestas A')
    suma_mcu=0;suma_pc=0
    for previo,actual in zip(ventanas,ventanas[1:]):
        dmc=(actual['reloj_us']-previo['reloj_us'])&0xffffffff
        dpc=actual['pc_s']-previo['pc_s'] if actual['pc_s'] is not None and previo['pc_s'] is not None else 0
        if dmc==0 or dmc>=0x80000000 or dpc<=0:errores.append('Relojes reiniciados o fuera de orden');continue
        suma_mcu+=dmc;suma_pc+=dpc
    maximos={nombre:max((v[nombre] for v in ventanas),default=None) for nombre in ('calculo_us','hasta_a_us','servicio_s_us')}
    return dict(ok_medicion=not errores,ok_funcional=funcional.get('ok_funcional',False),firmware=VERSION,origen=origen,
        validacion_temporal_oficial=False,ventanas=len(ventanas),muestras_mcu=acumulado,maximos_mcu_us=maximos,
        reloj_avr_s_por_s_pc=round(suma_mcu/1e6/suma_pc,4) if suma_pc else None,
        espera_pc_a_ms=funcional.get('latencia_pc_ms'),respuestas_sobre100ms=funcional.get('respuestas_sobre100ms'),
        errores_funcionales=funcional.get('errores',[]),
        intervalos_mcu_menores10ms={n:v<10000 if v is not None else None for n,v in maximos.items()},
        alcance='Desde entrada al parser de S completa. Excluye recepcion previa/cola USB, housekeeping exterior y D de medicion. Flush conservador incluido.',
        errores=errores,datos_ventanas=ventanas)

def guardar(salida,r):
    salida=Path(salida);salida.mkdir(parents=True,exist_ok=True)
    (salida/'verificacion_tiempos_mcu.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    estado='COMPLETA' if r.get('ok_medicion') else 'INCOMPLETA'
    texto=(f"MEDICION: {estado}\nFirmware: {VERSION}\nOrigen: {r.get('origen','no determinado')}\n"
        f"Muestras MCU: {r.get('muestras_mcu')} en {r.get('ventanas')} ventanas\n"
        f"Maximos MCU(us): {r.get('maximos_mcu_us')}\n"
        f"Espera PC por A(ms): {r.get('espera_pc_a_ms')}\n"
        f"Respuestas PC sobre100ms: {r.get('respuestas_sobre100ms')}\n"
        f"Reloj AVR(s) por segundo PC: {r.get('reloj_avr_s_por_s_pc')}\n"
        f"Funcional: {r.get('ok_funcional')}\nErrores funcionales: {r.get('errores_funcionales',[])}\nErrores de medicion: {r.get('errores')}\n"
        "VALIDACION TEMPORAL OFICIAL: PENDIENTE. No se restan tiempos de relojes distintos.\n"
        "Los tramos medidos no incluyen RX/cola previa,servicios exteriores ni el D de medida.\n")
    (salida/'LEER_TIEMPOS_MCU.txt').write_text(texto,encoding='utf-8');print(texto,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[2]);p.add_argument('--puerto',default='rfc2217://localhost:4000')
    p.add_argument('--salida',type=Path,required=True);a=p.parse_args()
    if a.salida.exists():p.error('Usar salida nueva')
    from banco_funcional_wokwi import ensayar
    from banco_wokwi import TransporteWokwi
    transporte=None
    try:
        transporte=TransporteWokwi(a.puerto)
        f=ensayar(a.repo,transporte,a.salida,30,2,firmware_esperado=VERSION,espera_cierre=2)
        capturas=list(a.salida.glob('banco_*.jsonl'))
        if len(capturas)!=1:raise ValueError('Captura no encontrada o ambigua')
        with capturas[0].open(encoding='utf-8') as archivo:r=analizar((json.loads(l) for l in archivo),f)
    except Exception as e:
        if transporte:transporte.cerrar()
        r=dict(ok_medicion=False,ok_funcional=False,validacion_temporal_oficial=False,errores=[str(e)])
    guardar(a.salida,r)
    return 0 if r['ok_medicion'] and r['ok_funcional'] else 1

if __name__=='__main__':raise SystemExit(main())
