import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const archivo=new URL('../simulacion/procesamiento_chip/procesamiento.chip.wasm',import.meta.url);
let instancia,indice=0,config,tiempo,emitidas=[],pines={};
const nombres=new Map();
const mem=()=>new Uint8Array(instancia.exports.memory.buffer);
const view=()=>new DataView(instancia.exports.memory.buffer);
const env={
 pinInit(ptr){let b=mem(),s='';while(b[ptr])s+=String.fromCharCode(b[ptr++]);const id=++indice;nombres.set(s,id);return id;},
 pinRead(p){return pines[p]||0;},
 uartInit(ptr){config=Array.from({length:6},(_,i)=>view().getUint32(ptr+4*i,true));return 1;},
 uartWrite(u,p,n){emitidas.push(mem().slice(p,p+n));return 1;},
 timerInit(p){assert.equal(view().getUint32(p+4,true),2);return 1;},
 timerStart(t,us,rep){assert.equal(us,2000);assert.equal(rep,0);tiempo=true;}
};
instancia=(await WebAssembly.instantiate(readFileSync(archivo),{env})).instance;
instancia.exports.chipInit();assert.equal(config[3],19200);assert.equal(config[4],1);
assert.equal(instancia.exports.__wokwi_api_version_1(),1);
function crc(a){let c=65535;for(const x of a){c^=x<<8;for(let i=0;i<8;i++)c=((c&32768)?(c<<1)^0x1021:c<<1)&65535;}return c;}
function snapshot(seq=42){let b=new Uint8Array(28),v=new DataView(b.buffer);b.set([166,2,83]);b[25]=64;v.setUint32(3,seq,true);v.setUint32(7,12,true);v.setUint16(11,1536,true);[400,200,20,150,350,100].forEach((x,i)=>v.setUint16(13+2*i,x,true));v.setUint16(26,crc(b.slice(0,26)),true);return b;}
function mandar(b){tiempo=false;for(const x of b)instancia.exports.__indirect_function_table.get(1)(0,x);if(tiempo)instancia.exports.__indirect_function_table.get(2)(0);}
function set(n,v){pines[nombres.get(n)]=v;}
let s=snapshot();mandar(s);assert.equal(emitidas.length,1);let h=emitidas.at(-1);assert.deepEqual(Array.from(h.slice(3,7)),Array.from(s.slice(3,7)));assert.deepEqual(Array.from(h.slice(7,9)),Array.from(s.slice(26,28)));assert.equal(new DataView(h.buffer,h.byteOffset).getUint16(9,true),crc(h.slice(0,9)));
set('FAULT',1);mandar(s);assert.equal(emitidas.length,1);set('FAULT',0);
set('CRC',1);mandar(s);h=emitidas.at(-1);assert.notEqual(new DataView(h.buffer,h.byteOffset).getUint16(9,true),crc(h.slice(0,9)));set('CRC',0);
mandar(snapshot(43));let anterior=emitidas.at(-1);set('OLD',1);mandar(snapshot(44));assert.deepEqual(emitidas.at(-1),anterior);set('OLD',0);
set('ACK',1);mandar(s);h=emitidas.at(-1);assert.notEqual(h[7],s[26]);assert.equal(new DataView(h.buffer,h.byteOffset).getUint16(9,true),crc(h.slice(0,9)));set('ACK',0);
const n=emitidas.length;s[27]^=1;mandar(s);assert.equal(emitidas.length,n);
s=snapshot();s[13]=0;s[14]=0;new DataView(s.buffer).setUint16(26,crc(s.slice(0,26)),true);mandar(s);assert.equal(emitidas.length,n);
console.log('OK: peer WASM real, ABI Wokwi, snapshot/ACK, CRC, silencio, replay y parametros invalidos');

for(let flags=0;flags<64;flags++) {
 let b=snapshot(100+flags);b[25]=flags;new DataView(b.buffer).setUint16(26,crc(b.slice(0,26)),true);
 set('ACK',1);set('FAULT',1);const prev=emitidas.length;mandar(b);
 assert.equal(emitidas.length,prev+1);assert.equal(emitidas.at(-1)[2],66);
 assert.equal(emitidas.at(-1)[1],2);assert.equal(emitidas.at(-1)[7],b[26]);
}
console.log('OK:64estados de equipo; D7/buzzer no corrompe heartbeat; B no es Q ni F');
