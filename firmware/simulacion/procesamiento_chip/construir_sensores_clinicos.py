"""Fixture externo ADC + SDP810 para Wokwi. No se incluye en la flash del Uno.
ABI: wokwi/inverter-chip/src/wokwi-api.h; API i2c/analog/time de Wokwi.
Senales deterministas para verificar E/S; no es un modelo de pulmon.
"""
from construir_peer import *
import struct,json

def construir():
 types=[([0x7f,0x7f],[0x7f]),([0x7f,0x7d],[]),([0x7f,0x7f],[]),([0x7f],[0x7f]),
        ([0x7f,0x7f,0x7f],[]),([0x7f],[]),([0x7f,0x7f,0x7f],[0x7f]),([],[]),([],[0x7f])]
 imports=[('pinInit',0),('pinDACWrite',1),('pinWrite',2),('i2cInit',3),('timerInit',3),('timerStart',4)]
 def dac(i,counts):return call(1,load(k(300+4*i)),b'\x43'+struct.pack('<f',counts*5/1023))
 def digital(i,v):return call(2,load(k(300+4*i)),v)
 # globals: tiempo en ticks, posicion lectura, comando, bytes comando, activo,
 # ultimo comando, transaccion de lectura, timer.
 fault=band(gt(glob(0),k(1199)),lt(glob(0),k(1250)))
 insp=lt(rem(sub(glob(0),k(100)),k(300)),k(100))
 tick=cat(incg(0),digital(4,band(gt(glob(0),k(299)),lt(glob(0),k(500)))),
          digital(7,fault),digital(8,band(glob(0),k(1))),
          iff(lt(glob(0),k(100)),cat(dac(1,40),dac(2,40)),cat(dac(2,800),iff(insp,dac(1,221),dac(1,175)))))
 connect=cat(setg(6,get(2)),setg(1,k(0)),
             iff(op(0x45,get(2)),cat(setg(2,k(0)),setg(3,k(0)),k(1),b'\x0f')),
             iff(bor(op(0x45,glob(4)),lt(sub(glob(0),glob(5)),k(2))),cat(k(0),b'\x0f')),
             put(3,k(600)),iff(gt(glob(0),k(99)),iff(insp,put(3,k(609)),put(3,k(618)))),
             repeat(4,k(9),store(add(k(700),get(4)),load(add(get(3),get(4)),1),1)),
             iff(fault,store(k(702),xor(load(k(702),1),k(1)),1)),k(1))
 read=cat(put(1,load(add(k(700),rem(glob(1),k(9))),1)),incg(1),get(1))
 write=cat(setg(2,bor(shl(glob(2),k(8)),get(1))),incg(3),k(1))
 disconnect=iff(op(0x45,glob(6)),iff(band(eq(glob(3),k(2)),eq(glob(2),k(0x3615))),cat(setg(4,k(1)),setg(5,glob(0)))))
 names=['O2','PAW','RES','BAT','MAINS','SW','RAIL','FAULT','CLOCK','SCL','SDA']
 offsets=[];strings=b''
 for name in names:offsets.append(16+len(strings));strings+=name.encode()+b'\0'
 init=cat(*(store(k(300+i*4),call(0,k(off),k(4 if i<4 else (1 if i<9 else 2)))) for i,off in enumerate(offsets)),
          dac(0,650),dac(1,40),dac(2,40),dac(3,600),digital(4,k(0)),digital(5,k(0)),digital(6,k(1)),digital(7,k(0)),digital(8,k(0)),
          store(k(132),k(0x25)),store(k(136),load(k(336))),store(k(140),load(k(340))),
          store(k(144),k(2)),store(k(148),k(3)),store(k(152),k(4)),store(k(156),k(5)),call(3,k(128)),b'\x1a',
          store(k(228),k(1)),setg(7,call(4,k(224))),call(5,glob(7),k(10000),k(1)))
 def string(s):return u(len(s))+s.encode()
 def section(n,b):return bytes([n])+u(len(b))+b
 out=b'\0asm\x01\0\0\0'
 out+=section(1,u(len(types))+cat(*(b'\x60'+u(len(a))+bytes(a)+u(len(b))+bytes(b) for a,b in types)))
 out+=section(2,u(len(imports))+cat(*(string('env')+string(n)+b'\x00'+u(t) for n,t in imports)))
 out+=section(3,u(7)+bytes([5,6,3,0,5,7,8]));out+=section(4,b'\x01\x70\x00\x06');out+=section(5,b'\x01\x00\x01')
 out+=section(6,u(8)+b'\x7f\x01\x41\x00\x0b'*8)
 exports=[('memory',2,0),('__indirect_function_table',1,0),('chipInit',0,11),('__wokwi_api_version_1',0,12),('tick',0,6),('connect',0,7),('read',0,8),('write',0,9),('disconnect',0,10)]
 out+=section(7,u(len(exports))+cat(*(string(n)+bytes([kind])+u(i) for n,kind,i in exports)))
 out+=section(9,b'\x01\x00\x41\x01\x0b\x05\x06\x07\x08\x09\x0a')
 bodies=[(0,tick),(2,connect),(1,read),(0,write),(0,disconnect),(0,init),(0,k(1))]
 out+=section(10,u(7)+cat(*(u(len(b))+b for b in ((b'\x01'+u(loc)+b'\x7f' if loc else b'\x00')+code+b'\x0b' for loc,code in bodies))))
 def frame(dp):
  raw=struct.pack('>h',dp)+struct.pack('>h',4000)+struct.pack('>H',60);r=bytearray()
  for j in range(0,6,2):
   b=raw[j:j+2];c=255
   for x in b:
    c^=x
    for _ in range(8):c=((c<<1)^0x31 if c&128 else c<<1)&255
   r+=b+bytes([c])
  return bytes(r)
 data=[(16,strings),(600,frame(0)+frame(12000)+frame(-6000))]
 out+=section(11,u(len(data))+cat(*(b'\x00\x41'+si(off)+b'\x0b'+u(len(v))+v for off,v in data)))
 return out

if __name__=='__main__':
 p=Path(__file__).with_name('sensores_clinicos.chip.wasm');p.write_bytes(construir())
 p.with_suffix('.json').write_text(json.dumps(dict(name='Fixture ADC y SDP810 clinico',author='OBL2',pins=['O2','PAW','RES','BAT','MAINS','SW','RAIL','FAULT','CLOCK','SCL','SDA','GND'],controls=[]),indent=2)+'\n')
 print(p,p.stat().st_size,'bytes')
