"""RFC2217 con lineas parciales, A por tick y contadores explicitos.
No reenvia S ni fabrica actuadores. Una A tardia no anula el plazo perdido.
"""
import socket,time
from collections import deque


def configurar_tcp(ser):
    """No agrupar escrituras pequenas del RFC2217 local de pySerial 3.5."""
    sock=getattr(ser,"_socket",None)
    if sock is None:return False
    sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
    return True


class RecepcionCom:
    def __init__(self,ser,parsear,reloj=time.monotonic,pausa_byte=0,dormir=time.sleep):
        self.ser,self.parsear,self.reloj=ser,parsear,reloj
        if not 0<=pausa_byte<=.01:raise ValueError("Pausa por byte fuera de rango")
        self.pausa_byte,self.dormir=pausa_byte,dormir
        self.raw=bytearray();self.tx=bytearray();self.rows=[];self.buffer=bytearray();self.lineas=deque()
        self.muestras={};self.recibidas=set();self.vencidas=set();self.tardias=set()
        self.invalidas=0;self.reinicios=0;self.ultimo_a=None;self.ultimo_s=None;self.ultimo_com=None
        self.ultima_a_tiempo=reloj()
        self.abierta=False;self.sincronizando=False
        self.l_sin_a=set();self.bytes_tramo=0;self.a_tramo=None;self.max_bytes_tick=0;self.tramos_no_verificables=0

    def escribir(self,b):
        self.tx.extend(b)
        t,c=self.parsear(b.decode("ascii"))
        registro={"tipo":"tx","trama":t,"campos":c,"inicio_host_s":self.reloj(),"bytes_planificados":len(b),"bytes_escritos":0,**({"fase":"sincronizacion"} if self.sincronizando else {})}
        self.rows.append(registro)
        if t=="S":self.ultimo_s=c["tick"]
        if t=="K":self.abierta=True
        if t=="X":self.abierta=False
        try:
            bloques=[bytes([x]) for x in b] if self.pausa_byte else [b]
            for i,bloque in enumerate(bloques):
                if i and self.pausa_byte:self.dormir(self.pausa_byte)
                n=self.ser.write(bloque)
                if isinstance(n,int) and n>0:registro["bytes_escritos"]+=n
                if n!=len(bloque):raise IOError(f"Escritura incompleta: {registro['bytes_escritos']}/{len(b)} bytes de {t}")
        finally:
            registro["fin_host_s"]=self.reloj()

    def leer_trama(self):
        if not self.lineas:
            b=self.ser.readline()
            if not b:return None
            self.raw.extend(b);self.buffer.extend(b)
            while b"\n" in self.buffer:
                l,_,resto=self.buffer.partition(b"\n");self.buffer=bytearray(resto);self.lineas.append(l+b"\n")
            if len(self.buffer)>64:
                self.invalidas+=1;raise ValueError("Linea incompleta supera64 bytes")
            if not self.lineas:return None
        l=self.lineas.popleft()
        try:
            if len(l)>64:raise ValueError("Linea supera64 bytes")
            t,c=self.parsear(l.decode("ascii"))
        except Exception:
            self.invalidas+=1;raise
        self.rows.append({"tipo":"rx","trama":t,"campos":c,"host_s":self.reloj(),**({"fase":"sincronizacion"} if self.sincronizando else {})})
        if t=="H":
            if c["fw"]!="0.9.11-com":raise ValueError("HEX inesperado: "+str(c))
            if self.abierta and self.ultimo_s is not None:self.reinicios+=1;raise RuntimeError("Reinicio durante el ensayo")
        if t=="E" and c["codigo"] in ("TRAMA_INVALIDA","WATCHDOG"):
            if c["codigo"]=="TRAMA_INVALIDA":self.invalidas+=1
            else:self.reinicios+=1
            raise RuntimeError("Evento del firmware: "+str(c))
        if t=="D" and c["texto"].startswith("C="):self.ultimo_com=c
        # Las respuestas anteriores a X/H pertenecen a la sesion abandonada.
        # Se conservan con fase explicita, sin contarlas como respuestas nuevas.
        if self.sincronizando:return t,c
        if t=="L" and c["tick"] not in self.recibidas:self.l_sin_a.add(c["tick"])
        if t=="A":
            k=c["tick"]
            if self.ultimo_s is None or k not in self.muestras or not 0<=k<=self.ultimo_s:raise RuntimeError("A de un tick no enviado: "+str(c))
            if k in self.recibidas:raise RuntimeError("A duplicada: "+str(c))
            if k in self.l_sin_a:raise RuntimeError("L recibida antes de A del mismo tick: "+str(c))
            if self.a_tramo is not None:
                if k==self.a_tramo+1:
                    self.max_bytes_tick=max(self.max_bytes_tick,self.bytes_tramo)
                    if self.bytes_tramo>250:raise RuntimeError("Mas de250 bytes entre A consecutivas")
                else:self.tramos_no_verificables+=1
            self.a_tramo=k;self.bytes_tramo=0
            self.recibidas.add(k);self.ultimo_a=k;self.ultima_a_tiempo=self.reloj()
            if k in self.vencidas:
                self.tardias.add(k)
                if k in self.muestras:self.muestras[k]["a_tardia"]=[c[n] for n in ("vo2","vaire","vinsp","piloto","buzzer")]
        self.bytes_tramo+=len(l)
        return t,c

    def sincronizar(self,armar,seg=20):
        """Cierra una sesion anterior antes de esperar H y abrir la nueva."""
        if self.muestras or self.abierta:raise RuntimeError("Sincronizar solo antes de comenzar un caso")
        self.sincronizando=True
        try:
            self.escribir(armar("X",0,"RESYNC"))
            h=self.hasta(lambda t,c:t=="H",seg)
        finally:
            self.sincronizando=False
        self.bytes_tramo=0
        self.rows.append({"tipo":"sincronizacion","estado":"H recibida tras X","presentacion":h})
        return h

    def hasta(self,cond,seg=10):
        fin=self.reloj()+seg
        while self.reloj()<fin:
            x=self.leer_trama()
            if x and cond(*x):return x[1]
        raise TimeoutError("Sin trama esperada; "+self.contexto())

    def esperar_a(self,k,seg):
        inicio=self.reloj();fin=inicio+seg
        while self.reloj()<fin:
            x=self.leer_trama()
            if x and x[0]=="A" and x[1]["tick"]==k:
                self.muestras[k]["espera_host_ms"]=(self.reloj()-inicio)*1000
                if self.reloj()>fin:
                    self.vencidas.add(k);self.tardias.add(k)
                    self.muestras[k]["a_tardia"]=[x[1][n] for n in ("vo2","vaire","vinsp","piloto","buzzer")]
                    return None
                return x[1]
        self.vencidas.add(k)
        self.muestras[k]["espera_host_ms"]=(self.reloj()-inicio)*1000
        if self.reloj()-self.ultima_a_tiempo>=2:raise TimeoutError("Sin ninguna A durante2s; "+self.contexto())
        return None

    def contexto(self):return f"S={self.ultimo_s}, ultima A={self.ultimo_a}, ultimo diagnostico COM={self.ultimo_com}"

    def fin(self,motivo):
        return {"tipo":"fin","motivo":motivo,"ticks":len(self.muestras),"plazos_vencidos":len(self.vencidas),
                "a_atrasadas":len(self.tardias),"tramas_invalidas":self.invalidas,"reinicios":self.reinicios}
