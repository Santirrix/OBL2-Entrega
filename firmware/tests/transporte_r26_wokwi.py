"""Recepcion por lineas completas: conserva parciales RFC2217 y exige cada A."""
import time


class SerieR26:
    def __init__(self,ser,parsear,firmware_esperado='0.10.3-r26',reloj=time.monotonic,pausa=time.sleep):
        self.ser=ser;self.parsear=parsear;self.firmware_esperado=firmware_esperado;self.buffer=bytearray();self.raw=bytearray()
        self.enviados=bytearray();self.reloj=reloj;self.pausa=pausa;self.fase='inicio';self.ultima=None
        self.tramas=[];self.ruido_reinicio=[]
    def escribir(self,frame,lento=False):
        bloques=(bytes([b]) for b in frame) if lento else (frame,)
        for bloque in bloques:
            n=self.ser.write(bloque)
            if n!=len(bloque):raise OSError('Escritura serie incompleta: '+str(n)+'/'+str(len(bloque)))
            self.enviados.extend(bloque)
            if lento:self.pausa(.002)
    def esperar(self,predicado,segundos=20,ruido_reinicio=False):
        fin=self.reloj()+segundos
        while self.reloj()<fin:
            if b'\n' not in self.buffer:
                b=self.ser.read(4096)
                if b:self.buffer.extend(b)
                continue
            linea,_,resto=self.buffer.partition(b'\n');self.buffer=bytearray(resto)
            self.raw.extend(linea+b'\n')
            if not linea:continue
            original=linea;prefijo=b''
            if ruido_reinicio and not linea.startswith(b'$'):
                inicio=linea.find(b'$')
                if inicio>0 and all(b>=0x80 for b in linea[:inicio]):
                    prefijo=linea[:inicio];linea=linea[inicio:]
            t,c=self.parsear(linea.decode('ascii').rstrip('\r'))
            if prefijo and t!='H':raise ValueError('Ruido de reinicio solo puede preceder una H valida')
            self.ultima=(t,c)
            if t=='H' and c['fw']!=self.firmware_esperado:raise ValueError('HEX equivocado: '+str(c))
            if prefijo:
                self.ruido_reinicio.append(dict(fase=self.fase,hex=prefijo.hex().upper(),
                    offset_rx=len(self.raw)-len(original)-1,trama='H'))
            self.tramas.append((t,c))
            if predicado(t,c):return t,c
        raise TimeoutError('Sin respuesta esperada; fase='+self.fase+'; ultima='+str(self.ultima)+
                           '; bytes TX='+str(len(self.enviados))+'; evidencia conservada')
    def ejecutar(self,entrada,parametros_esperados=None):
        inicio=len(self.raw)
        self.fase='presentacion H'
        self.esperar(lambda t,c:t=='H')
        for frame in entrada.splitlines(keepends=True):
            t,c=self.parsear(frame.decode('ascii'))
            self.fase=t+' tick='+str(c.get('tick','-'))
            if t=='K':
                # Dejar terminar H y espaciar SOLO K. No reintentar muestras ni
                # ocultar rechazos: una A ausente sigue siendo fallo del ensayo.
                self.fase='K enviada; esperando P'
                self.pausa(.05);self.escribir(frame,lento=True)
            else:self.escribir(frame)
            if t=='K':
                _,p=self.esperar(lambda t,c:t=='P')
                if parametros_esperados and [p[n] for n in ('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')]!=parametros_esperados:
                    raise ValueError('Perfil incorrecto: seleccionar normal o fio2, exportar HEX nuevo y reiniciar Wokwi')
            elif t=='S':
                tipo,a=self.esperar(lambda t,c:t in ('A','H'))
                if tipo!='A' or a['tick']!=c['tick']:raise ValueError('A omitida o reinicio: '+str(a))
            elif t=='X':
                self.fase='X enviada; esperando H';self.esperar(lambda t,c:t=='H')
        return bytes(self.raw[inicio:])
