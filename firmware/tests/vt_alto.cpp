#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "../firmware_base/alarma_vt_alto.h"
int main() {
 AlarmaVtAlto a;CambioVtAlto c{};ResumenRespiracion r{};r.cicloContinuo=r.vteValido=true;
 auto paso=[&](unsigned t,float v,int vt=400){r.tick=t;r.vte=v;return a.actualizar(r,vt,c);};
 for(unsigned k=1;k<=5;k++) assert(!paso(k,600));
 assert(!paso(6,600));assert(!paso(6,600));assert(paso(7,600));assert(a.activa());
 assert(c.valor==600 && c.limite==480);
 assert(!paso(8,460));assert(!paso(9,440));assert(paso(10,440));assert(!a.activa());
 assert(!paso(11,600));r.vteValido=false;assert(!paso(12,0));r.vteValido=true;
 assert(!paso(13,600));assert(paso(14,600));r.vteValido=false;assert(!paso(15,0));assert(a.activa());r.vteValido=true;
 assert(!paso(16,NAN));assert(!paso(17,-1));assert(a.activa());
 assert(!paso(18,400));r.cicloContinuo=false;assert(!paso(19,400));r.cicloContinuo=true;
 assert(!paso(20,400));assert(paso(21,400));
 assert(!paso(22,600));assert(!paso(23,600,500));assert(!a.activa());
 // Sin nueva ventana ciega por cambio: 601>600 dos veces confirma.
 assert(!paso(24,601,500));assert(paso(25,601,500));
 a.reiniciar();assert(!a.activa());
 for(unsigned k=1;k<=5;k++) assert(!paso(k,600));
 assert(!paso(6,480));assert(!paso(7,480));assert(!a.activa());
 puts("OK: VT_ALTO 5 ciclos iniciales, 2/2, histeresis, invalidez, duplicados, cambios y reinicio");
}
