"""Ensayo de UART3 con observador externo de USB/UART. Sin instrumentacion en MCU."""
import argparse,json,sys,time,re
from pathlib import Path
FW=re.search(r'VERSION_CLINICA \"([^\"]+)\"',(Path(__file__).resolve().parents[1]/'firmware_base/configuracion.h').read_text())[1]

def estadisticas(raw):
    from protocolo_procesamiento import hash_cuerpo
    r={t:dict(n=0,hash=0) for t in 'TRLEP'}
    for linea in raw.splitlines():
        if not linea.startswith(b'$'):continue
        body=linea[1:linea.rfind(b'*')];t=chr(body[0]) if body else ''
        if t in r:r[t]['n']+=1;r[t]['hash']=hash_cuerpo(r[t]['hash'],body)
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--puerto',default='rfc2217://localhost:4000');p.add_argument('--salida',type=Path,required=True);a=p.parse_args()
    repo=a.repo.resolve();out=a.salida.resolve();out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):p.error('Usar salida nueva para conservar evidencias')
    fw=Path(__file__).resolve().parents[1];sys.path.insert(0,str(fw/'tests'));sys.path.insert(0,str(repo/'banco_pruebas_estudiantes/banco_pruebas'))
    from transporte_r26_wokwi import SerieR26
    from vectores_procesamiento import crear
    from banco_lib.protocolo import parsear,armar
    import serial
    tr=None;ser=None;resultado=dict(ok=False,firmware=FW);latencias=[]
    def vigilar(t,c):
        if t=='E' and (c['codigo'] in ('TRAMA_INVALIDA','SENSOR_FALLA') or c['texto']=='UART_TX_SAT'):raise ValueError('Evento de error: '+str(c))
        if t=='L' and c['codigo']=='COM_FALLA' and c['estado']:raise ValueError('Enlace con procesamiento perdido')
    def esperar_h(n,primera=False):
        cantidad=[0]
        def pred(t,c):
            vigilar(t,c)
            if t=='H':cantidad[0]+=1
            return cantidad[0]>=n
        tr.esperar(pred,120 if n>10 else 30,ruido_reinicio=primera)
    def iniciar(vt):
        time.sleep(.05);tr.escribir(armar('K',1,10,60),lento=True);_,c=tr.esperar(lambda t,c:t=='P',20)
        actual=[c[k] for k in ('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')]
        if actual!=[vt,200,20,150,350,100]:raise ValueError('Parametros inesperados: '+str(actual))
    try:
        entrada=crear(repo);(out/'entrada.txt').write_bytes(entrada)
        ser=serial.serial_for_url(a.puerto,baudrate=250000,timeout=.02);tr=SerieR26(ser,parsear,FW)
        print('Esperando ensayo externo de parametros (44 presentaciones H del MCU)...',flush=True)
        esperar_h(44,True);iniciar(400)
        for frame in entrada.splitlines(keepends=True)[1:]:
            _,c=parsear(frame.decode('ascii'));inicio=time.monotonic();tr.escribir(frame)
            def a_o_error(t,d):
                vigilar(t,d)
                if t=='H':raise ValueError('Reinicio inesperado')
                return t=='A'
            _,act=tr.esperar(a_o_error,2)
            if act['tick']!=c['tick']:raise ValueError('A omitida/duplicada/desordenada')
            latencias.append(1000*(time.monotonic()-inicio))
            if c['tick'] and c['tick']%400==0:print('Muestras S/A:',c['tick']+1,'/1700',flush=True)
        tr.escribir(armar('X',1699,'FIN'));esperar_h(6)
        raw_datos=bytes(tr.raw);stats=estadisticas(raw_datos)
        if stats['T']['n']!=425 or stats['R']['n']!=5 or stats['L']['n']<1 or stats['P']['n']!=1:raise ValueError('Captura incompleta: '+str(stats))
        vacios=sum(l[1:l.rfind(b'*')].split(b',')[6]==b'' for l in raw_datos.splitlines() if l.startswith(b'$R,'))
        if not vacios:raise ValueError('El vector no cubrio VTe vacio')
        if len([1 for t,c in tr.tramas if t=='A'])!=1700:raise ValueError('Cantidad A incorrecta')
        # El peer SOLO solicita VT410 si sus8 casos, CRC, conteos y hash de los
        # dos UART fueron correctos. Una nueva K publica el valor aplicado.
        print('Comprobando confirmacion positiva del observador externo...',flush=True)
        iniciar(410);tr.escribir(armar('X',0,'FIN'));esperar_h(1)
        resultado=dict(ok=True,firmware=FW,casos_parametros=8,comparacion_externa_confirmada_por_P410=True,
            confirmaciones_validadas_por_peer=dict(K=4,N=3),muestras=1700,datos=stats,resumenes_vte_vacio=vacios,
            latencia_pc_max_ms=round(max(latencias),2),validacion_temporal_oficial=False,
            configuracion_final='VT410 de ensayo; detener y reiniciar Wokwi con receptor normal para volver a400')
    except Exception as e:resultado.update(error=str(e))
    finally:
        if tr:(out/'usb_recibido.txt').write_bytes(tr.raw);(out/'usb_enviado.txt').write_bytes(tr.enviados)
        if ser:ser.close()
        (out/'verificacion_procesamiento_wokwi.json').write_text(json.dumps(resultado,indent=2)+'\n',encoding='utf-8')
        texto=('APROBADO: parametros8/8; T/R/L/E/P, CRC y campos vacios; confirmacion externa P410.\n' if resultado['ok'] else 'INCOMPLETA: '+resultado.get('error','error')+'\n')+'Validacion temporal oficial en placa: pendiente.\n'
        (out/'LEER_RESULTADO.txt').write_text(texto,encoding='utf-8');print(texto)
    return 0 if resultado['ok'] else 1
if __name__=='__main__':sys.exit(main())
