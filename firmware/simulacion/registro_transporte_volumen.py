"""Registro acotado de los bytes reales del enlace; no reenvia ni altera tramas."""
from collections import deque
import json
from pathlib import Path
import time


class RegistroTransporte:
    def __init__(self,tr,reloj=time.perf_counter):
        self.tr=tr;self.reloj=reloj;self.inicio=reloj();self.registro=deque(maxlen=256)
        self.descripcion=getattr(tr,'descripcion','')+'; registro de ultimos256bloques'
        self.tx=self.rx=self.s_enviadas=0;self.ultima_s=None
        self.ultima_a=self.ultima_t=None;self.ultimo_tx=self.ultimo_rx=None
        self.parcial=b'';self.ultima_linea=None;self.rx_invalidas=0

    def escribir(self,b):
        self.tr.escribir(b)
        t=self.reloj();self.tx+=len(b);self.ultimo_tx=t
        self.registro.append(dict(dir='TX',pc_s=t-self.inicio,hex=b.hex().upper()))
        if b.startswith(b'$S,'):
            self.s_enviadas+=1
            self.ultima_s=int(b.split(b',',2)[1])

    def leer(self,espera):
        b=self.tr.leer(espera)
        if b:
            from banco_lib.protocolo import parsear,ErrorTrama
            t=self.reloj();self.rx+=len(b);self.ultimo_rx=t
            self.registro.append(dict(dir='RX',pc_s=t-self.inicio,hex=b.hex().upper()))
            partes=(self.parcial+b).split(b'\n');self.parcial=partes.pop()[-512:]
            for linea in partes:
                self.ultima_linea=linea[-256:].decode('ascii',errors='replace')
                try:tipo,c=parsear(linea.decode('ascii'))
                except (ErrorTrama,UnicodeError):self.rx_invalidas+=1;continue
                if tipo=='A':self.ultima_a=c['tick']
                elif tipo=='T':self.ultima_t=c['tick']
        return b

    def cerrar(self):return self.tr.cerrar()

    def guardar(self,salida,tick_esperado,completa):
        ahora=self.reloj()
        r=dict(completa=completa,bytes_tx=self.tx,bytes_rx=self.rx,
               s_enviadas=self.s_enviadas,ultima_s=self.ultima_s,
               ultima_a=self.ultima_a,ultima_t=self.ultima_t,tick_esperado=tick_esperado,
               ultima_linea=self.ultima_linea,parcial_rx_hex=self.parcial.hex().upper(),
               rx_invalidas=self.rx_invalidas,
               segundos_pc_desde_ultimo_rx=ahora-self.ultimo_rx if self.ultimo_rx else None,
               clasificacion='completa' if completa else 'causa_no_identificada',
               nota='TX registra llamadas al transporte, no confirma recepcion en MCU. Los bytes no prueban por si solos si Wokwi se pauso o el MCU dejo de responder.')
        salida=Path(salida)
        (salida/'diagnostico_transporte.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
        (salida/'ultimos_bytes_transporte.jsonl').write_text(
            ''.join(json.dumps(x)+'\n' for x in self.registro),encoding='utf-8')
        return r
