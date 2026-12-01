#include "optimizacion_tamano.h"
#include "alarma_apnea.h"
#include <math.h>
void AlarmaApnea::reiniciar() { *this=AlarmaApnea{}; }
bool AlarmaApnea::actualizar(const ResumenRespiracion &r,bool inhibir,CambioApnea &c) {
  if(hayTick && r.tick<=ultimoTick)return false;
  hayTick=true;ultimoTick=r.tick;
  if(!r.cicloContinuo || !r.vtiValido || !isfinite(r.vti)) {
    bajas=buenas=0;return false;
  }
  if(!encendida) {
    buenas=0;bajas=!inhibir && r.vti<50 ? bajas+1 : 0;
    if(bajas<2)return false;
    encendida=true;bajas=0;
  } else {
    bajas=0;buenas=r.vti>=50 ? buenas+1 : 0;
    if(buenas<2)return false;
    encendida=false;buenas=0;
  }
  c={r.tick,encendida,lroundf(r.vti),50};return true;
}
