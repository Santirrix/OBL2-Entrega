#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "../firmware_base/alarma_paw_baja.h"
int main() {
 AlarmaPawBaja a; CambioPawBaja c{};
 for(unsigned k=0;k<30;k++) assert(a.actualizar(k,0,150,true,false,c)==(k==29));
 assert(a.activa());
 // Ni invalidez ni inhibicion ni parametro nuevo inventan recuperacion.
 assert(!a.actualizar(30,NAN,150,true,false,c));
 assert(!a.actualizar(31,15,150,false,false,c));
 assert(!a.actualizar(32,15,100,true,false,c));
 assert(a.activa());
 for(unsigned k=33;k<131;k++) assert(!a.actualizar(k,15,100,true,false,c));
 assert(a.actualizar(131,15,100,true,false,c));assert(!a.activa());
 a.reiniciar(); assert(!a.activa());
 for(unsigned k=0;k<100;k++) assert(!a.actualizar(k,0,150,false,false,c));
 // Banda de regimen: 10cm es bajo para PEEP15, aun con ciclo completo.
 for(unsigned k=100;k<130;k++) assert(a.actualizar(k,10,150,true,true,c)==(k==129));
 puts("OK: PAW_BAJA invalidez, inhibicion, cambio de PEEP, recuperacion y reinicio");
}
