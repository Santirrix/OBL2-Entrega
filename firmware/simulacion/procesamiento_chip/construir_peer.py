"""Construye el peer WASM de Wokwi sin compilador externo.

Emisor binario WebAssembly 1.0, solo i32 y memoria lineal. ABI de chips Wokwi:
https://docs.wokwi.com/chips-api/uart y /time. No ejecuta firmware del Uno.
El modulo resultante se prueba con WebAssembly de Node en test_peer.mjs.
"""
from pathlib import Path


def u(n):
    r=[]
    while n>=128:r.append((n&127)|128);n>>=7
    return bytes(r+[n])


def si(n):
    r=[]
    while True:
        b=n&127;n>>=7
        fin=(n==0 and b<64) or (n==-1 and b>=64)
        r.append(b if fin else b|128)
        if fin:return bytes(r)


def cat(*xs):return b"".join(xs)
def op(n,*xs):return cat(*xs,bytes([n]))
def k(n):return b"\x41"+si(n)
def get(n):return b"\x20"+u(n)
def put(n,x):return x+b"\x21"+u(n)
def glob(n):return b"\x23"+u(n)
def setg(n,x):return x+b"\x24"+u(n)
def call(n,*xs):return cat(*xs,b"\x10"+u(n))
def add(a,b):return op(0x6a,a,b)
def eq(a,b):return op(0x46,a,b)
def ne(a,b):return op(0x47,a,b)
def lt(a,b):return op(0x49,a,b)
def gt(a,b):return op(0x4b,a,b)
def bor(a,b):return op(0x72,a,b)
def band(a,b):return op(0x71,a,b)
def xor(a,b):return op(0x73,a,b)
def shl(a,b):return op(0x74,a,b)
def load(p,width=4):return p+bytes([{1:0x2d,2:0x2f,4:0x28}[width],{1:0,2:1,4:2}[width],0])
def store(p,x,width=4):return cat(p,x,bytes([{1:0x3a,2:0x3b,4:0x36}[width],{1:0,2:1,4:2}[width],0]))
def iff(cond,yes,no=b""):return cat(cond,b"\x04\x40",yes,(b"\x05"+no) if no else b"",b"\x0b")
def reject(cond):return iff(cond,b"\x0f")
def repeat(local,n,body):
    return cat(put(local,k(0)),b"\x02\x40\x03\x40",op(0x45,lt(get(local),n)),b"\x0d\x01",body,
               put(local,add(get(local),k(1))),b"\x0c\x00\x0b\x0b")



