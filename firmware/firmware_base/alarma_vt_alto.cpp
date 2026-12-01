#include "optimizacion_tamano.h"
#include "alarma_vt_alto.h"
#include <math.h>
void AlarmaVtAlto::reiniciarPersistencias() { altos=buenos=0; }
void AlarmaVtAlto::reiniciar() {
 encendida=hayTick=false;ultimo=0;anterior=0;ciclos=0;reiniciarPersistencias();
}
bool AlarmaVtAlto::actualizar(const ResumenRespiracion &r,int vt,CambioVtAlto &c,bool inhibir) {
 if(hayTick && r.tick<=ultimo) return false;
 hayTick=true;ultimo=r.tick;
 if(anterior!=vt) reiniciarPersistencias();
 anterior=vt;
 // Ventana inicial unica por sesion: cinco resumenes de ciclos completos.
 if(ciclos<5) { ++ciclos;reiniciarPersistencias();return false; }
 if(!r.cicloContinuo || !r.vteValido || !isfinite(r.vte) || r.vte<0 || vt<=0) {
  reiniciarPersistencias();return false;
 }
 const float limite=1.2f*vt, recuperado=1.1f*vt;
 if(!encendida) {
  buenos=0;altos=!inhibir && r.vte>limite ? altos+1 : 0;
  if(altos<2) return false;
  encendida=true;reiniciarPersistencias();
 } else {
  altos=0;buenos=r.vte<=recuperado ? buenos+1 : 0;
  if(buenos<2) return false;
  encendida=false;reiniciarPersistencias();
 }
 c={r.tick,encendida,lroundf(r.vte),lroundf(encendida ? limite : recuperado)};
 return true;
}
