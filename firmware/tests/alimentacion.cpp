#include <assert.h>
#include <stdio.h>
#include "../firmware_base/alarma_alimentacion.h"

int main() {
  AlarmaAlimentacion a;
  CambioAlimentacion c{};
  auto paso=[&](unsigned k,int din,long dt=10){return a.actualizar(k,din,dt,c);};
  for(unsigned k=0;k<10;k++)assert(!paso(k,0));
  assert(paso(10,0) && a.activa() && c.tick==10 && c.valor==0);
  for(unsigned k=11;k<100;k++)assert(!paso(k,0));
  // Otros bits activos no representan presencia del bit0.
  assert(!paso(100,254) && a.activa());
  for(unsigned k=101;k<201;k++)assert(!paso(k,255));
  assert(paso(201,255) && !a.activa() && c.valor==1);
  a.reiniciar();
  for(unsigned k=0;k<100;k++)assert(!paso(k,(k%10)==9 ? 1 : 0));
  assert(!a.activa());
  // Duplicados no acumulan tiempo; huecos reinician persistencia.
  assert(!paso(100,2));
  for(int i=0;i<100;i++)assert(!paso(100,2));
  assert(!paso(200,2));
  for(unsigned k=201;k<210;k++)assert(!paso(k,2));
  assert(paso(210,2) && a.activa());
  // Entrada invalida no resuelve ni suma recuperacion.
  for(unsigned k=211;k<260;k++)assert(!paso(k,1));
  assert(!paso(260,256) && a.activa());
  for(unsigned k=261;k<361;k++)assert(!paso(k,1));
  assert(paso(361,1) && !a.activa());
  a.reiniciar();
  for(unsigned k=0;k<4;k++)assert(!paso(k,0,30));
  assert(paso(4,0,30)); // Nunca confirmar antes de 100 ms.
  a.reiniciar();
  assert(!paso(0,0,0) && !a.activa());
  assert(!paso(0,-1) && !a.activa());
  for(unsigned k=1;k<11;k++)assert(!paso(k,0));
  assert(paso(11,0));
  a.reiniciar();
  assert(!a.activa());
  puts("OK: ALIM 100ms/1s, bit0, rebotes, huecos, duplicados, invalidez, dt y nueva sesion");
}
