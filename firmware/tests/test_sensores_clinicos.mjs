import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
let instance,config,timer;const pins=new Map(),values=new Map();
const view=()=>new DataView(instance.exports.memory.buffer);
const text=p=>{const a=new Uint8Array(instance.exports.memory.buffer);let s='';while(a[p])s+=String.fromCharCode(a[p++]);return s;};
const env={pinInit(p,mode){const name=text(p);pins.set(name,pins.size+1);if(['O2','PAW','RES','BAT'].includes(name))assert.equal(mode,4);return pins.get(name);},
 pinDACWrite(p,v){values.set(p,v);},pinWrite(p,v){values.set(p,v);},
 i2cInit(p){config=p;assert.equal(view().getUint32(p+4,true),0x25);assert.equal(view().getUint32(p+8,true),pins.get('SCL'));assert.equal(view().getUint32(p+12,true),pins.get('SDA'));assert.deepEqual([16,20,24,28].map(i=>view().getUint32(p+i,true)),[2,3,4,5]);return 1;},
 timerInit(p){timer=p;assert.equal(view().getUint32(p+4,true),1);return 1;},timerStart(t,us,rep){assert.equal(us,10000);assert.equal(rep,1);}};
instance=(await WebAssembly.instantiate(readFileSync(new URL('../simulacion/procesamiento_chip/sensores_clinicos.chip.wasm',import.meta.url)),{env})).instance;
const e=instance.exports;e.chipInit();assert.ok(config&&timer);
assert.equal(e.connect(0,0x25,1),0);
e.connect(0,0x25,0);e.write(0,0x36);e.write(0,0x15);e.disconnect(0);
function crc(b){let c=255;for(const x of b){c^=x;for(let i=0;i<8;i++)c=((c&128)?(c<<1)^0x31:c<<1)&255;}return c;}
let invalidas=0,n=0;
for(let t=1;t<=2000;t++){
 e.tick(0);assert.equal(values.get(pins.get('MAINS')),t>=300&&t<500 ? 1:0);
 assert.equal(values.get(pins.get('FAULT')),t>=1200&&t<1250 ? 1:0);
 if(t<100)assert.ok(Math.abs(values.get(pins.get('PAW'))-40*5/1023)<1e-6);
 assert.equal(e.connect(0,0x25,1),t<2 ? 0:1);if(t<2)continue;
 const b=Buffer.from(Array.from({length:9},()=>e.read(0)));e.disconnect(0);n++;
 const bien=[0,3,6].every(j=>crc(b.subarray(j,j+2))===b[j+2]);
 if(!bien)invalidas++;
 assert.equal(bien,!(t>=1200&&t<1250));assert.equal(b.readUInt16BE(6),60);
 if(t===2)assert.equal(b.readInt16BE(0),0);
 if(t===100)assert.equal(b.readInt16BE(0),12000);
 if(t===200)assert.equal(b.readInt16BE(0),-6000);
}
assert.equal(invalidas,50);assert.equal(values.get(pins.get('SW')),0);assert.equal(values.get(pins.get('RAIL')),1);
console.log(`OK: fixture WASM real, ABI I2C/DAC, comando SDP, espera20ms, ${n} lecturas, CRC y fallas programadas`);
