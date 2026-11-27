#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <initializer_list>
#include "../firmware_base/protecciones_equipo.h"
#include "../firmware_base/alarma_paw_alta.h"
#include "../firmware_base/enlace_procesamiento.h"
static Actuadores orden(){Actuadores a={1,0,0,255,0};return a;}
int main() {
  ProteccionesEquipo e;e.iniciar(0,false);Actuadores a;
  for(unsigned k=0;k<100;k++){a=orden();e.muestra(k,k*10,37,true,350,false,a);assert(!(e.estado()&(EQ_VINSP|EQ_VALV)));}
  a=orden();e.muestra(100,3100,38,true,350,true,a);
  a=orden();e.muestra(101,3110,38,true,350,true,a);assert(!(e.estado()&EQ_VINSP));
  a=orden();e.muestra(103,3130,38,true,350,true,a);assert(!(e.estado()&EQ_VINSP)); // hueco
  a=orden();e.muestra(104,3140,38,true,350,true,a);
  a=orden();e.muestra(105,3150,38,true,350,true,a);
  assert((e.estado()&EQ_VINSP) && !a.vo2 && !a.vaire && !a.vinsp && !a.piloto && a.buzzer);
  assert(e.eventos()&EV_VINSP);assert(!e.eventos());
  a=orden();e.muestra(106,3160,NAN,false,350,true,a);assert(e.estado()&EQ_VINSP);
  a=orden();a.vinsp=1;e.muestra(107,3170,39,true,350,true,a);assert(!a.vinsp && (e.estado()&EQ_VINSP));
  a=orden();e.muestra(108,3180,36,true,350,true,a);assert(!(e.estado()&EQ_VINSP));
  e.iniciar(0,false);
  for(unsigned k=0;k<9;k++){a=orden();e.muestra(k,3000+10*k,0,true,350,false,a);assert(!(e.estado()&EQ_VALV));}
  a=orden();e.muestra(9,3090,0,true,350,false,a);assert(e.estado()&EQ_VALV);
  e.nuevaSesion();a=orden();e.muestra(0,3100,0,true,350,false,a);assert(e.estado()&EQ_VALV);
  a=orden();e.muestra(1,3110,0,true,350,true,a);assert(!(e.estado()&EQ_VALV));
  e.iniciar(0,false);e.servicio(10,false,false);e.servicio(59,false,false);assert(!(e.estado()&EQ_APAGADO));
  e.servicio(60,false,false);assert((e.estado()&EQ_APAGADO) && !e.permiteVentilar());
  e.confirmar(1);e.servicio(61,false,false);assert(!e.retener());
  e.iniciar(0,false);e.servicio(10,false,true);e.servicio(60,false,true);
  assert((e.estado()&EQ_ESPERA_FIN) && e.permiteVentilar());
  e.confirmar(1);e.servicio(40000,false,true);assert(e.retener());
  e.confirmar(2);e.servicio(40001,false,false);assert(!e.retener());
  e.iniciar(0,true,false);e.confirmar(1);e.servicio(40000,false,false);assert(e.retener());
  a=orden();e.aplicar(a);assert(a.buzzer);e.nuevaSesion();assert(e.estado()&EQ_WATCHDOG);
  e.servicio(40010,true,false);e.servicio(40060,true,false);assert(!(e.estado()&EQ_APAGADO) && e.retener());
  e.confirmar(3);assert(e.permiteVentilar()); // cancelacion invalida comandos tardios
  e.iniciar(0xffffff00UL,false,false);
  e.servicio((uint32_t)(0xffffff00UL+29999),false,false);assert(e.retener());
  e.servicio((uint32_t)(0xffffff00UL+30000),false,false);assert(!e.retener());
  AlarmaPawAlta paw;CambioPawAlta c{};assert(paw.equipo(2,true,38,350,c) && c.activa);
  ResumenRespiracion r{};r.cicloContinuo=true;r.pico=30;r.tick=300;
  assert(!paw.actualizar(r,350,c) && paw.activa());
  assert(!paw.equipo(301,false,30,350,c));r.tick=600;
  assert(!paw.actualizar(r,350,c));r.tick=900;assert(paw.actualizar(r,350,c) && !c.activa);
  // UART v2: B es solo heartbeat; Q/F llevan secuencia y CRC del snapshot vigente.
  EstadoProcesamiento st{};const uint16_t params[6]={400,200,20,150,350,100};
  for(unsigned i=0;i<6;i++)st.parametros[i]=params[i];
  st.watchdog=EQ_APAGADO|EQ_ESPERA_FIN;
  for(char tipo: {'B','Q','F'}) {
    EnlaceProcesamiento l;l.iniciar(0);assert(l.iniciarEnvio(0,st));uint8_t tx[28],b;
    for(unsigned i=0;i<28;i++){assert(l.siguienteByte(b));tx[i]=b;}l.finalizarEnvio(0);assert(validarEstado(tx));
    uint8_t hb[11];codificarHeartbeat(hb,tx);hb[2]=tipo;uint16_t crc=crcProcesamiento(hb,9);hb[9]=crc;hb[10]=crc>>8;
    for(uint8_t x:hb)l.recibir(x,1,st);
    assert(l.extraerComandos()==(tipo=='Q' ? 1:tipo=='F' ? 2:0));assert(!l.extraerComandos());
    for(uint8_t x:hb)l.recibir(x,2,st);
    assert(!l.extraerComandos());
  }
  // Ningun comando se aplica si no acredita CRC, secuencia, vigencia y contexto.
  for(unsigned fallo=0;fallo<7;fallo++) {
    EnlaceProcesamiento l;l.iniciar(0);assert(l.iniciarEnvio(0,st));uint8_t tx[28],b;
    for(unsigned i=0;i<28;i++){assert(l.siguienteByte(b));tx[i]=b;}l.finalizarEnvio(0);
    uint8_t hb[11];codificarHeartbeat(hb,tx);hb[2]='F';
    EstadoProcesamiento actual=st;unsigned tiempo=1;
    if(fallo==1)hb[3]^=1; // secuencia incorrecta
    if(fallo==2)hb[7]^=1; // snapshot incorrecto
    if(fallo==3)actual.revision++;
    if(fallo==4)actual.watchdog=0;
    if(fallo==5)actual.watchdog=EQ_APAGADO; // FIN fuera de ESPERA_FIN
    if(fallo==6)tiempo=61; // respuesta fuera de los60ms
    uint16_t crc=crcProcesamiento(hb,9);hb[9]=crc;hb[10]=crc>>8;
    if(fallo==0)hb[10]^=1;
    for(uint8_t x:hb)l.recibir(x,tiempo,actual);
    assert(!l.extraerComandos());
  }
  puts("OK: VINSP3ticks, V_VALV3s/10ticks, apagado ACK/FIN/30s, cancelacion, wrap, watchdog persistente, PAW_ALTA y UART v2");
}
