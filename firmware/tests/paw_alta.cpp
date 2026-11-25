#include <assert.h>
#include <math.h>
#include <iostream>
#include "../firmware_base/alarma_paw_alta.h"

static ResumenRespiracion resumen(unsigned tick, bool corte, bool continuo=true) {
  ResumenRespiracion r{};
  r.tick=tick;
  r.pico=34.4f;
  r.cicloContinuo=continuo;
  r.bloqueoPreventivo=true;
  r.cortePresion=corte;
  r.motivoFinEntrega=corte ? FIN_PRESION : FIN_OBJETIVO;
  return r;
}

int main() {
  AlarmaPawAlta a;
  CambioPawAlta c{};
  assert(!a.actualizar(resumen(0,true),350,c));
  assert(!a.actualizar(resumen(0,true),350,c)); // Duplicado no suma.
  assert(a.actualizar(resumen(300,true),350,c));
  assert(c.activa && c.tick==300 && c.pico_x10==344 && c.limite_x10==350);
  for (unsigned i=2;i<100;++i) assert(!a.actualizar(resumen(i*300,true),350,c));
  assert(a.activa()); // Sin spam por seguir cortando.
  assert(!a.actualizar(resumen(30000,false),350,c));
  assert(!a.actualizar(resumen(30300,true),350,c)); // Interrumpe recuperacion.
  assert(!a.actualizar(resumen(30600,false),350,c));
  assert(a.actualizar(resumen(30900,false),350,c));
  assert(!c.activa && !a.activa() && c.tick==30900);
  assert(!a.actualizar(resumen(31200,false),350,c));

  a.reiniciar();
  assert(!a.actualizar(resumen(0,true),350,c));
  assert(!a.actualizar(resumen(300,false),350,c));
  assert(!a.actualizar(resumen(600,true),350,c));
  assert(!a.activa()); // Dos cortes separados no activan.
  assert(!a.actualizar(resumen(900,false),350,c));
  assert(!a.actualizar(resumen(1200,false),350,c)); // Solo preventivos.

  a.reiniciar();
  assert(!a.actualizar(resumen(0,true),350,c));
  assert(!a.actualizar(resumen(300,true,false),350,c)); // Invalido rompe secuencia.
  assert(!a.actualizar(resumen(600,true),350,c));
  assert(a.actualizar(resumen(900,true),350,c));
  assert(!a.actualizar(resumen(1200,false),350,c));
  auto invalido=resumen(1500,false); invalido.pico=NAN;
  assert(!a.actualizar(invalido,350,c) && a.activa());
  assert(!a.actualizar(resumen(1800,false),350,c));
  assert(a.actualizar(resumen(2100,false),350,c) && !a.activa());

  a.reiniciar();
  assert(!a.actualizar(resumen(0,true),350,c));
  assert(!a.actualizar(resumen(300,true),360,c)); // Cambio de Plim rompe persistencia.
  assert(a.actualizar(resumen(600,true),360,c));
  assert(!a.actualizar(resumen(900,false),370,c) && a.activa());
  assert(a.actualizar(resumen(1200,false),370,c) && !a.activa());

  a.reiniciar();
  auto saturado=resumen(0,true); saturado.vtiValido=saturado.vteValido=false;
  assert(!a.actualizar(saturado,350,c));
  saturado.tick=300;
  assert(a.actualizar(saturado,350,c)); // Flujo invalido no borra una proteccion de presion.
  a.reiniciarPersistencias();
  assert(a.activa());
  assert(!a.actualizar(resumen(600,false),350,c));
  assert(a.actualizar(resumen(900,false),350,c));
  a.reiniciar();
  assert(!a.activa() && !a.actualizar(resumen(0,true),350,c));
  std::cout<<"OK: PAW_ALTA 2 cortes/2 sin corte, sin duplicados, invalidez, cambios y reinicio\n";
}
