#include "optimizacion_tamano.h"
#include "alarma_alimentacion.h"
#include "configuracion.h"

void AlarmaAlimentacion::reiniciar() {
  iniciada=encendida=pendiente=false;
  entradaAnterior=true;
  ultimo=desde=0;
}

bool AlarmaAlimentacion::actualizar(uint32_t tick,int din,long dt,CambioAlimentacion &cambio) {
  if(dt<=0 || (iniciada && tick<=ultimo))return false;
  const bool continuo=!iniciada || tick-ultimo==1;
  iniciada=true;
  ultimo=tick;
  // din es una mascara de 8 bits; los demas bits no representan alimentacion.
  if(!continuo || din<0 || din>255)pendiente=false;
  if(din<0 || din>255)return false;
  const bool presente=(din & 1)!=0;
  if(presente==!encendida) {
    pendiente=false;
    return false;
  }
  if(!pendiente || presente!=entradaAnterior) {
    desde=tick;
    entradaAnterior=presente;
    pendiente=true;
  }
  const uint32_t ms=MODO_INGENIERIA ? (encendida ? 1000u : 100u) : 1000u;
  const uint32_t necesarios=(ms+(uint32_t)dt-1)/(uint32_t)dt;
  if(tick-desde<necesarios)return false;
  encendida=!presente;
  pendiente=false;
  cambio={tick,encendida,(uint8_t)(presente ? 1 : 0)};
  return true;
}
