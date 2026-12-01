#include "optimizacion_tamano.h"
#include "alarma_paw_baja.h"
#include <math.h>
void AlarmaPawBaja::reiniciar() { *this=AlarmaPawBaja{}; }
void AlarmaPawBaja::comenzar(int peep) {
  const int previa=ref;
  if(anterior && peep!=anterior) {
    ref=peep<anterior ? peep : anterior;
    transicion=2; buenas=compensadas=0;
  } else if(!transicion) ref=peep;
  anterior=peep;bajas=0;fallo=false;
  if(ref!=previa)bajasContinuas=0;
}
bool __attribute__((noinline)) AlarmaPawBaja::cambiar(uint32_t tick,bool estado,float valor,CambioPawBaja &c) {
  if(estado==encendida)return false;
  encendida=estado;buenas=0;
  c={tick,estado,lroundf(valor*10),ref-30};return true;
}
bool AlarmaPawBaja::muestra(uint32_t tick,float p,bool cerrada,CambioPawBaja &c,bool continua) {
  if(!continua || !isfinite(p)) {bajas=bajasContinuas=0;return false;}
  const bool baja=p<ref*.1f-3;
  bajas=cerrada && baja ? (bajas<50 ? bajas+1 : 50) : 0;
  // Respaldo de2s: los pulsos R6 y el comienzo de otra respiracion no deben
  // ocultar una presion baja persistente. La recuperacion sigue siendo2 ciclos.
  if(p>=ref*.1f-1)bajasContinuas=0;
  else if(baja || bajasContinuas) {
    if(bajasContinuas<200)++bajasContinuas;
  }
  if(bajas<50 && bajasContinuas<200)return false;
  fallo=true;return cambiar(tick,true,p,c);
}
bool AlarmaPawBaja::terminar(uint32_t tick,float pico,bool compensada,bool valido,CambioPawBaja &c) {
  bajas=0;
  if(!valido) {bajasContinuas=buenas=compensadas=0;falloPrevio=true;return false;}
  falloPrevio=fallo || pico<ref*.1f+3;
  compensadas=compensada ? (compensadas<3 ? compensadas+1 : 3) : 0;
  bool siguiente=encendida;
  if(falloPrevio || compensadas>=3) siguiente=true;
  else if(encendida) {
    buenas=!compensada ? buenas+1 : 0;
    if(buenas>=2)siguiente=false;
  }
  const bool cambio=cambiar(tick,siguiente,pico,c);
  if(transicion)--transicion;
  return cambio;
}
