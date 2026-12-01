#include "optimizacion_tamano.h"
#include "enlace_procesamiento.h"
#include <string.h>
#include "configuracion.h"

// Desplazamientos constantes: en AVR se resuelven como movimientos de bytes.
static void u32(uint8_t *p,uint32_t v){p[0]=v;p[1]=v>>8;p[2]=v>>16;p[3]=v>>24;}
static uint32_t leer32(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static void u16(uint8_t *p,uint16_t v) { p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8); }
static uint16_t leer16(const uint8_t *p) { return (uint16_t)p[0]|((uint16_t)p[1]<<8); }
uint16_t __attribute__((noinline)) crcProcesamiento(const uint8_t *p,uint8_t n,uint16_t crc) {
  for(uint8_t i=0;i<n;i++) {
    crc^=(uint16_t)p[i]<<8;
    for(uint8_t j=0;j<8;j++)crc=(uint16_t)((crc&0x8000) ? (crc<<1)^0x1021 : crc<<1);
  }
  return crc;
}
void codificarEstado(uint8_t *p,uint32_t seq,const EstadoProcesamiento &e,char tipo) {
  p[0]=0xa6;p[1]=3;p[2]=tipo;u32(p+3,seq);u32(p+7,e.revision);u16(p+11,e.alarmas);
  for(uint8_t i=0;i<6;i++)u16(p+13+2*i,e.parametros[i]);
  p[25]=e.watchdog;u16(p+26,crcProcesamiento(p,26));
}
bool validarEstado(const uint8_t *p) {
  if(p[0]!=0xa6 || p[1]!=3 || p[2]!='S' || crcProcesamiento(p,26)!=leer16(p+26) || (leer16(p+11)&0xf800))return false;
  const uint16_t vt=leer16(p+13),fr=leer16(p+15),ie=leer16(p+17),peep=leer16(p+19),plim=leer16(p+21),fio=leer16(p+23);
  return vt>=100 && vt<=600 && vt%10==0 && fr>=60 && fr<=300 && fr%10==0 &&
    ie>=10 && ie<=30 && ie%5==0 && peep>=50 && peep<=200 && peep%10==0 &&
    plim>=150 && plim<=700 && plim%10==0 && fio>=21 && fio<=100;
}
void codificarHeartbeat(uint8_t *p,const uint8_t *e) {
  p[0]=0xa6;p[1]=3;p[2]='B';memcpy(p+3,e+3,4);p[7]=e[26];p[8]=e[27];u16(p+9,crcProcesamiento(p,9));
}
void EnlaceProcesamiento::iniciar(uint32_t ahora,uint32_t semilla) {
  posicionTX=28;posicionRX=buenos=0;ultimoHB=ultimoEnvio=ultimoRX=finTX=ahora;secuencia=semilla;
  alarma=sincronizada=espera=cambio=diagnostico=false;primero=true;
  comandos=0;respondido=aceptado=false;ultimoComando=0;crcComando=0;
}
void EnlaceProcesamiento::actualizar(uint32_t ahora) {
  if(espera && posicionTX==28 && ahora-finTX>=450)espera=false;
  if(posicionRX && ahora-ultimoRX>=20)posicionRX=0;
  if(ahora-ultimoHB>=1500) {
    buenos=0;sincronizada=false;
    if(!alarma){alarma=true;cambio=diagnostico=true;}
  }
}
bool EnlaceProcesamiento::iniciarEnvio(uint32_t ahora,const EstadoProcesamiento &e) {
  actualizar(ahora);
  if(posicionTX!=28 || espera || (!primero && ahora-ultimoEnvio<500))return false;
  primero=false;ultimoEnvio=ahora;secuencia++;posicionTX=posicionRX=0;espera=true;respondido=false;
  codificarEstado(tx,secuencia,e);
  return true;
}
bool EnlaceProcesamiento::siguienteByte(uint8_t &b) {
  if(posicionTX==28)return false;
  b=tx[posicionTX++];return true;
}
void __attribute__((noinline)) EnlaceProcesamiento::recibir(uint8_t b,uint32_t ahora,const EstadoProcesamiento &actual) {
  actualizar(ahora);
  if(posicionTX!=28)return;
  if(!posicionRX && b!=0xa6)return;
  rx[posicionRX++]=b;ultimoRX=ahora;
  if(posicionRX==2 && b!=3){posicionRX=b==0xa6 ? 1:0;return;}
  if(posicionRX<3)return;
  const char tipo=rx[2];
  uint8_t n=tipo=='C' ? 23:11;

  if(posicionRX<n)return;
  posicionRX=0;
  const uint16_t crc=leer16(rx+n-2);
  if(crcProcesamiento(rx,n-2)!=crc)return;

  if(tipo!='C' && tipo!='B' && tipo!='Q' && tipo!='F')return;
  const uint32_t id=leer32(rx+3);
  const bool token=espera && id==secuencia && leer16(rx+7)==leer16(tx+26);
  bool vigente=token && leer32(tx+7)==actual.revision && leer16(tx+11)==actual.alarmas && tx[25]==actual.watchdog;
  for(uint8_t i=0;i<6;i++)if(leer16(tx+13+2*i)!=actual.parametros[i])vigente=false;
  if(tipo=='C') {
    bool ok;
    if(ultimoComando && id==ultimoComando)ok=aceptado && crc==crcComando;
    else {
      ok=vigente && buenos>=3 && !alarma && !(actual.watchdog&(MODO_INGENIERIA ? 0xb9:0xf9));
      // La conversion signed16 rechaza tambien0x8000..FFFF mediante los limites
      // centrales. Evita duplicar los seis rangos y el arreglo temporal.
      if(ok)ok=configurarParametros((int16_t)leer16(rx+9),(int16_t)leer16(rx+11),
        (int16_t)leer16(rx+13),(int16_t)leer16(rx+15),(int16_t)leer16(rx+17),(int16_t)leer16(rx+19));
      if(token){ultimoComando=id;crcComando=crc;aceptado=ok;}
    }
    EstadoProcesamiento aplicado;capturarEstadoProcesamiento(aplicado);uint8_t ack[28];
    codificarEstado(ack,id,aplicado,ok ? 'K':'N');transmitirTramaProcesamiento(ack,28,true);
    return;
  }
  if(!token)return;
  if(!respondido) {
    if(ahora-ultimoHB>750)buenos=0;
    ultimoHB=ahora;sincronizada=vigente;respondido=true;
    buenos=vigente ? (uint8_t)(buenos<3 ? buenos+1 : 3) : 0;diagnostico=true;
  }
  if(vigente && (actual.watchdog&8)) {
    if(tipo=='Q')comandos|=1;
    if(tipo=='F' && (actual.watchdog&16))comandos|=2;
  }
  if(alarma && buenos>=3 && sincronizada){alarma=false;cambio=true;}
}
bool EnlaceProcesamiento::extraerCambio(bool &estado) {
  if(!cambio)return false;
  cambio=false;estado=alarma;return true;
}
bool EnlaceProcesamiento::extraerDiagnostico() { const bool r=diagnostico;diagnostico=false;return r; }
