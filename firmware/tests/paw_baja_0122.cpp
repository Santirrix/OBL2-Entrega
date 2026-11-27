#include "../firmware_base/alarma_paw_baja.h"
#include <cassert>
#include <cmath>
#include <cstdio>

int main() {
  AlarmaPawBaja a; CambioPawBaja c{};
  a.comenzar(50);
  // La regla original conserva el limite estricto y los50 ticks cerrada.
  for(unsigned k=0;k<250;k++)assert(!a.muestra(k,2,true,c));
  for(unsigned k=0;k<49;k++)assert(!a.muestra(k,1.99f,true,c));
  assert(a.muestra(49,1.99f,true,c) && c.activa);
  a.reiniciar();a.comenzar(50);
  // Pulsos R6: presion baja intercalada con picos de3.8, sin recuperar PEEP-1.
  for(unsigned k=0;k<199;k++) {
    if(k==100)a.comenzar(50); // No olvidar la caida al cruzar una respiracion.
    assert(!a.muestra(k,k%2 ? 3.8f:0.0f,k%2==0,c));
  }
  assert(a.muestra(199,3.8f,false,c) && c.activa && c.tick==199);
  for(unsigned k=200;k<400;k++)assert(!a.muestra(k,0,false,c)); // Sin L duplicada.
  assert(!a.terminar(499,0,true,true,c));
  a.comenzar(50);assert(!a.terminar(999,10,false,true,c));
  a.comenzar(50);assert(a.terminar(1499,10,false,true,c) && !c.activa);
  // Una recuperacion a PEEP-1 corta la persistencia, aun con la valvula abierta.
  a.reiniciar();a.comenzar(100);
  for(unsigned k=0;k<199;k++)assert(!a.muestra(k,6,false,c));
  assert(!a.muestra(199,9,false,c));
  for(unsigned k=200;k<399;k++)assert(!a.muestra(k,6,false,c));
  assert(a.muestra(399,6,false,c));
  // No inventar continuidad sobre un hueco, dato invalido o ciclo descartado.
  for(unsigned modo=0;modo<3;modo++) {
    a.reiniciar();a.comenzar(100);
    for(unsigned k=0;k<199;k++)assert(!a.muestra(k,6,false,c));
    if(modo==0)assert(!a.muestra(300,6,false,c,false));
    if(modo==1)assert(!a.muestra(199,NAN,false,c));
    if(modo==2)assert(!a.terminar(199,20,false,false,c));
    for(unsigned k=400;k<599;k++)assert(!a.muestra(k,6,false,c));
    assert(a.muestra(599,6,false,c));
  }
  // PEEP cambiada: respetar la referencia menor y reiniciar si cambia efectiva.
  a.reiniciar();a.comenzar(100);
  for(unsigned k=0;k<199;k++)assert(!a.muestra(k,6,false,c));
  a.comenzar(50);assert(a.referencia()==50);
  assert(!a.muestra(200,3,false,c));
  a.reiniciar();assert(!a.activa());
  puts("OK: PAW_BAJA50cerrada/200continuos, R6, histeresis, ciclos, datos invalidos, PEEP y recuperacion2ciclos");
}