def sub(a,b):return op(0x6b,a,b)
def mul(a,b):return op(0x6c,a,b)
def rem(a,b):return op(0x70,a,b)
def shr(a,b):return op(0x76,a,b)
def addr(base,i):return add(k(base),mul(i,k(4)))
def copiar(dst,src,n,local):return repeat(local,k(n),store(add(k(dst),get(local)),load(add(k(src),get(local)),1),1))
def incg(i):return setg(i,add(glob(i),k(1)))
def error(c):return iff(c,cat(incg(8),b"\x0f"))
def construir(ensayo=False):
    types=[([0x7f,0x7f],[0x7f]),([0x7f],[0x7f]),([0x7f,0x7f,0x7f],[0x7f]),
           ([0x7f,0x7f,0x7f],[]),([0x7f,0x7f],[]),([0x7f],[]),([],[]),([],[0x7f])]
    imports=[("pinInit",0),("pinRead",1),("uartInit",1),("uartWrite",2),("timerInit",1),("timerStart",3)]
    crc=cat(put(3,k(65535)),repeat(2,get(1),cat(
        put(3,xor(get(3),shl(load(add(get(0),get(2)),1),k(8)))),
        repeat(4,k(8),iff(band(get(3),k(32768)),put(3,band(xor(shl(get(3),k(1)),k(0x1021)),k(65535))),put(3,band(shl(get(3),k(1)),k(65535))))))),get(3))
    # globals uart,timer,rxpos,esperados,HBpendiente,etapa,nS,ultimoSeqC,errores,timerN,reporte,ensayo.
    rx=cat(iff(band(eq(glob(2),k(0)),ne(get(1),k(166))),b"\x0f"),
        store(add(k(256),glob(2)),get(1),1),incg(2),
        iff(eq(glob(2),k(2)),cat(iff(ne(get(1),k(3)),setg(2,k(0))),b"\x0f")),
        iff(lt(glob(2),k(4)),b"\x0f"),
        iff(eq(glob(2),k(4)),cat(setg(3,k(28)),iff(eq(load(k(258),1),k(68)),setg(3,add(get(1),k(6)))),iff(gt(glob(3),k(69)),cat(setg(2,k(0)),incg(8),b"\x0f")))),
        iff(lt(glob(2),glob(3)),b"\x0f"),setg(2,k(0)),
        error(ne(call(6,k(256),sub(glob(3),k(2))),load(sub(add(k(256),glob(3)),k(2)),2))),
        put(2,load(k(258),1)),put(3,k(8)),
        iff(eq(get(2),k(68)),cat(iff(glob(14),b"\x0f"),put(2,load(k(260),1)),repeat(4,k(5),iff(eq(get(2),load(add(k(900),get(4)),1)),put(3,get(4)))),
            error(eq(get(3),k(8))),store(addr(640,get(3)),add(load(addr(640,get(3))),k(1))),put(5,load(addr(672,get(3)))),
            repeat(4,load(k(259),1),put(5,band(xor(mul(get(5),k(33)),load(add(k(260),get(4)),1)),k(0x7fffffff)))),
            store(addr(672,get(3)),band(xor(mul(get(5),k(33)),k(10)),k(0x7fffffff))),b"\x0f")),
        repeat(4,k(3),iff(eq(get(2),load(add(k(905),get(4)),1)),put(3,add(get(4),k(5))))),error(eq(get(3),k(8))),
        store(addr(640,get(3)),add(load(addr(640,get(3))),k(1))),
        iff(eq(get(2),k(83)),cat(copiar(384,256,28,4),setg(4,k(1)),incg(6),setg(11,k(1 if ensayo else 0)),b"\x0f")),
        error(ne(get(2),load(add(k(1000),glob(5)),1))),error(ne(load(k(263)),load(add(k(1010),glob(5)),1))),
        error(ne(load(k(259)),load(k(515)))),put(5,k(920)),
        iff(bor(eq(load(k(263)),k(1)),eq(load(k(263)),k(4))),put(5,k(944))),iff(eq(load(k(263)),k(2)),put(5,k(968))),
        repeat(4,k(6),error(ne(load(add(k(269),mul(get(4),k(2))),2),load(add(get(5),mul(get(4),k(2))),2)))))
    timer=cat(incg(9),
        iff(glob(4),cat(setg(4,k(0)),store(k(448),k(166),1),store(k(449),k(3),1),store(k(450),k(66),1),store(k(451),load(k(387))),store(k(455),load(k(410),2),2),store(k(457),call(6,k(448),k(9)),2),call(3,glob(0),k(448),k(11)),b"\x1a\x0f")),
        iff(band(glob(11),band(lt(glob(5),k(8)),band(eq(rem(glob(6),k(4)),k(0)),ne(load(k(387)),glob(7))))),cat(
            setg(7,load(k(387))),store(k(512),k(166),1),store(k(513),k(3),1),store(k(514),k(67),1),store(k(515),load(k(387))),store(k(519),load(k(410),2),2),copiar(521,920,12,0),
            iff(eq(glob(5),k(0)),cat(store(k(521),k(410),2),copiar(480,512,23,0))),
            iff(bor(eq(glob(5),k(1)),eq(glob(5),k(2))),copiar(512,480,23,0)),
            iff(eq(glob(5),k(2)),store(k(521),k(420),2)),iff(eq(glob(5),k(3)),store(k(521),k(415),2)),
            iff(eq(glob(5),k(4)),copiar(521,968,12,0)),
            iff(eq(glob(5),k(6)),store(k(521),k(430),2)),iff(eq(glob(5),k(7)),store(k(515),sub(load(k(387)),k(1)))),
            incg(5),store(k(533),call(6,k(512),k(21)),2),iff(eq(glob(5),k(7)),store(k(533),xor(load(k(533),1),k(1)),1)),
            call(3,glob(0),k(512),k(23)),b"\x1a\x0f")),
        # Solo el observador de ensayo envia el cambio final VT410 tras cotejar
        # ambos canales. La P del siguiente K es la confirmacion positiva al PC.
        iff(band(glob(11),band(eq(glob(5),k(8)),band(glob(16),band(gt(glob(6),add(glob(15),k(2))),ne(load(k(387)),glob(7)))))),cat(
            setg(7,load(k(387))),store(k(512),k(166),1),store(k(513),k(3),1),store(k(514),k(67),1),
            store(k(515),load(k(387))),store(k(519),load(k(410),2),2),copiar(521,944,12,0),
            incg(5),store(k(533),call(6,k(512),k(21)),2),call(3,glob(0),k(512),k(23)),b"\x1a")))
    hexbyte=cat(iff(band(gt(get(0),k(47)),lt(get(0),k(58))),cat(sub(get(0),k(48)),b"\x0f")),
                iff(band(gt(get(0),k(64)),lt(get(0),k(71))),cat(sub(get(0),k(55)),b"\x0f")),k(-1))
    usb=cat(iff(k(0 if ensayo else 1),b"\x0f"),
        iff(eq(get(1),k(36)),setg(12,k(0))),
        iff(band(eq(glob(12),k(0)),ne(get(1),k(36))),b"\x0f"),
        iff(ne(get(1),k(10)),cat(iff(lt(glob(12),k(80)),cat(store(add(k(1536),glob(12)),get(1),1),incg(12))),b"\x0f")),
        put(2,glob(12)),setg(12,k(0)),error(lt(get(2),k(5))),put(3,sub(get(2),k(3))),
        error(ne(load(add(k(1536),get(3)),1),k(42))),put(4,k(0)),
        repeat(5,sub(get(3),k(1)),put(4,xor(get(4),load(add(k(1537),get(5)),1)))),
        error(ne(get(4),bor(shl(call(12,load(add(k(1537),get(3)),1)),k(4)),call(12,load(add(k(1538),get(3)),1))))),
        put(4,load(k(1537),1)),
        iff(eq(get(4),k(72)),cat(
          iff(band(glob(13),op(0x45,glob(14))),cat(setg(14,k(1)),setg(15,glob(6)),
            error(ne(glob(5),k(8))),error(ne(load(k(664)),k(4))),error(ne(load(k(668)),k(3))),
            error(ne(load(k(640)),k(425))),error(ne(load(k(644)),k(5))),error(eq(load(k(648)),k(0))),error(ne(load(k(656)),k(1))),
            repeat(5,k(5),cat(error(ne(load(addr(640,get(5))),load(addr(704,get(5))))),
              error(ne(load(addr(672,get(5))),load(addr(736,get(5))))))),
            iff(op(0x45,glob(8)),setg(16,k(1))))),b"\x0f")),
        iff(glob(14),b"\x0f"),put(6,k(5)),
        repeat(5,k(5),iff(eq(get(4),load(add(k(900),get(5)),1)),put(6,get(5)))),
        iff(eq(get(6),k(5)),b"\x0f"),
        iff(eq(get(4),k(80)),setg(13,k(1))),
        store(addr(704,get(6)),add(load(addr(704,get(6))),k(1))),put(4,load(addr(736,get(6)))),
        repeat(5,sub(get(3),k(1)),put(4,band(xor(mul(get(4),k(33)),load(add(k(1537),get(5)),1)),k(0x7fffffff)))),
        store(addr(736,get(6)),band(xor(mul(get(4),k(33)),k(10)),k(0x7fffffff))))

    init=cat(store(k(68),call(0,k(16),k(0))),store(k(72),call(0,k(19),k(2))),store(k(76),k(19200)),store(k(80),k(1)),
             setg(0,call(2,k(64))),store(k(132),k(2)),setg(1,call(4,k(128))),call(5,glob(1),k(25000),k(1)))
    if ensayo:
        init+=cat(store(k(164),call(0,k(22),k(0))),store(k(168),call(0,k(26),k(2))),
                  store(k(172),k(250000)),store(k(176),k(3)),call(2,k(160)),b"\x1a")
    def string(s):return u(len(s))+s.encode()
    def section(n,b):return bytes([n])+u(len(b))+b
    out=b"\0asm\x01\0\0\0"
    out+=section(1,u(len(types))+cat(*(b"\x60"+u(len(a))+bytes(a)+u(len(b))+bytes(b) for a,b in types)))
    out+=section(2,u(len(imports))+cat(*(string("env")+string(n)+b"\x00"+u(t) for n,t in imports)))
    out+=section(3,b"\x07"+bytes([0,4,5,6,7,4,1]));out+=section(4,b"\x01\x70\x00\x04");out+=section(5,b"\x01\x00\x01")
    out+=section(6,u(17)+b"\x7f\x01\x41\x00\x0b"*17)
    exports=[("memory",2,0),("__indirect_function_table",1,0),("chipInit",0,9),("__wokwi_api_version_1",0,10),("onRx",0,7),("onTimer",0,8),("onUsbRx",0,11)]
    out+=section(7,u(len(exports))+cat(*(string(n)+bytes([kind])+u(i) for n,kind,i in exports)))
    out+=section(9,b"\x01\x00\x41\x01\x0b\x03\x07\x08\x0b")
    bodies=[(3,crc),(4,rx),(1,timer),(0,init),(0,k(1)),(5,usb),(0,hexbyte)]
    out+=section(10,u(len(bodies))+cat(*(u(len(b))+b for b in ((b"\x01"+u(loc)+b"\x7f" if loc else b"\x00")+code+b"\x0b" for loc,code in bodies))))
    import struct
    data=[(16,b"RX\0TX\0USB\0UNUSED\0"),(900,b"TRLEPSKN"),(920,struct.pack('<6H',400,200,20,150,350,100)),
          (944,struct.pack('<6H',410,200,20,150,350,100)),(968,struct.pack('<6H',420,180,15,100,350,50)),
          (1000,b"?KKNNKK?NK"),(1010,bytes([0,1,1,1,1,2,3,3,3,4]))]
    out+=section(11,u(len(data))+cat(*(b"\x00\x41"+si(off)+b"\x0b"+u(len(v))+v for off,v in data)))
    return out

if __name__=="__main__":
    for ensayo,name in ((False,"procesamiento.chip.wasm"),(True,"procesamiento_ensayo.chip.wasm")):
        p=Path(__file__).with_name(name);p.write_bytes(construir(ensayo));print(p,p.stat().st_size,"bytes")
