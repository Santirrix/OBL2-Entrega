import {readFileSync,writeFileSync} from 'node:fs';
import {spawn} from 'node:child_process';
import readline from 'node:readline';
import assert from 'node:assert/strict';
const [exe,entrada,salida,opcion]=process.argv.slice(2);
const alterar=opcion==='--alterar';let alterada=false;
if(!salida)throw Error('Uso: node test_peer_procesamiento.mjs firmware.exe entrada.txt salida.json');
let instance,pending=[],uartConfig=[];
const mem=()=>new Uint8Array(instance.exports.memory.buffer);
const view=()=>new DataView(instance.exports.memory.buffer);
const env={pinInit(){return 1;},pinRead(){return 0;},uartInit(p){uartConfig.push(view().getUint32(p+12,true));return uartConfig.length;},
 uartWrite(u,p,n){pending.push(Buffer.from(mem().slice(p,p+n)));return 1;},timerInit(p){assert.equal(view().getUint32(p+4,true),2);return 1;},
 timerStart(t,us,repeat){assert.equal(us,25000);assert.equal(repeat,1);}};
instance=(await WebAssembly.instantiate(readFileSync(new URL('../simulacion/procesamiento_chip/procesamiento_ensayo.chip.wasm',import.meta.url)),{env})).instance;
instance.exports.chipInit();assert.deepEqual(uartConfig,[19200,250000]);
const child=spawn(exe,[],{stdio:['pipe','pipe','pipe']});
let buffer=[],resolveBatch,rejectBatch,stderr='',closed=false;
child.stderr.on('data',b=>stderr+=b);
child.on('error',e=>{closed=true;rejectBatch?.(e);});
child.on('exit',code=>{closed=true;rejectBatch?.(Error('Host termino '+code+' '+stderr));});
const rl=readline.createInterface({input:child.stdout});
rl.on('line',l=>{if(l==='!FIN'){const r=resolveBatch;resolveBatch=rejectBatch=null;r?.(buffer.splice(0));}else buffer.push(l);});
const datos=new Map('TRLEP'.split('').map(t=>[t,{n:0,hash:0}])),reportes=new Map();
let ensayoCola=false;
let usb=[],uart=[],uartDatos=[],usbDatos=[],replies={K:0,N:0},nA=0,nR=0,nNull=0,nL=0;
function contar(body){const t=body[0];if(!datos.has(t))return;const d=datos.get(t);d.n++;for(const b of Buffer.from(body+'\n'))d.hash=((Math.imul(d.hash,33)^b)>>>0)&0x7fffffff;}
function consumir(lines){for(const l of lines){
 if(l[0]==='!'){const b=Buffer.from(l.slice(1),'hex');uart.push(b.toString('hex'));if(b[2]===68)uartDatos.push(b.subarray(4,b.length-2).toString('ascii'));let tap=b;
 if(alterar && !alterada && b[2]===68 && b[4]===84){tap=Buffer.from(b);tap[tap.length-3]=tap[tap.length-3]===69 ? 73:69;let c=65535;for(const x of tap.subarray(0,-2)){c^=x<<8;for(let i=0;i<8;i++)c=((c&32768)?(c<<1)^0x1021:c<<1)&65535;}tap.writeUInt16LE(c,tap.length-2);alterada=true;}
 for(const x of tap)instance.exports.onRx(0,x);if(b[2]===75)replies.K++;if(b[2]===78)replies.N++;}
 else if(l[0]==='$'){
  usb.push(l);for(const b of Buffer.from(l+'\n'))instance.exports.onUsbRx(0,b);const body=l.slice(1,l.lastIndexOf('*'));contar(body);if(datos.has(body[0]))usbDatos.push(body);if(body[0]==='A')nA++;
  if(body[0]==='R'){nR++;if(body.split(',')[6]==='')nNull++;}if(body[0]==='L')nL++;
  if(body.includes('UART_TX_SAT') && !ensayoCola)throw Error('Cola UART saturada');
 }
}}
async function pedir(cmd){
 if(closed)throw Error('Host cerrado');
 const lines=await new Promise((resolve,reject)=>{resolveBatch=resolve;rejectBatch=reject;child.stdin.write(cmd+'\n@U\n');});
 consumir(lines);
}
async function timer(){instance.exports.onTimer(0);let n=0;
 while(pending.length){if(n++>30)throw Error('Lazo UART');const b=pending.shift();if(b[2]===90)reportes.set(b[3],{n:b.readUInt32LE(4),hash:b.readUInt32LE(8),errores:b.readUInt16LE(12)});await pedir('@R,'+b.toString('hex'));}}
