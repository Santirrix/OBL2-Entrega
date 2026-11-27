"""Contrato UART3: referencia para el carril procesamiento, sin dependencias externas."""
from dataclasses import dataclass
import time

VERSION=3
BAUDIOS=38400
ALARMAS=('PAW_ALTA','PAW_BAJA','PEEP_BAJA','APNEA','VT_ALTO','VT_BAJO',
         'FIO2_ALTA','FIO2_BAJA','GAS_FALLA','ALIM_FALLA','COM_FALLA')
PARAMETROS=('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')

def crc16(datos):
    c=0xffff
    for b in datos:
        c^=b<<8
        for _ in range(8):c=((c<<1)^0x1021 if c&0x8000 else c<<1)&0xffff
    return c

def armar(tipo,*campos):
    import struct
    h=b'\xa6\x03'+tipo.encode('ascii')
    if tipo in ('B','Q','F'):h+=struct.pack('<IH',*campos)
    elif tipo=='C':h+=struct.pack('<IH6H',*campos)
    elif tipo in ('S','K','N'):
        seq,rev,*v=campos
        h+=struct.pack('<IIH6HB',seq,rev,v[6],*v[:6],v[7])
    elif tipo=='D':
        body=campos[0].encode('ascii') if isinstance(campos[0],str) else campos[0]
        if len(body)>63:raise ValueError('Cuerpo mayor que63 bytes')
        h+=bytes([len(body)])+body
    else:raise ValueError('Tipo desconocido')
    return h+struct.pack('<H',crc16(h))

@dataclass(frozen=True)
class Trama:
    tipo:str
    campos:dict
    cuerpo:bytes
    crc:int

def _parsear_ascii(raw):
    raw=raw.rstrip(b'\n')
    if not raw.startswith(b'$') or len(raw)>70:raise ValueError('Marco UART invalido')
    body,sep,cc=raw[1:].partition(b'*')
    if not sep or len(cc)!=4 or any(c not in b'0123456789ABCDEFabcdef' for c in cc):raise ValueError('CRC ausente/invalido')
    crc=int(cc,16)
    if crc16(body)!=crc:raise ValueError('CRC incorrecto')
    v=body.decode('ascii').split(',');t=v.pop(0)
    def numeros(nombres):
        if len(v)!=len(nombres):raise ValueError('Cantidad de campos incorrecta')
        return {k:(None if x=='' else int(x)) for k,x in zip(nombres,v)}
    if t in ('S','K','N'):c=numeros(('id','revision',*PARAMETROS,'alarmas','equipo'))
    elif t=='T':
        if len(v)!=5 or v[-1] not in ('I','P','E'):raise ValueError('Fase invalida')
        fase=v.pop();c=numeros(('tick','paw_x10','flujo_x10','volumen_ml'));c['fase']=fase
    elif t=='R':c=numeros(('tick','pico_x10','meseta_x10','peep_x10','vti_ml','vte_ml','fr_x10','fio2_pct'))
    elif t=='P':c=numeros(('tick',*PARAMETROS))
    elif t=='L':
        if len(v)!=6 or v[1] not in ALARMAS or v[2] not in ('A','M') or v[3] not in ('0','1'):raise ValueError('Alarma invalida')
        c=dict(tick=int(v[0]),codigo=v[1],prioridad=v[2],estado=int(v[3]),
               valor=None if v[4]=='' else int(v[4]),limite=None if v[5]=='' else int(v[5]))
    elif t=='E':
        if len(v)<3:raise ValueError('Evento invalido')
        c=dict(tick=int(v[0]),codigo=v[1],texto=','.join(v[2:]))
    elif t in ('B','Q','F'):c=numeros(('id','eco_crc'))
    elif t=='C':c=numeros(('id','eco_crc',*PARAMETROS))
    else:raise ValueError('Tipo UART desconocido: '+t)
    return Trama(t,c,body,crc)

def parsear(raw):
    import struct
    if raw[:2]!=b'\xa6\x03' or len(raw)<5 or crc16(raw[:-2])!=int.from_bytes(raw[-2:],'little'):
        raise ValueError('Marco/CRC UART3 invalido')
    t=chr(raw[2]);n={'S':28,'K':28,'N':28,'B':11,'Q':11,'F':11,'C':23}.get(t)
    if t=='D':n=raw[3]+6
    if n!=len(raw) or n>69:raise ValueError('Longitud UART invalida')
    crc=int.from_bytes(raw[-2:],'little')
    if t=='D':
        body=raw[4:-2]
        return _parsear_ascii(b'$'+body+f'*{crc16(body):04X}'.encode())
    if t in ('S','K','N'):
        seq,rev,mask,*v=struct.unpack('<IIH6HB',raw[3:-2])
        c=dict(id=seq,revision=rev,alarmas=mask,equipo=v[-1],**dict(zip(PARAMETROS,v[:6])))
        if mask&~0x7ff:raise ValueError('Mascara de alarmas invalida')
    elif t in ('B','Q','F'):c=dict(zip(('id','eco_crc'),struct.unpack('<IH',raw[3:-2])))
    elif t=='C':c=dict(zip(('id','eco_crc',*PARAMETROS),struct.unpack('<IH6H',raw[3:-2])))
    else:raise ValueError('Tipo desconocido')
    return Trama(t,c,raw[:-2],crc)

