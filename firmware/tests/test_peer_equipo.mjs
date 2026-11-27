// Estado de equipo y alarmas en el S v3 frente al peer WASM normal (procesamiento.chip.wasm).
// Reemplaza la version v2 de 64 estados (pines ACK/FAULT). Comprueba que, sea cual sea el byte de
// estado de equipo (watchdog, apagado solicitado, espera FIN, perdida de cola...) o la mascara de
// alarmas (incluida COM_FALLA), el peer contesta exactamente un B y nunca Q ni F: el peer de
// simulacion no autoriza apagados.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const archivo=new URL('../simulacion/procesamiento_chip/procesamiento.chip.wasm',import.meta.url);
let instancia,uart,timerCfg,emitidas=[];
const mem=()=>new Uint8Array(instancia.exports.memory.buffer);
const view=()=>new DataView(instancia.exports.memory.buffer);
const env={
 pinInit(){return 1;},pinRead(){return 0;},
 uartInit(ptr){uart=Array.from({length:6},(_,i)=>view().getUint32(ptr+4*i,true));return 1;},
 uartWrite(u,p,n){emitidas.push(mem().slice(p,p+n));return 1;},
 timerInit(ptr){timerCfg=Array.from({length:2},(_,i)=>view().getUint32(ptr+4*i,true));return 1;},
 timerStart(){}
};
instancia=(await WebAssembly.instantiate(readFileSync(archivo),{env})).instance;
instancia.exports.chipInit();
const tabla=instancia.exports.__indirect_function_table;
const rx=b=>{for(const x of b)tabla.get(uart[4])(0,x);};
const tic=()=>tabla.get(timerCfg[1])(0);
function crc(a){let c=65535;for(const x of a){c^=x<<8;for(let i=0;i<8;i++)c=((c&32768)?(c<<1)^0x1021:c<<1)&65535;}return c;}
function snapshot(id,equipo,alarmas){
 const b=new Uint8Array(28),v=new DataView(b.buffer);b.set([166,3,83]);v.setUint32(3,id,true);v.setUint32(7,7,true);
 v.setUint16(11,alarmas,true);[400,200,20,150,350,100].forEach((x,i)=>v.setUint16(13+2*i,x,true));b[25]=equipo;
 v.setUint16(26,crc(b.slice(0,26)),true);return b;}

const mascaras=[0,1<<8,1<<10,(1<<11)-1];   // ninguna, GAS_FALLA, COM_FALLA, las once
let id=1000;
for(const alarmas of mascaras)for(let equipo=0;equipo<256;equipo++){
 const s=snapshot(id++,equipo,alarmas),antes=emitidas.length;rx(s);tic();
 assert.equal(emitidas.length,antes+1,`un B para equipo=${equipo} alarmas=${alarmas}`);
 const h=emitidas.at(-1);
 assert.deepEqual(Array.from(h.slice(0,3)),[166,3,66],'B, no Q ni F');
 assert.deepEqual(Array.from(h.slice(3,9)),[...s.slice(3,7),...s.slice(26,28)]);
 assert.equal(new DataView(h.buffer,h.byteOffset).getUint16(9,true),crc(h.slice(0,9)));
}
console.log(`OK: ${256*mascaras.length} combinaciones de estado de equipo y alarmas; siempre un B valido, nunca Q ni F`);
