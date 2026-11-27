"""Decodifica SDA/SCL y UART desde una captura corta, sin modificar el MCU."""
import argparse,json
from pathlib import Path
from verificar_uart_vcd import transiciones
from verificar_clinico_vcd import bytes_uart
from protocolo_procesamiento import Decodificador

def transacciones(scl,sda):
 cambios={}
 for nombre,lista in (('scl',scl),('sda',sda)):
  for t,v in lista:cambios.setdefault(t,{})[nombre]=v
 niveles={'scl':None,'sda':None};actual=None;bits=[];salida=[]
 def cerrar(t,motivo):
  nonlocal actual,bits
  if actual is not None:
   actual.update(fin_s=t,fin=motivo,bits_pendientes=len(bits));salida.append(actual)
  actual=None;bits=[]
 for t,vs in sorted(cambios.items()):
  antes=niveles.copy();niveles.update(vs);c,d=niveles['scl'],niveles['sda']
  if c==antes['scl']==1 and d!=antes['sda'] and None not in (d,antes['sda']):
   if d==0:
    cerrar(t,'RESTART');actual=dict(inicio_s=t,bytes=[],ack=[])
   else:cerrar(t,'STOP')
  elif antes['scl']==0 and c==1 and actual is not None and d is not None:
   bits.append(d)
   if len(bits)==9:
    actual['bytes'].append(sum(v<<(7-i) for i,v in enumerate(bits[:8])));actual['ack'].append(bits[8]==0);bits=[]
 cerrar(max(cambios,default=0),'FIN_CAPTURA')
 return salida

def crc8(datos):
 c=255
 for b in datos:
  c^=b
  for _ in range(8):c=((c<<1)^0x31 if c&128 else c<<1)&255
 return c

def diagnosticar(ruta):
 scl,fin=transiciones(ruta,'SCL');sda,_=transiciones(ruta,'SDA');tx=transacciones(scl,sda)
 bus=[]
 for x in tx:
  if not x['bytes']:continue
  a=x['bytes'][0];datos=x['bytes'][1:];ack=x['ack']
  fila=dict(t_ms=round(x['inicio_s']*1000,3),direccion=a>>1,lectura=bool(a&1),datos=datos,ack=ack,fin=x['fin'])
  if a==0x4b and len(datos)==9:
   fila['crc_correcto']=all(crc8(datos[j:j+2])==datos[j+2] for j in (0,3,6));fila['escala']=datos[6]*256+datos[7]
  bus.append(fila)
 comandos=[x for x in bus if x['direccion']==0x25 and not x['lectura'] and x['datos']==[0x36,0x15] and all(x['ack'])]
 lecturas=[x for x in bus if x['direccion']==0x25 and x['lectura']]
 buenas=[x for x in lecturas if x.get('crc_correcto') and x['escala']>0]
 nacks=sum(not x['ack'][0] for x in bus)
 causa='lecturas_CRC_validas' if buenas else ('comandos_sin_lectura_valida' if comandos else ('sin_ACK_SDP' if nacks else 'sin_comando_SDP_completo'))
 uart,fin=transiciones(ruta,'SOFT_TX');datos,_=bytes_uart(uart,fin);dec=Decodificador();tramas=[]
 for _,b in datos:tramas.extend(dec.recibir(bytes([b])))
 errores_twi=[t.campos['texto'] for t in tramas if t.tipo=='E' and t.campos['texto'].startswith('TWI_ERR=')]
 versiones=[t.campos['texto'].removeprefix('CLINICO_10MS').strip() for t in tramas if t.tipo=='E' and t.campos['texto'].startswith('CLINICO_10MS')]
 return dict(firmware=(versiones[0] or '0.12-clinico') if versiones else None,errores_twi_mcu=errores_twi,diagnostico_completo=True,clasificacion=causa,duracion_s=round(fin,4),comandos_3615=len(comandos),lecturas=len(lecturas),lecturas_crc_validas=len(buenas),direcciones_sin_ack=nacks,transacciones=len(bus),primeras_transacciones=bus[:12],eventos_mcu=[t.campos for t in tramas if t.tipo=='E'][:8],telemetria=sum(t.tipo=='T' for t in tramas))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('vcd',type=Path);p.add_argument('--salida',type=Path,required=True);a=p.parse_args()
 if a.salida.exists():p.error('Elegir una salida nueva para conservar la evidencia')
 try:r=diagnosticar(a.vcd)
 except Exception as e:r=dict(diagnostico_completo=False,error=str(e))
 a.salida.parent.mkdir(parents=True,exist_ok=True);a.salida.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({k:v for k,v in r.items() if k not in ('primeras_transacciones','eventos_mcu')},ensure_ascii=False));return 0 if r['diagnostico_completo'] else 1
if __name__=='__main__':raise SystemExit(main())
