#include "equipo_hal/Arduino.h"
#include "../firmware_base/protecciones_equipo.h"
#include "../firmware_base/configuracion.h"
#include "../firmware_base/firmware_base.ino"
#include <stdio.h>
bool consultoWd=false;int gpioEquipo[20]={};
static bool wd=false,com=false,vent=true;static unsigned long reloj=0;
unsigned long millis(){return reloj;}
bool reinicioPorWatchdog(){consultoWd=true;return wd;}
bool comFallaActiva(){return com;}
bool ventilacionIniciada(){return vent;}
void iniciarSupervision(){assert(gpioEquipo[13]==1 && consultoWd);}
void iniciarSesion(){assert(gpioEquipo[13]==1 && gpioEquipo[7]==(wd ? 1:0));}
void alimentarWatchdog(){}
void atenderSesion(){}
int main(){
  setup();assert(gpioEquipo[7]==0 && gpioEquipo[13]==1);
#if ENSAYO_EQUIPO
  prepararEntradaEquipo(3);reloj=10;atenderProteccionesEquipo();reloj=60;atenderProteccionesEquipo();
  assert(gpioEquipo[7]==1 && gpioEquipo[13]==1);
  prepararEntradaEquipo(1);reloj=100;atenderProteccionesEquipo();reloj=150;atenderProteccionesEquipo();assert(gpioEquipo[7]==0);
#else
  prepararEntradaEquipo(31);reloj=10;atenderProteccionesEquipo();reloj=40000;atenderProteccionesEquipo();
  assert(gpioEquipo[7]==0 && gpioEquipo[13]==1 && protecciones.estado()==0 && rielValvulasPresente());
#endif
  buzzerBaseEquipo(true);atenderProteccionesEquipo();assert(gpioEquipo[7]==1);
  buzzerBaseEquipo(false);com=true;atenderProteccionesEquipo();assert(gpioEquipo[7]==1);
  com=false;atenderProteccionesEquipo();assert(gpioEquipo[7]==0);
  wd=true;consultoWd=false;setup();assert(gpioEquipo[7]==1);atenderProteccionesEquipo();assert(gpioEquipo[7]==1);
  puts("OK: D13 antes de UART, causa watchdog antes de D7, buzzer temprano y OR de causas/cancelacion");
}
