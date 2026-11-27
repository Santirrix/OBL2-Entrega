#pragma once
#include <stdint.h>
inline uint32_t deltaMcu(uint32_t inicio,uint32_t fin){return fin-inicio;}
struct VentanaTiemposMcu {
  uint32_t maximos[3]{};uint8_t n=0;
  void reiniciar(){n=0;for(uint8_t i=0;i<3;i++)maximos[i]=0;}
  bool agregar(uint32_t calculo,uint32_t a,uint32_t servicio){
    const uint32_t datos[3]={calculo,a,servicio};
    for(uint8_t i=0;i<3;i++)if(datos[i]>maximos[i])maximos[i]=datos[i];
    return ++n==100;
  }
};
