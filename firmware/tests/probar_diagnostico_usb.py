"""Diagnosticos del sketch real: linea parcial, rechazada y muestra omitida."""
import argparse,binascii,json,queue,re,subprocess,sys,threading
from pathlib import Path

patron=re.compile(r'U=([0-9A-F]{8}) N=([0-9A-F]{4}) V=([0-9A-F]{4}) E=([0-9A-F]{4}) X=([0-9A-F]{4}) P=(\d+)')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True);p.add_argument('--firmware',type=Path,required=True);p.add_argument('--salida',type=Path,required=True)
    a=p.parse_args();sys.path.insert(0,str(a.repo.resolve()/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.protocolo import armar,parsear
    class Host:
        def __init__(self):
            self.p=subprocess.Popen([str(a.firmware.resolve())],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            self.q=queue.Queue();self.rows=[]
            threading.Thread(target=self.leer,daemon=True).start()
        def leer(self):
            for l in iter(self.p.stdout.readline,b''):self.q.put(l)
        def escribir(self,b):self.p.stdin.write(b);self.p.stdin.flush()
        def hasta(self,cond):
            while True:
                b=self.q.get(timeout=3);assert len(b)<=64,b
                t,c=parsear(b.decode());self.rows.append((t,c))
                if cond(t,c):return c
        def iniciar(self):
            self.hasta(lambda t,c:t=='H');self.escribir(armar('K',1,10,60))
            self.hasta(lambda t,c:t=='D' and c['texto']=='usb_diag=1')
            return self.estado()
        def estado(self):
            c=self.hasta(lambda t,c:t=='D' and c['texto'].startswith('U='));m=patron.fullmatch(c['texto']);assert m,c
            v=m.groups();return dict(zip(('bytes','lineas','validas','rechazadas','crc','parcial'),[int(x,16) for x in v[:5]]+[int(v[5])]))
        def tiempo(self,t):self.escribir(f'@T,{t}\n'.encode());return self.estado()
        def cerrar(self):
            self.p.stdin.close();self.p.wait(timeout=3)
    def s(k):return armar('S',k,-17,865,3838,50374,1)
    h=Host();resultados=[]
    try:
        base=h.iniciar();assert base['lineas']==1 and base['validas']==0
        h.escribir(s(0));h.hasta(lambda t,c:t=='A' and c['tick']==0)
        r=h.tiempo(800);assert r['lineas']==2 and r['validas']==1 and r['rechazadas']==0,r
        assert r['crc']==binascii.crc_hqx(s(0)[:-1],0xffff)
        prefijo=b'$S,1,123';h.escribir(b'@B,'+prefijo.hex().encode()+b'\n')
        r=h.tiempo(1100);assert r['parcial']==len(prefijo) and r['lineas']==2 and r['validas']==1,r
        resultados.append('entrada parcial visible sin A')
        h.escribir(b'@B,0a\n');r=h.tiempo(1400)
        assert r['parcial']==0 and r['lineas']==3 and r['validas']==1 and r['rechazadas']==1,r
        assert not any(t=='E' and c['codigo']=='TRAMA_INVALIDA' for t,c in h.rows)
        assert r['crc']==binascii.crc_hqx(prefijo,0xffff)
        resultados.append('rechazo visible antes del evento E pendiente')
        h.escribir(s(2));h.hasta(lambda t,c:t=='A' and c['tick']==2)
        r=h.tiempo(1700);assert r['validas']==2 and r['lineas']==4 and r['rechazadas']==1,r
        assert any(t=='E' and c['codigo']=='TRAMA_INVALIDA' for t,c in h.rows)
        assert r['bytes']==base['bytes']+len(s(0))+len(prefijo)+1+len(s(2)),r
        resultados.append('recuperacion y conteo exacto de bytes')
    finally:h.cerrar()
    h=Host()
    try:
        base=h.iniciar();h.escribir(s(0));h.hasta(lambda t,c:t=='A' and c['tick']==0)
        r=h.tiempo(800)
        assert r['bytes']==base['bytes']+len(s(0)) and r['validas']==1 and r['rechazadas']==0
        resultados.append('ausencia total de una muestra distinguible de rechazo')
    finally:h.cerrar()
    # Longitud maxima tambien para el tick y los contadores extremos.
    worst=armar('D',4294967295,'U=FFFFFFFF N=FFFF V=FFFF E=FFFF X=FFFF P=255')
    assert len(worst)<=64,len(worst)
    resultados.append('trama de diagnostico maxima <=64bytes')
    a.salida.parent.mkdir(parents=True,exist_ok=True)
    a.salida.write_text(json.dumps({'ok':True,'entorno':'sketch C++ real con puerto/reloj simulados','pruebas':resultados,'max_bytes_linea':len(worst)},indent=2)+'\n')
    print('OK: diagnostico USB del sketch, parcial/rechazo/omision/recuperacion y limites de trama')

if __name__=='__main__':main()
