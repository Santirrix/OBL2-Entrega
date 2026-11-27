// Prueba unitaria del peer WASM normal (procesamiento.chip.wasm) con protocolo UART3 v3.
// Reemplaza la version para los protocolos v1/v2 (pines FAULT/CRC/OLD/ACK, timer de un disparo de 2 ms),
// que el peer dejo de tener al pasar a v3. El enlace con el sketch real esta en test_peer_procesamiento.mjs.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const archivo=new URL('../simulacion/procesamiento_chip/procesamiento.chip.wasm',import.meta.url);
let instancia,uart,timerCfg,timerArranque,emitidas=[];
const mem=()=>new Uint8Array(instancia.exports.memory.buffer);
const view=()=>new DataView(instancia.exports.memory.buffer);
const pines=[];
const env={
 pinInit(ptr){let b=mem(),s='';while(b[ptr])s+=String.fromCharCode(b[ptr++]);pines.push(s);return pines.length;},
 pinRead(){return 0;},
 uartInit(ptr){uart=Array.from({length:6},(_,i)=>view().getUint32(ptr+4*i,true));return 1;},
 uartWrite(u,p,n){emitidas.push(mem().slice(p,p+n));return 1;},
 timerInit(ptr){timerCfg=Array.from({length:2},(_,i)=>view().getUint32(ptr+4*i,true));return 1;},
 timerStart(t,us,rep){timerArranque={us,rep};}
};
instancia=(await WebAssembly.instantiate(readFileSync(archivo),{env})).instance;
instancia.exports.chipInit();
// ABI Wokwi: UARTConfig{user_data,rx,tx,baud,rx_data,write_done}, TimerConfig{user_data,callback}.
assert.equal(uart[3],19200,'baudios UART3');
assert.deepEqual(pines.slice(0,2),['RX','TX']);
assert.deepEqual(timerArranque,{us:25000,rep:1},'timer periodico de 25 ms');
assert.equal(instancia.exports.__wokwi_api_version_1(),1);
const tabla=instancia.exports.__indirect_function_table;
const rx=b=>{for(const x of b)tabla.get(uart[4])(0,x);};
const tic=()=>tabla.get(timerCfg[1])(0);

function crc(a){let c=65535;for(const x of a){c^=x<<8;for(let i=0;i<8;i++)c=((c&32768)?(c<<1)^0x1021:c<<1)&65535;}return c;}
function sellar(b){new DataView(b.buffer).setUint16(b.length-2,crc(b.slice(0,-2)),true);return b;}
// S v3: A6 03 'S' id revision alarmas seisParametros estadoEquipo CRC (28 bytes).
function snapshot(id,{tipo=83,version=3,alarmas=0,equipo=0,params=[400,200,20,150,350,100]}={}){
 const b=new Uint8Array(28),v=new DataView(b.buffer);b.set([166,version,tipo]);v.setUint32(3,id,true);v.setUint32(7,1,true);
 v.setUint16(11,alarmas,true);params.forEach((x,i)=>v.setUint16(13+2*i,x,true));b[25]=equipo;return sellar(b);}
function datos(cuerpo){const c=Buffer.from(cuerpo,'ascii'),b=new Uint8Array(c.length+6);b.set([166,3,68,c.length]);b.set(c,4);return sellar(b);}
function verificarB(h,s){
 assert.equal(h.length,11);assert.deepEqual(Array.from(h.slice(0,3)),[166,3,66],'cabecera B v3');
 assert.deepEqual(Array.from(h.slice(3,7)),Array.from(s.slice(3,7)),'id del S');
 assert.deepEqual(Array.from(h.slice(7,9)),Array.from(s.slice(26,28)),'CRC del S');
 assert.equal(new DataView(h.buffer,h.byteOffset).getUint16(9,true),crc(h.slice(0,9)),'CRC propio');}
const nuevas=n=>emitidas.length-n;

// 1. B sale en el siguiente tic del timer, una sola vez por S.
let s=snapshot(42);rx(s);assert.equal(emitidas.length,0,'no responde dentro de onRx');
tic();assert.equal(emitidas.length,1);verificarB(emitidas[0],s);
tic();tic();assert.equal(emitidas.length,1,'un B por S');

// 2. Tramas que no deben generar B.
let n=emitidas.length;
const malo=snapshot(43);malo[27]^=1;rx(malo);tic();assert.equal(nuevas(n),0,'CRC invalido');
rx(snapshot(44,{version:2}));tic();assert.equal(nuevas(n),0,'version distinta de 3');
rx(snapshot(45,{tipo:75}));rx(snapshot(46,{tipo:78}));tic();assert.equal(nuevas(n),0,'K/N no son latidos');
rx(datos('T,12,55,10,300,I'));rx(datos('L,12,VT_BAJO,M,1,250,360'));tic();assert.equal(nuevas(n),0,'D no es latido');

// 3. Resincroniza tras basura y tras una trama cortada.
rx([0,255,3,83,166,7]);s=snapshot(47);rx(s);tic();assert.equal(nuevas(n),1);verificarB(emitidas.at(-1),s);
n=emitidas.length;rx(snapshot(48).slice(0,10));s=snapshot(49);
// El peer no tiene caducidad por tiempo: el resto del S se toma como continuacion y la trama falla por CRC.
rx(s);tic();assert.equal(nuevas(n),0,'trama cortada mas S descartada como una sola');
s=snapshot(50);rx(s);tic();assert.equal(nuevas(n),1,'se recupera con el S siguiente');verificarB(emitidas.at(-1),s);

// 4. Dos S antes de un tic: responde al ultimo (el snapshot vigente).
n=emitidas.length;rx(snapshot(51));s=snapshot(52);rx(s);tic();assert.equal(nuevas(n),1);verificarB(emitidas.at(-1),s);

// 5. El peer normal nunca envia C ni otros tipos, por muchos S que reciba.
for(let id=100;id<140;id++){rx(snapshot(id));tic();tic();}
assert.ok(emitidas.every(h=>h[2]===66),'solo B');
console.log('OK: peer WASM v3, ABI Wokwi 19200/25ms, B por S con id y CRC, rechazo CRC/version/K/N/D, resincronizacion, sin C');
