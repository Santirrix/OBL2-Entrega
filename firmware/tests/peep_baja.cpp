#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "../firmware_base/alarma_peep_baja.h"
int main() {
 AlarmaPeepBaja a; CambioPeepBaja c{}; ResumenRespiracion r{};
 r.cicloContinuo=true;r.peep=11;
 auto paso=[&](unsigned t,float p,bool inhib=false) {r.tick=t;r.peep=p;return a.actualizar(r,150,inhib,c);};
 assert(!paso(1,11));assert(paso(2,11));assert(a.activa());
 assert(!paso(3,13));assert(!paso(4,14));assert(paso(5,14));assert(!a.activa());
 assert(!paso(6,11));assert(!paso(7,11,true));assert(!paso(8,11));assert(paso(9,11));
 assert(!paso(10,0,true));assert(a.activa()); // Inhibicion no resuelve.
 assert(!paso(11,14,true));assert(paso(12,14,true)); // Recuperacion valida permitida.
 a.reiniciar();assert(!paso(1,11));assert(!paso(1,11));
 r.cicloContinuo=false;assert(!paso(2,11));r.cicloContinuo=true;
 assert(!paso(3,11));assert(!paso(4,NAN));assert(!paso(5,11));assert(paso(6,11));
 a.reiniciar();assert(!paso(1,12));assert(!paso(2,12)); // Limite estricto.
 assert(!paso(3,11));a.inhibirActivacion();assert(!paso(4,11));assert(paso(5,11));
 a.reiniciar();assert(!paso(1,11));r.tick=2;r.peep=11;
 assert(!a.actualizar(r,200,false,c));assert(!a.activa());
 puts("OK: PEEP_BAJA 2/2, histeresis, PAW_BAJA, invalidez, duplicados, cambio y reinicio");
}
