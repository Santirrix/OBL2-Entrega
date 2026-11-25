"""Verifica E/S autonomas desde VCD de Wokwi; no emplea reloj de la PC."""
import argparse,json
from statistics import median
from bisect import bisect_right
from pathlib import Path
from verificar_uart_vcd import transiciones
from protocolo_procesamiento import Decodificador

def bytes_uart(cambios,fin,baud=38400):
 tiempos=[t for t,_ in cambios];valores=[v for _,v in cambios];bit=1/baud;limite=0;prev=None;datos=[];cola=False
 def nivel(t):
  i=bisect_right(tiempos,t)-1;return valores[i] if i>=0 else None
 for t,v in cambios:
  start=prev==1 and v==0;prev=v
  if not start or t<limite:continue
  if t+9.5*bit>fin:cola=True;break
  if nivel(t+.5*bit)!=0 or nivel(t+9.5*bit)!=1:raise ValueError(f'Encuadre UART en {t:.6f}s')
  bits=[nivel(t+(1.5+i)*bit) for i in range(8)]
  if None in bits:raise ValueError('Nivel UART indeterminado')
  datos.append((t,sum(v<<i for i,v in enumerate(bits))));limite=t+9.75*bit
 return datos,cola

def verificar(ruta):
 cambios,fin=transiciones(ruta,'SOFT_TX');raw,cola=bytes_uart(cambios,fin);dec=Decodificador();tramas=[]
 for instante,b in raw:
  for trama in dec.recibir(bytes([b])):tramas.append((instante,trama))
 errores=[]
 def exigir(cond,texto):
  if not cond:errores.append(texto)
 exigir(dec.invalidas==0,'CRC/encuadre de tramas UART');exigir(fin>=20,'Capturar al menos20s de reloj simulado')
 tele=[(t,f.campos) for t,f in tramas if f.tipo=='T'];ev=[f.campos for _,f in tramas if f.tipo=='E'];alarmas=[f.campos for _,f in tramas if f.tipo=='L'];snap=[f.campos for _,f in tramas if f.tipo=='S']
 exigir(bool(tele) and tele[-1][1]['tick']>=1900,'Telemetria hasta tick1900')
 exigir(any('CLINICO_10MS' in e['texto'] for e in ev),'Evento de arranque autonomo')
 exigir(not any('TICK_10MS' in e['texto'] or 'UART_TX_SAT' in e['texto'] for e in ev),'Fallo de tiempo o cola de transmision')
 exigir(not any(s['equipo']&(64|128) for s in snap),'Bit de fallo temporal/historia incompleta')
 exigir(len(snap)>=30,'Heartbeat/snapshots insuficientes')
 exigir(not any(l['codigo']=='COM_FALLA' and l['estado'] for l in alarmas),'Enlace del peer interrumpido')
 ticks=[c['tick'] for _,c in tele];exigir(ticks==sorted(set(ticks)) and all(k%4==0 for k in ticks),'Ticks T fuera de orden o duplicados')
 # Medir25Hz en ventanas que excluyen el cero y el fallo SDP programado.
 demoras=[]
 for (t0,c0),(t1,c1) in zip(tele,tele[1:]):
  if 200<c0['tick']<1000 or 1400<c0['tick']<1850:
   exigir(c1['tick']-c0['tick']==4,'Hueco T fuera del fallo inyectado');demoras.append(t1-t0)
 exigir(bool(demoras) and .038<=median(demoras)<=.042,'Mediana T distinta de40ms en reloj Wokwi')
 exigir(sum(f.tipo=='R' for _,f in tramas)>=4,'Resumenes R insuficientes')
 canales={}
 for nombre in ('O2','AIRE','INSP','BUZZER','HOLD','FALLO_SDP'):
  canales[nombre]=transiciones(ruta,nombre)[0]
 def nivel(nombre,t):
  cambios=canales[nombre];i=bisect_right([x[0] for x in cambios],t)-1;return cambios[i][1] if i>=0 else None
 relevantes=sorted({t for n in ('O2','AIRE') for t,_ in canales[n] if t>.1})
 exigir(not any(nivel('O2',t)==nivel('AIRE',t)==1 for t in relevantes),'Aire y O2 abiertos simultaneamente')
 exigir(any(v==1 for t,v in canales['INSP'] if t>1),'No se observaron aperturas inspiratorias')
 exigir(all(v==1 for t,v in canales['HOLD'] if t>.1),'Retencion D13 liberada sin orden')
 altos=[t for t,v in canales['FALLO_SDP'] if v==1];bajos=[t for t,v in canales['FALLO_SDP'] if v==0 and t>11]
 exigir(bool(altos) and bool(bajos),'No esta la falla SDP12-12.5s del fixture')
 if altos and bajos:
  inicio=altos[0];finFallo=bajos[0]
  for i in range(20):
   t=inicio+.035+i*.02
   exigir(all(nivel(n,t)==0 for n in ('O2','AIRE','INSP')) and nivel('BUZZER',t)==1,'CRC SDP: salidas no seguras')
  exigir(any(t>finFallo+.3 for t,_ in tele),'No recupero telemetria tras SDP')
 exigir(any(e['codigo']=='SENSOR_FALLA' for e in ev),'Falta evento SENSOR_FALLA')
 alim=[l for l in alarmas if l['codigo']=='ALIM_FALLA'];exigir(len(alim)==2 and [l['estado'] for l in alim]==[1,0],'ALIM_FALLA: activacion y resolucion')
 if len(alim)==2:exigir(380<=alim[0]['tick']<=410 and 580<=alim[1]['tick']<=610,'D2: persistencia de1s')
 exigir(any('VBAT_MV' in e['texto'] for e in ev),'No se midio bateria A3')
 version=next((e['texto'].removeprefix('CLINICO_10MS').strip() for e in ev if e['texto'].startswith('CLINICO_10MS ')),'0.12-clinico')
 return dict(ok=not errores,firmware=version,origen='AVR simulado Wokwi',duracion_vcd_s=round(fin,4),telemetria=len(tele),snapshots=len(snap),resumenes=sum(f.tipo=='R' for _,f in tramas),alarmas=alarmas,eventos=ev,intervalo_T_ms=dict(min=round(min(demoras)*1000,3),mediana=round(median(demoras)*1000,3),max=round(max(demoras)*1000,3)) if demoras else None,byte_final_incompleto=cola,trama_final_incompleta=bool(dec.buffer),validacion_temporal_oficial=False,errores=errores)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('vcd',type=Path);p.add_argument('--salida',type=Path,required=True);a=p.parse_args()
 if a.salida.exists():p.error('Salida existente: elegir otro nombre para conservar evidencia')
 try:r=verificar(a.vcd)
 except Exception as e:r=dict(ok=False,errores=[str(e)])
 a.salida.parent.mkdir(parents=True,exist_ok=True);a.salida.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
 print('APROBADO' if r['ok'] else 'INCOMPLETA',json.dumps({k:v for k,v in r.items() if k not in ('eventos','alarmas')},ensure_ascii=False));return 0 if r['ok'] else 1
if __name__=='__main__':raise SystemExit(main())
