#include "optimizacion_tamano.h"
#include "alarmas_fio2.h"
#include <math.h>
static bool __attribute__((noinline)) transcurrio(uint32_t delta,long dt,uint16_t ms) {
 return delta >= ((uint32_t)ms+(uint32_t)dt-1)/(uint32_t)dt;
}
void __attribute__((noinline)) AlarmasFio2::persistencias() {
 alta.hayDesvio=alta.hayRecuperacion=baja.hayDesvio=baja.hayRecuperacion=false;
}
void AlarmasFio2::reiniciar() {
 alta=Estado{};baja=Estado{};iniciada=armada=hayEstable=false;
 ultimo=origen=estable=0;anterior=0;
}
void AlarmasFio2::actualizar(uint32_t tick,float valor,bool valido,int f,bool gas,long dt,ResultadoFio2 &r) {
 r.cantidad=0;r.suprimioActiva=false;
 if(dt<=0 || (iniciada && tick<=ultimo))return;
 const bool continuo=!iniciada || tick-ultimo==1;
 if(!iniciada || anterior!=f) {
  origen=tick;armada=false;hayEstable=false;persistencias();anterior=f;
 }
 iniciada=true;ultimo=tick;
 if(!continuo){persistencias();hayEstable=false;}
 // La calidad electrica se recibe por separado: cero crudo es una lectura,
 // no se transforma un dato invalido en cero. El limite evita overflow de L.
 valido=valido && fabsf(valor)<2147483520.0f;
 if(f<21 || f>100){persistencias();hayEstable=false;return;}
 // Tras volver a disponer de ambos gases, rearmar con el mismo criterio de
 // estabilizacion inicial. Las alarmas ya activas siguen su recuperacion2s.
 if(gas){origen=tick;armada=hayEstable=false;}
 if(!gas && valido && fabsf(valor-f)<=3) {
  if(!hayEstable){estable=tick;hayEstable=true;}
  if(transcurrio(tick-estable,dt,3000))armada=true;
 } else hayEstable=false;
 if(transcurrio(tick-origen,dt,60000))armada=true;
 for(uint8_t i=0;i<2;i++) {
  const bool esAlta=i==0;Estado &e=esAlta ? alta:baja;
  const int disparo=f+(esAlta ? 5 : -5),recuperado=f+(esAlta ? 3 : -3);
  bool cambio=false;
  if(!valido) {e.hayDesvio=e.hayRecuperacion=false;}
  else if(e.activa) {
   e.hayDesvio=false;
   const bool recupera=esAlta ? valor<=recuperado : valor>=recuperado;
   if(!recupera)e.hayRecuperacion=false;
   else {
    if(!e.hayRecuperacion){e.recuperacion=tick;e.hayRecuperacion=true;}
    if(transcurrio(tick-e.recuperacion,dt,2000)){e.activa=false;cambio=true;e.hayRecuperacion=false;}
   }
  } else {
   e.hayRecuperacion=false;
   const bool desviada=armada && !gas && (esAlta ? valor>disparo : valor<disparo);
   if(!desviada)e.hayDesvio=false;
   else {
    if(!e.hayDesvio){e.desvio=tick;e.hayDesvio=true;}
    if(transcurrio(tick-e.desvio,dt,10000)){e.activa=true;cambio=true;e.hayDesvio=false;}
   }
  }
  if(cambio) {
   r.cambios[r.cantidad++]={tick,valido ? lroundf(valor) : 0,
      e.activa ? disparo : recuperado,esAlta,e.activa,false,valido};
  }
 }
}
