#pragma once
#include <stdint.h>
// Nunca ejecuta muestras atrasadas en rafaga ni oculta huecos de tiempo.
class PlanificadorClinico {
 public:
  void iniciar(uint32_t ahora){proximo=ahora+10000u;cuenta=0;}
  bool tomar(uint32_t ahora,uint32_t &tick,uint32_t &omitidos){
    if((int32_t)(ahora-proximo)<0)return false;
    omitidos=(ahora-proximo)/10000u;cuenta+=omitidos;tick=cuenta++;
    proximo+=(omitidos+1)*10000u;return true;
  }
  bool excedido(uint32_t ahora)const{return (int32_t)(ahora-proximo)>=0;}
 private:uint32_t proximo=0,cuenta=0;
};
