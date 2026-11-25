"""Bloqueo real del AVR simulado: reinicio, WATCHDOG y buzzer persistente tras K."""
import argparse,json,re,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--puerto',default='rfc2217://localhost:4000')
    p.add_argument('--salida',type=Path,required=True);a=p.parse_args()
    if a.salida.exists():p.error('Elegir salida nueva para conservar evidencias')
    if not a.puerto.startswith('rfc2217://'):p.error('Usar RFC2217 para Wokwi')
    a.salida.mkdir(parents=True);fw=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(fw/'tests'));sys.path.insert(0,str(a.repo/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.protocolo import armar,parsear
    from transporte_r26_wokwi import SerieR26
    from protocolo_equipo import VERSION
    import serial
    def c(t,n):return float(re.search(r'\b'+n+r'\s*=\s*([-+\d.eE]+)f',t)[1])
    h=(fw/'firmware_base/calibracion_sensores.h').read_text(encoding='utf-8-sig')
    oh=(fw/'firmware_base/calibracion_o2_adc.h').read_text(encoding='utf-8-sig')
    uv=round((20.95-c(oh,'O2_ADC_OFFSET'))/c(oh,'O2_ADC_GANANCIA')*5/1023/63.76*1e6)
    tx=bytearray();tr=None;r=dict(ok=False,firmware=VERSION)
    try:
        with serial.serial_for_url(a.puerto,baudrate=250000,timeout=.02) as ser:
            tr=SerieR26(ser,parsear,VERSION)
            def enviar(t,*campos):
                b=armar(t,*campos);tx.extend(b)
                if t=='K':tr.pausa(.05)
                tr.escribir(b,lento=t=='K')
            def k(reinicio=False):
                tr.fase='watchdog: esperando H'+(' tras bloqueo' if reinicio else '')
                tr.esperar(lambda t,c:t=='H',35,ruido_reinicio=reinicio);enviar('K',1,10,60)
                tr.fase='watchdog: K enviada; esperando P'
                _,s=tr.esperar(lambda t,c:t=='P')
                if [s[n] for n in ('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')]!=[400,200,20,150,350,100]:raise ValueError('Preparar perfil watchdog')
            def medir(tick,buzzer):
                tr.fase='watchdog: S tick='+str(tick)+' esperando A'
                enviar('S',tick,round(c(h,'DP_CERO_PA')*60),round(c(h,'PAW_CERO_MV')),round(c(h,'PRES_CERO_MV')),uv,1)
                t,s=tr.esperar(lambda t,c:t in ('A','H'))
                if t!='A' or s['tick']!=tick or s['buzzer']!=buzzer:raise ValueError('A o buzzer incorrectos: '+str(s))
            k()
            for tick in range(51):medir(tick,0)
            print('A50 confirmada; esperando reinicio automatico...',flush=True)
            k(reinicio=True)
            for tick in range(3):medir(tick,1)
            enviar('X',2,'FIN');k()
            for tick in range(3):medir(tick,1)
            enviar('X',2,'FIN');tr.esperar(lambda t,c:t=='H')
            # La RX cruda se conserva intacta. Usar las tramas ya validadas:
            # durante el reinicio puede haber un byte fisico antes de $H.
            frames=tr.tramas
            errores=[c for t,c in frames if (t=='E' and c['codigo'] in ('TRAMA_INVALIDA','SENSOR_FALLA')) or (t=='L' and c['codigo']=='COM_FALLA')]
            if errores:raise ValueError('Errores durante ensayo watchdog: '+str(errores))
            eventos=[c for t,c in frames if t=='E' and c['codigo']=='WATCHDOG']
            if len(eventos)!=1:raise ValueError('Falta evento WATCHDOG unico: '+str(eventos))
            if not any(t=='D' and re.fullmatch(r'equipo=\d+ ret=1',c['texto']) and int(c['texto'].split('=')[1].split()[0])&1 for t,c in frames):raise ValueError('Falta estado WATCHDOG UART/equipo')
            ruido=[c for t,c in frames if t=='E' and c['codigo']=='OTRO' and c['texto'].startswith('RUIDO_INICIO')]
            r.update(ok=True,reinicio_automatico=True,eventos_watchdog=len(eventos),sesiones_buzzer_persistente=2,
                     ruido_inicio=ruido,ruido_rx_reinicio=tr.ruido_reinicio,errores=[])
    except Exception as e:r['errores']=[str(e)]
    finally:
        (a.salida/'enviado.txt').write_bytes(tx)
        (a.salida/'recibido.txt').write_bytes(tr.raw+tr.buffer if tr else b'')
        (a.salida/'verificacion_watchdog_equipo.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print('OK' if r['ok'] else 'INCOMPLETA',json.dumps(r),flush=True)
    return 0 if r['ok'] else 1

if __name__=='__main__':raise SystemExit(main())
