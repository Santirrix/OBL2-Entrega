#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "../firmware_base/alarmas_fio2.h"
int main(){
 AlarmasFio2 a;ResultadoFio2 r{};
 auto paso=[&](unsigned k,float v,bool gas=false,bool valido=true,int f=50){a.actualizar(k,v,valido,f,gas,10,r);return r.cantidad;};
 for(unsigned k=0;k<=300;k++)assert(!paso(k,50));
 assert(a.habilitada());
 for(unsigned k=301;k<1500;k++)assert(!paso(k,k>=500 ? 60 : 50));
 assert(paso(1500,60)==1 && a.altaActiva() && r.cambios[0].limite==55);
 for(unsigned k=1501;k<2200;k++)assert(!paso(k,k>=2000 ? 50 : 54));
 assert(paso(2200,50)==1 && !a.altaActiva() && r.cambios[0].limite==53);
 a.reiniciar();for(unsigned k=0;k<1500;k++)assert(!paso(k,k>=500 ? 40 : 50));
 assert(paso(1500,40)==1 && a.bajaActiva() && r.cambios[0].limite==45);
 for(unsigned k=1501;k<2200;k++)assert(!paso(k,k>=2000 ? 47 : 46));
 assert(paso(2200,47)==1 && !a.bajaActiva() && r.cambios[0].limite==47);
 // Nunca estabilizo: a60s habilita y a70s confirma el deficit.
 a.reiniciar();for(unsigned k=0;k<7000;k++)assert(!paso(k,40));
 assert(paso(7000,40)==1 && a.habilitada() && a.bajaActiva());
 // Invalidez corta la secuencia y no resuelve una activa.
 a.reiniciar();for(unsigned k=0;k<=300;k++)paso(k,50);
 for(unsigned k=301;k<=1000;k++)assert(!paso(k,60));
 assert(!paso(1001,NAN));
 for(unsigned k=1002;k<2002;k++)assert(!paso(k,60));
 assert(paso(2002,60)==1);
 assert(!paso(2003,50,false,false) && a.altaActiva());
 // GAS suprime aun sin dato valido, indicando ausencia de valor.
 assert(paso(2004,NAN,true)==1 && !a.altaActiva() && r.suprimioActiva && r.cambios[0].suprimida && !r.cambios[0].valorValido);
 for(unsigned k=2005;k<2100;k++)assert(!paso(k,60,true));
 for(unsigned k=2100;k<3100;k++)assert(!paso(k,60));
 assert(paso(3100,60)==1);
 // Cambio de consigna: no resuelve al recibir el valor; exige2s de recuperacion.
 for(unsigned k=3101;k<3301;k++)assert(!paso(k,60,false,true,70));
 assert(paso(3301,60,false,true,70)==1 && !a.altaActiva());
 // Limites de activacion estrictos, duplicados y huecos.
 a.reiniciar();for(unsigned k=0;k<=300;k++)paso(k,50);
 for(unsigned k=301;k<2000;k++)assert(!paso(k,k%2 ? 55 : 45));
 assert(!paso(2000,60));for(unsigned k=0;k<100;k++)assert(!paso(2000,60));
 assert(!paso(4000,60));for(unsigned k=4001;k<5000;k++)assert(!paso(k,60));
 assert(paso(5000,60)==1);
 a.reiniciar();assert(!a.altaActiva() && !a.bajaActiva() && !a.habilitada());
 // Medicion cero valida no es lo mismo que dato invalido.
 for(unsigned k=0;k<7000;k++)assert(!paso(k,0));
 assert(paso(7000,0)==1 && a.bajaActiva());
 puts("OK: FiO2 10s/2s, habilitacion3s/60s, histeresis, invalidez, GAS, cambios, huecos y reinicio");
}
