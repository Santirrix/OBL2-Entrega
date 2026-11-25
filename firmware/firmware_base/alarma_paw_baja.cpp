#include "alarma_paw_baja.h"
#include <math.h>
void AlarmaPawBaja::reiniciar() { *this=AlarmaPawBaja{}; }
void AlarmaPawBaja::comenzar(int peep) {
  if(anterior && peep!=anterior) {
    ref=peep<anterior ? peep : anterior;
    transicion=2; buenas=compensadas=0;
  } else if(!transicion) ref=peep;
  anterior=peep;bajas=0;fallo=false;
}
bool AlarmaPawBaja::cambiar(uint32_t tick,bool estado,float valor,CambioPawBaja &c) {
  if(estado==encendida)return false;
  encendida=estado;buenas=0;
  c={tick,estado,lroundf(valor*10),ref-30};return true;
}
bool AlarmaPawBaja::muestra(uint32_t tick,float p,bool cerrada,CambioPawBaja &c) {
  bajas=cerrada && p<ref*.1f-3 ? (bajas<50 ? bajas+1 : 50) : 0;
  if(bajas<50)return false;
  fallo=true;return cambiar(tick,true,p,c);
}
bool AlarmaPawBaja::terminar(uint32_t tick,float pico,bool compensada,bool valido,CambioPawBaja &c) {
  bajas=0;
  if(!valido) {buenas=compensadas=0;falloPrevio=true;return false;}
  falloPrevio=fallo || pico<ref*.1f+3;
  compensadas=compensada ? (compensadas<3 ? compensadas+1 : 3) : 0;
  bool cambio=false;
  if(falloPrevio || compensadas>=3) cambio=cambiar(tick,true,pico,c);
  else if(encendida) {
    buenas=!compensada ? buenas+1 : 0;
    if(buenas>=2)cambio=cambiar(tick,false,pico,c);
  }
  if(transicion)--transicion;
  return cambio;
}
