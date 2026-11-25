#include "../firmware_base/enlace_procesamiento.h"
#include "../firmware_base/configuracion.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cmath>
static EstadoProcesamiento estado{};
static uint8_t ack[28];
void informarProcesamiento(const uint8_t*){}
bool transmitirTramaProcesamiento(const uint8_t *p,uint8_t n,bool){assert(n==28);memcpy(ack,p,n);return true;}
void capturarEstadoProcesamiento(EstadoProcesamiento &e){e=estado;e.revision=revisionParametros();const int p[6]={vt_ml,fr_x10,ie_x10,peep_x10,plim_x10,fio2_pct};for(int i=0;i<6;i++)e.parametros[i]=p[i];}
static void recibir(EnlaceProcesamiento &e,const uint8_t *p,uint8_t n,uint32_t t){for(uint8_t i=0;i<n;i++)e.recibir(p[i],t,estado);}
static void cerrarCRC(uint8_t *p,uint8_t n){uint16_t c=crcProcesamiento(p,n-2);p[n-2]=c;p[n-1]=c>>8;}
int main(){
 for(unsigned fr=60;fr<=300;fr+=10)for(unsigned ie=10;ie<=30;ie+=5){
  const unsigned c=(60000U+fr/2)/fr;
  assert(c==(unsigned)std::lround(600000.0f/(fr*10L)));
  assert((c*10U+(10+ie)/2)/(10+ie)==(unsigned)std::lround(c*10.0f/(10+ie)));
 }
 const int defecto[6]={400,200,20,150,350,100},invalidos[6]={90,65,12,155,355,101};
 for(uint8_t i=0;i<6;i++){int p[6];memcpy(p,defecto,sizeof p);p[i]=invalidos[i];assert(!configurarParametros(p[0],p[1],p[2],p[3],p[4],p[5]));assert(revisionParametros()==0 && vt_ml==400);}
 EnlaceProcesamiento e;e.iniciar(0);uint8_t s[28],b[11],c[23]={0xa6,3,'C'};
 for(uint32_t t=0;t<=1000;t+=500){capturarEstadoProcesamiento(estado);assert(e.iniciarEnvio(t,estado));for(uint8_t i=0;i<28;i++)assert(e.siguienteByte(s[i]));e.finalizarEnvio(t);codificarHeartbeat(b,s);recibir(e,b,11,t+2);if(t==0){recibir(e,b,11,t+3);assert(e.consecutivos()==1);}}
 assert(e.consecutivos()==3 && e.sincronizado());
 memcpy(c+3,s+3,4);memcpy(c+7,s+26,2);memcpy(c+9,s+13,12);c[9]=410&255;c[10]=410>>8;cerrarCRC(c,23);
 const uint16_t revAntes=revisionParametros();memset(ack,0,sizeof ack);
 c[22]^=1;recibir(e,c,23,1003);assert(ack[2]==0 && revisionParametros()==revAntes);c[22]^=1;
 recibir(e,c,10,1004);e.actualizar(1025);recibir(e,c+10,13,1026);assert(ack[2]==0 && revisionParametros()==revAntes);
 recibir(e,c,23,1030);assert(ack[2]=='K' && vt_ml==410 && revisionParametros()==1);
 recibir(e,c,23,1031);assert(ack[2]=='K' && revisionParametros()==1);
 c[9]=420&255;cerrarCRC(c,23);recibir(e,c,23,1032);assert(ack[2]=='N' && vt_ml==410);
 e.actualizar(2502);assert(e.activa());
 for(uint32_t t=2600;t<=3600;t+=500){capturarEstadoProcesamiento(estado);assert(e.iniciarEnvio(t,estado));for(uint8_t i=0;i<28;i++)assert(e.siguienteByte(s[i]));e.finalizarEnvio(t);codificarHeartbeat(b,s);recibir(e,b,11,t+2);}
 assert(!e.activa());
 b[2]='Q';cerrarCRC(b,11);recibir(e,b,11,3610);assert(e.extraerComandos()==0);
 estado.watchdog=8;assert(e.iniciarEnvio(4100,estado));for(uint8_t i=0;i<28;i++)assert(e.siguienteByte(s[i]));e.finalizarEnvio(4100);codificarHeartbeat(b,s);
 recibir(e,b,11,4101);assert(e.extraerComandos()==0);b[2]='F';cerrarCRC(b,11);recibir(e,b,11,4102);assert(e.extraerComandos()==0);
 b[2]='Q';cerrarCRC(b,11);recibir(e,b,11,4103);assert(e.extraerComandos()==1);
 estado.watchdog=24;assert(e.iniciarEnvio(4600,estado));for(uint8_t i=0;i<28;i++)assert(e.siguienteByte(s[i]));e.finalizarEnvio(4600);codificarHeartbeat(b,s);b[2]='F';cerrarCRC(b,11);recibir(e,b,11,4601);assert(e.extraerComandos()==2);
 const uint8_t texto[]={'1','2','3','4','5','6','7','8','9'};assert(crcProcesamiento(texto,9)==0x29b1);
#if !MODO_INGENIERIA
 // Un fallo del planificador debe rechazar una orden NUEVA aun con HB valido.
 estado.watchdog=64;capturarEstadoProcesamiento(estado);assert(e.iniciarEnvio(5100,estado));
 for(uint8_t i=0;i<28;i++)assert(e.siguienteByte(s[i]));
 e.finalizarEnvio(5100);codificarHeartbeat(b,s);recibir(e,b,11,5101);
 memcpy(c+3,s+3,4);memcpy(c+7,s+26,2);memcpy(c+9,s+13,12);c[9]=420&255;c[10]=420>>8;cerrarCRC(c,23);
 recibir(e,c,23,5102);assert(ack[2]=='N' && vt_ml==410 && revisionParametros()==1);
 estado.watchdog=0;capturarEstadoProcesamiento(estado);assert(e.iniciarEnvio(5600,estado));
 for(uint8_t i=0;i<28;i++)assert(e.siguienteByte(s[i]));
 e.finalizarEnvio(5600);codificarHeartbeat(b,s);recibir(e,b,11,5601);
 memcpy(c+3,s+3,4);memcpy(c+7,s+26,2);cerrarCRC(c,23);recibir(e,c,23,5602);
 assert(ack[2]=='K' && vt_ml==420 && revisionParametros()==2);
#endif
 std::puts("OK: heartbeat, duplicados, parametros atomicos, COM1500ms/3B y Q/F explicitos");
}
