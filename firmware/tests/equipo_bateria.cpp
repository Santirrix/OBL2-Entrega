// Protecciones de equipo. UART3 v3 se verifica por probar_procesamiento.py.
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
  puts("OK: VINSP, riel, apagado ACK/FIN/timeout, cancelacion, wrap y persistencia watchdog");
}
