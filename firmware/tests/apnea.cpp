#include <assert.h>
#include <stdio.h>
#include "../firmware_base/alarma_apnea.h"
int main(){
 AlarmaApnea a;CambioApnea c{};
 for(unsigned k=0;k<1000;k++)assert(!a.actualizar(k,false,false,300,10,c));
 a.reiniciar();for(unsigned k=0;k<=450;k++)assert(a.actualizar(k,true,false,300,10,c)==(k==450));
 assert(a.activa() && c.valor==45 && c.limite==45);
 for(unsigned k=451;k<=1100;k++)assert(a.actualizar(k,true,k==800 || k==1100,300,10,c)==(k==1100));
 assert(!a.activa() && c.valor==30);
 a.reiniciar();for(unsigned k=0;k<1800;k++)assert(!a.actualizar(k,true,k%300==0,300,10,c));
 // Inicio tardio no borra un plazo ya incumplido.
 a.reiniciar();for(unsigned k=0;k<=450;k++)assert(a.actualizar(k,true,k==450,300,10,c)==(k==450));
 assert(a.activa());assert(!a.actualizar(450,true,true,300,10,c));
 // Dos inicios demasiado proximos no resuelven.
 for(unsigned k=451;k<=1000;k++)assert(!a.actualizar(k,true,k==500 || k==510,300,10,c));
 assert(a.activa());
 // Frecuencia minima: 1.5*10s=15s.
 a.reiniciar();for(unsigned k=0;k<=1500;k++)assert(a.actualizar(k,true,false,1000,10,c)==(k==1500));
 assert(c.limite==150);
 // Cambio de periodo conserva activa y exige dos inicios separados al nuevo Tc.
 for(unsigned k=1501;k<=2100;k++)assert(a.actualizar(k,true,k==1800 || k==2100,300,10,c)==(k==2100));
 assert(!a.activa());
 a.reiniciar();for(unsigned k=0;k<=450;k++)a.actualizar(k,true,false,300,10,c);
 for(unsigned k=451;k<=500;k++)a.actualizar(k,true,k==500,300,10,c);
 assert(!a.actualizar(800,true,true,300,10,c));assert(a.activa()); // Hueco rompe recuperacion.
 a.reiniciar();assert(!a.activa());
 puts("OK: APNEA llenado, primer inicio omitido, 1.5Tc, periodicidad, tardios, cambios, huecos y reinicio");
}
