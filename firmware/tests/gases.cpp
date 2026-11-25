#include <assert.h>
#include <stdio.h>
#include "../firmware_base/gestion_gases.h"
static Actuadores pedir(unsigned linea,bool insp=false){Actuadores a{};a.vaire=linea==1;a.vo2=linea==2;a.vinsp=insp;return a;}
int main(){
 GestionGases g;g.reiniciar(10);CambioGas c{};DiagnosticoGas d{};Actuadores a;
 auto paso=[&](unsigned k,long p,unsigned l=2,bool insp=false){a=pedir(l,insp);g.paso(k,p,a);assert(!(a.vo2&&a.vaire));};
 paso(0,1000,1);paso(1,1057,1);paso(2,1114,2);assert(g.estado(1)==GAS_NORMAL);
 paso(3,1168);paso(4,1222);assert(g.estado(2)==GAS_NORMAL && !g.activa());
 paso(5,1222);assert(!g.activa());paso(6,1222);assert(g.estado(2)==GAS_BLOQUEADA);
 assert(a.vaire && !a.vo2 && g.extraerCambio(c) && c.activa && c.linea==2);
 paso(7,1279);paso(8,1336);assert(!g.extraerCambio(c));
 // Sondeo de bloqueada a30s desde su ultima apertura, con confirmacion inmediata.
 paso(3005,1400);assert(a.vo2 && !a.vaire);
 paso(3006,1454);assert(a.vo2);paso(3007,1508);
 assert(g.estado(2)==GAS_NORMAL && g.extraerCambio(c) && !c.activa && c.linea==2);
 // Degradada sigue usandose; banda70..90 no resuelve.
 paso(3008,1535);paso(3009,1562);assert(g.estado(2)==GAS_DEGRADADA);
 assert(g.extraerCambio(c) && c.activa);paso(3010,1605);assert(a.vo2);paso(3011,1648);assert(g.activa());
 paso(3012,1702);paso(3013,1756);assert(!g.activa());assert(g.extraerCambio(c)&&!c.activa);
 // Dos lineas falladas: una alarma global, sin resolucion al recuperarse solo una.
 paso(3014,1756);paso(3015,1756);assert(g.extraerCambio(c)&&c.activa&&c.linea==2);
 paso(3016,1756);paso(3017,1756);assert(g.estado(1)==GAS_BLOQUEADA && !g.extraerCambio(c));
 assert(!a.vo2 && !a.vaire);
 paso(6014,1700,0,true);assert(!a.vo2 && !a.vaire);assert(g.extraerDiagnostico(d)&&d.demora);
 // Sin uso: no inventar un ratio; a30s sondea y confirma ambas lineas.
 g.reiniciar(10);paso(0,3000,0);paso(2999,3000,0);assert(g.estado(1)==GAS_SIN_VERIFICAR && !g.activa());
 paso(3000,3000,0);assert(a.vaire);paso(3001,3057,0);assert(a.vaire);
 paso(3002,3114,0);assert(g.estado(1)==GAS_NORMAL && a.vo2);
 paso(3003,3168,0);paso(3004,3222,0);assert(g.estado(2)==GAS_NORMAL && !g.activa());
 // Inspiracion previa abierta: caida de reservorio no es prueba de falla de gas.
 g.reiniciar(10);paso(0,1000,2,true);paso(1,900,2,true);paso(2,800,2,true);assert(!g.activa());
 // Hueco e invalidez rompen confirmacion; no reinician alarma ya activa.
 g.reiniciar(10);paso(0,1000);paso(1,1000);paso(3,1000);assert(!g.activa());
 paso(4,1000);assert(!g.activa());paso(5,1000);assert(g.activa());paso(6,6000);assert(g.activa()&&!a.vo2&&!a.vaire);paso(7,0);assert(g.activa()&&!a.vo2&&!a.vaire);
 // dt20ms duplica la referencia, no crea una degradacion falsa.
 g.reiniciar(20);paso(0,1000,1);paso(1,1114,1);paso(2,1228,1);assert(g.estado(1)==GAS_NORMAL);
 puts("OK: GAS 70/30/90, atribucion previa, dos muestras, bloqueo/fallback, sondeos30s, dt, invalidez y global");
}
