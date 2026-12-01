#include "optimizacion_tamano.h"
#include "alarma_vt_bajo.h"
#include <math.h>
void AlarmaVtBajo::reiniciarPersistencias() { bajos=buenos=0; }
void AlarmaVtBajo::reiniciar() {
 encendida=hayTick=false;ultimo=0;anterior=0;ciclos=0;reiniciarPersistencias();
}
bool AlarmaVtBajo::actualizar(const ResumenRespiracion &r,int vt,bool inhibida,CambioVtBajo &c) {
 if(hayTick && r.tick<=ultimo) return false;
 hayTick=true;ultimo=r.tick;
 if(anterior!=vt) reiniciarPersistencias();
 anterior=vt;
 // Ventana inicial unica por sesion: cinco resumenes de ciclos completos.
 if(ciclos<5) { ++ciclos;reiniciarPersistencias();return false; }
 if(!r.cicloContinuo || !r.vteValido || !isfinite(r.vte) || r.vte<0 || vt<=0) {
  reiniciarPersistencias();return false;
 }
 const float limite=.8f*vt, recuperado=.9f*vt;
 if(!encendida) {
  buenos=0;bajos=!inhibida && r.vte<limite ? bajos+1 : 0;
  if(bajos<2) return false;
  encendida=true;reiniciarPersistencias();
 } else {
  bajos=0;buenos=r.vte>=recuperado ? buenos+1 : 0;
  if(buenos<2) return false;
  encendida=false;reiniciarPersistencias();
 }
 c={r.tick,encendida,lroundf(r.vte),lroundf(encendida ? limite : recuperado)};
 return true;
}
