#include "optimizacion_tamano.h"
#include "alarma_peep_baja.h"
#include <math.h>
void AlarmaPeepBaja::reiniciarPersistencias() { bajas=buenas=0; }
void AlarmaPeepBaja::reiniciar() {
 encendida=hayTick=false; ultimo=0; anterior=0; reiniciarPersistencias();
}
bool AlarmaPeepBaja::actualizar(const ResumenRespiracion &r,int peep,bool pawBaja,CambioPeepBaja &c) {
 if(hayTick && r.tick<=ultimo) return false;
 hayTick=true;ultimo=r.tick;
 if(anterior!=peep) reiniciarPersistencias();
 anterior=peep;
 if(!r.cicloContinuo || !isfinite(r.peep) || peep<=0) {
  reiniciarPersistencias();return false;
 }
 const float p=peep/10.0f;
 const float bajo=p-3;
 const float recuperado=bajo;
 if(!encendida) {
  buenas=0;
  bajas=!pawBaja && r.peep<bajo ? bajas+1 : 0;
  if(bajas<2) return false;
  encendida=true;reiniciarPersistencias();
 } else {
  bajas=0;
  buenas=r.peep>=recuperado ? buenas+1 : 0;
  if(buenas<2) return false;
  encendida=false;reiniciarPersistencias();
 }
 c={r.tick,encendida,lroundf(r.peep*10),lroundf((encendida ? bajo : recuperado)*10)};
 return true;
}