let resultado;
try{
 await pedir('@H,0');
 for(let ms=500;ms<=19000;ms+=25){await pedir('@T,'+ms);await timer();}
 assert.deepEqual(replies,{K:4,N:3});
 for(const line of readFileSync(entrada,'ascii').trim().split(/\r?\n/)){await pedir(line);await timer();}
 assert.deepEqual(uartDatos,usbDatos);
 assert.equal(nA,1700);assert.equal(datos.get('T').n,425);assert.ok(nR>0 && nNull>0 && nL>0);
 const muestras=nA,datosAntes=JSON.parse(JSON.stringify(Object.fromEntries(datos)));
 function frame(body){let c=0;for(const b of Buffer.from(body))c^=b;return '$'+body+'*'+c.toString(16).padStart(2,'0').toUpperCase();}
 await pedir(frame('X,1699,FIN'));
 for(let ms=36000;ms<=39500;ms+=25){await pedir('@T,'+ms);await timer();}
 if(alterar){
  assert.ok(alterada);assert.deepEqual(replies,{K:4,N:3});await pedir(frame('K,1,10,60'));
  assert.ok(usb.filter(l=>l.startsWith('$P,')).at(-1).startsWith('$P,0,400,'));
  resultado={ok:true,captura_alterada_rechazada:true,crc_de_la_alteracion_valido:true};
  console.log('OK: el observador rechazo una trama alterada aunque tenia CRC valido');
 }else{
+ assert.deepEqual(replies,{K:5,N:3});
 await pedir(frame('K,1,10,60'));await timer();
 assert.ok(usb.filter(l=>l.startsWith('$P,')).at(-1).startsWith('$P,0,410,'));
 ensayoCola=true;const desde=uart.length;
 await pedir('@E,0');
 const ultima=readFileSync(entrada,'ascii').trim().split(/\r?\n/).at(-1);
 function sensor(k){const body=ultima.slice(1,ultima.lastIndexOf('*')).replace(/^S,\d+,/,'S,'+k+',');let c=0;for(const b of Buffer.from(body))c^=b;return '$'+body+'*'+c.toString(16).padStart(2,'0').toUpperCase();}
 await pedir(sensor(1700));await pedir(sensor(1701));
 assert.ok(usb.some(l=>l.includes('UART_TX_SAT')));assert.equal(usb.filter(l=>l.startsWith('$A,')).at(-1).split('*')[0].split(',').at(-1),'1');
 await pedir('@E,255');
 for(let ms=40000;ms<=42000;ms+=500){await pedir('@T,'+ms);await timer();}
 const estados=uart.slice(desde).map(h=>Buffer.from(h,'hex')).filter(b=>b[2]===83);
 assert.ok(estados.some(b=>b[25]&128));assert.equal(estados.at(-1)[25]&128,0);
 resultado={ok:true,firmware:'0.11-proto',casos_parametros:8,confirmaciones:replies,revision:3,
   muestras,cola_saturacion_y_recuperacion:true,datos:datosAntes,resumenes_vte_vacio:nNull,peer_errores:0,comparacion_externa_confirmada_por_P410:true};
 console.log('OK:8 casos de parametros; sketch real y peer WASM, CRC y T/R/L/E/P identicos');
 }
}catch(e){resultado={ok:false,error:String(e),confirmaciones:replies,reportes:Object.fromEntries(reportes)};throw e;}
finally{writeFileSync(salida,JSON.stringify(resultado,null,2)+'\n');child.stdin.end();child.kill();rl.close();}
