"""Ensayo COM con trazabilidad TX/RX y tolerancia de transporte explicita."""
import argparse,json,sys,time
from pathlib import Path
from recepcion_com_wokwi import RecepcionCom,configurar_tcp
from ensayo_com import CASOS,perfil,verificar
from verificar_fio2 import constantes
from verificar_gases import constantes as constantes_gas
from analizar_usb_com import analizar as analizar_usb

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--repo",type=Path,default=Path("."));p.add_argument("--puerto",default="rfc2217://localhost:4000")
p.add_argument("--salida",type=Path,default=Path("resultados/wokwi0911_com_recepcion"))
p.add_argument("--caso",choices=(*CASOS,"todas"),default="todas")
p.add_argument("--perfil-comunicacion",choices=("estricto","banco"),default="estricto")
p.add_argument("--espera-a",type=float,default=.1,help="Espera de transporte en segundos; no certifica 10ms fisicos")
p.add_argument("--pausa-byte-ms",type=float,default=0,help="Separacion de bytes de entrada para diagnostico de Wokwi; no cambia el baudrate")
p.add_argument("--diag-usb",action="store_true",help="Exigir HEX instrumentado con ENSAYO_DIAGNOSTICO_USB=1 y guardar diagnostico_usb.json")
a=p.parse_args()
if not a.puerto.startswith("rfc2217://") or not .05<=a.espera_a<=1:p.error("Usar RFC2217 y espera A entre0.05 y1s")
if not 0<=a.pausa_byte_ms<=10:p.error("La pausa por byte debe estar entre0 y10ms")
if a.diag_usb and a.caso!="perdida":p.error("El diagnostico USB se limita a --caso perdida")
fw=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(a.repo.resolve()/"banco_pruebas_estudiantes/banco_pruebas"))
from banco_lib.protocolo import armar,parsear
import serial
a.salida.mkdir(parents=True,exist_ok=True);resumen=a.salida/"verificacion_com_wokwi.json"
if resumen.exists():p.error("La salida ya tiene un informe: elegir una carpeta nueva para conservar evidencias")
resumen.write_text(json.dumps({"ok":False,"estado":"Iniciado, no finalizado"})+"\n")
resultados=[];cs,cg=constantes(fw),constantes_gas(fw)
try:
    # RFC2217 de pySerial no admite write_timeout; conservar su valor None.
    with serial.serial_for_url(a.puerto,baudrate=250000,timeout=.02) as ser:
        tcp_nodelay=configurar_tcp(ser)
        for caso in CASOS if a.caso=="todas" else [a.caso]:
            e=RecepcionCom(ser,parsear,pausa_byte=a.pausa_byte_ms/1000);dest=a.salida/caso;dest.mkdir(parents=True,exist_ok=True)
            motivo="INCOMPLETA";error=None;pauso=False
            try:
                e.sincronizar(armar);e.escribir(armar("K",1,10,60))
                parametros=e.hasta(lambda t,c:t=="P")
                assert [parametros[n] for n in ("vt_ml","fr_x10","ie_x10","peep_x10","plim_x10","fio2_pct")]==[400,200,20,150,350,100],parametros
                marca=e.hasta(lambda t,c:t=="D" and c["texto"].startswith("com_test="))
                assert marca["texto"]=="com_test=1","Usar HEX con ENSAYO_COM_PROCESAMIENTO=1"
                if a.diag_usb:
                    try:
                        e.hasta(lambda t,c:t=="D" and c["texto"]=="usb_diag=1",5)
                        e.hasta(lambda t,c:t=="D" and c["texto"].startswith("U="),5)
                    except TimeoutError as ex:
                        raise RuntimeError("No llego usb_diag=1 y su instantanea inicial; recompilar el HEX con ENSAYO_DIAGNOSTICO_USB=1 y actualizar wokwi.toml") from ex
                assert any(r["tipo"]=="rx" and r["trama"]=="D" and r["campos"]["texto"]=="seq_fault=0" for r in e.rows)
                e.ultima_a_tiempo=time.monotonic()
                for k in range(2800):
                    if caso=="sin_ticks" and not pauso and k>=501 and e.ultimo_a is not None and e.ultimo_a>=500:
                        pausa={"tipo":"pausa_ticks","ultimo_a":e.ultimo_a,"ultimo_s":e.ultimo_s};e.rows.append(pausa)
                        c=e.hasta(lambda t,c:t=="L" and c["codigo"]=="COM_FALLA" and c["estado"]==1,15)
                        assert c["tick"]==pausa["ultimo_a"],"COM no aparecio con ticks detenidos"
                        pauso=True
                    time.sleep(.01)
                    paw,din=perfil(caso,k)
                    s=[round(cs["DP_CERO_PA"]*60),round(cs["PAW_CERO_MV"]+paw*44.129925),round(cg["PRES_CERO_MV"]+.81*4500),
                       round((100*(1+paw*98.0665/101325)-cs["O2_OFFSET"])/cs["O2_GANANCIA"]),din]
                    m={"tipo":"muestra","k":k,"s":s,"a":None,"a_recibida":False}
                    e.muestras[k]=m;e.rows.append(m)
                    e.escribir(armar("S",k,*s));respuesta=e.esperar_a(k,a.espera_a)
                    if respuesta:
                        m["a"]=[respuesta[n] for n in ("vo2","vaire","vinsp","piloto","buzzer")];m["a_recibida"]=True
                    else:
                        print(f"AVISO: plazo de A{k} vencido; respuesta registrada como desconocida",flush=True)
                        if a.perfil_comunicacion=="estricto":raise TimeoutError("Perfil estricto exige todas las A; "+e.contexto())
                        if len(e.vencidas)>140:raise RuntimeError("Mas del5% de los2800 plazos vencidos")
                if caso=="sin_ticks":assert pauso,"No se ejecuto pausa de ticks"
                e.escribir(armar("X",2799,"FIN"));e.hasta(lambda t,c:t=="H")
                motivo="FIN"
            except Exception as ex:
                error=ex
            finally:
                if error is not None and e.abierta:
                    try:
                        e.escribir(armar("X",e.ultimo_s if e.ultimo_s is not None else 0,"ABORTO"))
                        e.rows.append({"tipo":"limpieza","x_enviada":True})
                    except Exception as fallo_cierre:
                        e.rows.append({"tipo":"limpieza","x_enviada":False,"error":str(fallo_cierre)})
                e.rows.append(e.fin(motivo))
                cap=dest/"captura_com.jsonl";cap.write_text("\n".join(json.dumps(r) for r in e.rows)+"\n",encoding="utf-8")
                if a.diag_usb:
                    try:
                        du=analizar_usb(cap)
                        (dest/"diagnostico_usb.json").write_text(json.dumps(du,indent=2)+"\n",encoding="utf-8")
                        print("DIAGNOSTICO USB:",du["clasificacion"],flush=True)
                    except Exception as fallo_analisis:
                        (dest/"diagnostico_usb.json").write_text(json.dumps({"error_analisis":str(fallo_analisis)})+"\n",encoding="utf-8")
                (dest/"transporte_recibido.txt").write_bytes(e.raw);(dest/"transporte_enviado.txt").write_bytes(e.tx)
                (dest/"diagnostico_transporte.json").write_text(json.dumps({"ok":motivo=="FIN","error":str(error) if error else None,"contexto":e.contexto(),"fin":e.fin(motivo),"espera_a_ms":a.espera_a*1000,"pausa_byte_ms":a.pausa_byte_ms,"tcp_nodelay":tcp_nodelay},indent=2)+"\n",encoding="utf-8")
            if error:raise error
            r=verificar(cap,a.perfil_comunicacion);r.update(caso=caso,espera_a_ms=a.espera_a*1000,pausa_byte_ms=a.pausa_byte_ms,tcp_nodelay=tcp_nodelay)
            r.update(max_bytes_tick_verificados=e.max_bytes_tick,tramos_bytes_no_verificables=e.tramos_no_verificables,
                     ticks_orden_no_verificable_por_A_ausente=sorted(e.l_sin_a))
            if caso=="alarmas":
                al=[x["campos"]["estado"] for x in e.rows if x["tipo"]=="rx" and x["trama"]=="L" and x["campos"]["codigo"]=="ALIM_FALLA"]
                if al!=[1,0]:r["ok"]=False;r["errores"].append("Falta ALIM simultanea y su recuperacion")
            (dest/"verificacion_com.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
            resultados.append(r)
            print("COM",caso,"OK" if r["ok"] else "FALLO",r["comunicacion"],r["errores"],flush=True)
            if not r["ok"]:raise RuntimeError("Criterios COM o comunicacion incumplidos")
except Exception as error:
    resumen.write_text(json.dumps({"ok":False,"error":str(error),"caso_pendiente":caso if 'caso' in globals() else None,"casos_completados":resultados,"perfil_comunicacion":a.perfil_comunicacion},indent=2)+"\n",encoding="utf-8")
    raise
resumen.write_text(json.dumps({"ok":True,"firmware":"0.9.11-com","version_ensayo":"recepcion-5-usbdiag","diag_usb":a.diag_usb,"perfil_comunicacion":a.perfil_comunicacion,"casos":resultados,
                              "espera_a_ms":a.espera_a*1000,"pausa_byte_ms":a.pausa_byte_ms,"tcp_nodelay":tcp_nodelay,"tiempo_fisico_10ms_validado":False},indent=2)+"\n",encoding="utf-8")
print("OK: Wokwi COM_FALLA",a.caso,"perfil",a.perfil_comunicacion)
