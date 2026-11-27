#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "../firmware_base/alarma_vt_bajo.h"
int main(){
 AlarmaVtBajo a;CambioVtBajo c{};ResumenRespiracion r{};r.cicloContinuo=r.vteValido=true;
 auto paso=[&](unsigned t,float v,bool inhib=false,int vt=400){r.tick=t;r.vte=v;return a.actualizar(r,vt,inhib,c);};
 for(unsigned k=1;k<=5;k++)assert(!paso(k,200));
 assert(!paso(6,200));assert(!paso(6,200));assert(paso(7,200));assert(c.limite==320);
 assert(!paso(8,340));assert(!paso(9,360));assert(paso(10,360));assert(c.limite==360);
 assert(!paso(11,200));assert(!paso(12,200,true));assert(!paso(13,200));assert(paso(14,200));
 assert(!paso(15,200,true));assert(a.activa());assert(!paso(16,400,true));assert(paso(17,400,true));
 assert(!paso(18,200));r.vteValido=false;assert(!paso(19,0));r.vteValido=true;
 assert(!paso(20,200));assert(paso(21,200));r.vteValido=false;assert(!paso(22,0));assert(a.activa());r.vteValido=true;
 assert(!paso(23,NAN));assert(!paso(24,-1));assert(a.activa());
 assert(!paso(25,400));r.cicloContinuo=false;assert(!paso(26,400));r.cicloContinuo=true;
 assert(!paso(27,400));assert(paso(28,400));assert(!paso(29,320));assert(!paso(30,320));
 assert(!paso(31,200));a.inhibirActivacion();assert(!paso(32,200));
 assert(!paso(33,200,false,500));assert(paso(34,200,false,500)); // No nueva gracia.
 a.reiniciar();assert(!a.activa());for(unsigned k=1;k<=5;k++)assert(!paso(k,0));
 assert(!paso(6,0));assert(paso(7,0)); // Cero valido si es medido, no si VTe esta vacio.
 puts("OK: VT_BAJO 5 iniciales, 2/2, histeresis, inhibicion, invalidez, cero valido, cambio y reinicio");
}