class Decodificador:
    def __init__(self):self.buffer=bytearray();self.invalidas=0;self.ruido=0
    def recibir(self,datos):
        self.buffer.extend(datos);r=[]
        while len(self.buffer)>=3:
            if self.buffer[:2]!=b'\xa6\x03':self.ruido+=1;del self.buffer[0];continue
            t=chr(self.buffer[2]);n={'S':28,'K':28,'N':28,'B':11,'Q':11,'F':11,'C':23}.get(t)
            if t=='D':
                if len(self.buffer)<4:break
                n=self.buffer[3]+6
            if not n or n>69:self.invalidas+=1;del self.buffer[0];continue
            if len(self.buffer)<n:break
            try:r.append(parsear(bytes(self.buffer[:n])))
            except ValueError:self.invalidas+=1;del self.buffer[0];continue
            del self.buffer[:n]
        return r

def hash_cuerpo(h,body):
    for b in body+b'\n':h=((h*33)^b)&0x7fffffff
    return h

class Cliente:
    """Estado de referencia. El llamador escribe las respuestas y registra TODAS las tramas.

    Una orden pendiente tiene plazo3s; timeout significa resultado desconocido,
    nunca rechazo ni autorizacion para aplicar otra configuracion a ciegas.
    """
    def __init__(self,reloj=time.monotonic):
        self.reloj=reloj;self.snapshot=None;self.recibido=0;self.parametros=None
        self.alarmas={};self.pendiente=None;self.confirmacion=None;self.historia_incompleta=False;self.ultimo_id_orden=None
    def observar(self,raw):
        t=parsear(raw);c=t.campos
        if t.tipo in ('S','K','N'):
            self.parametros={k:c[k] for k in PARAMETROS}
            self.alarmas={k:bool(c['alarmas']&(1<<i)) for i,k in enumerate(ALARMAS)}
            self.historia_incompleta|=bool(c['equipo']&128)
        if t.tipo=='S':
            self.snapshot=t;self.recibido=self.reloj()
            return armar('B',c['id'],t.crc)
        if t.tipo=='L':self.alarmas[c['codigo']]=bool(c['estado'])
        if t.tipo in ('K','N') and self.pendiente and c['id']==self.pendiente['id']:
            if t.tipo=='K' and [c[k] for k in PARAMETROS]!=self.pendiente['valores']:
                raise ValueError('ACK no coincide con los valores solicitados: resincronizar')
            self.confirmacion=t;self.pendiente=None
        return None
    def cambiar(self,valores,confirmar_presion_alta=False):
        if self.pendiente:raise ValueError('Hay una orden pendiente')
        if not self.snapshot or self.reloj()-self.recibido>=.4:raise ValueError('Esperar snapshot reciente')
        if self.ultimo_id_orden==self.snapshot.campos['id']:raise ValueError('Esperar siguiente snapshot antes de otra orden')
        if self.snapshot.campos['equipo']&0xf9:raise ValueError('Equipo inhibido o historia incompleta')
        if len(valores)!=6:raise ValueError('Se requieren seis parametros')
        for k,x,(lo,hi,paso) in zip(PARAMETROS,valores,((100,600,10),(60,300,10),(10,30,5),(50,200,10),(150,700,10),(21,100,1))):
            if not isinstance(x,int) or not lo<=x<=hi or x%paso:raise ValueError('Valor o paso invalido: '+k)
        if valores[4]>350 and self.parametros['plim_x10']!=valores[4] and not confirmar_presion_alta:
            raise ValueError('Procesamiento debe confirmar explicitamente Plim mayor que35cmH2O')
        raw=armar('C',self.snapshot.campos['id'],self.snapshot.crc,*valores)
        self.ultimo_id_orden=self.snapshot.campos['id']
        self.pendiente=dict(id=self.snapshot.campos['id'],frame=raw,inicio=self.reloj(),valores=list(valores));return raw
    def reintentar(self):
        if not self.pendiente:raise ValueError('No hay orden pendiente')
        if self.reloj()-self.pendiente['inicio']>=3:raise TimeoutError('Confirmacion desconocida: resincronizar y revisar estado aplicado')
        return self.pendiente['frame']
    def apagado(self,tipo):
        if tipo not in ('Q','F') or not self.snapshot or self.reloj()-self.recibido>=.4:raise ValueError('Esperar estado reciente')
        flags=self.snapshot.campos['equipo']
        if not flags&8 or (tipo=='F' and not flags&16):raise ValueError('Secuencia de apagado incorrecta')
        return armar(tipo,self.snapshot.campos['id'],self.snapshot.crc)
