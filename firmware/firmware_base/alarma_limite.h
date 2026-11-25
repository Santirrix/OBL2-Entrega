#pragma once
#include <stdint.h>
#include <math.h>
struct CambioLimite {uint32_t tick;bool activa;long valor,limite;};
// Persistencia comun a VT alto/bajo y PEEP: misma regla de2 ciclos validos.
// noinline evita triplicar el nucleo en AVR/LTO. Sin herencia virtual.
class AlarmaLimite {
 public:
  void reiniciar(){encendida=hayTick=false;ultimo=0;anterior=0;ciclos=cuenta=0;}
  void reiniciarPersistencias(){cuenta=0;}
  void inhibirActivacion(){if(!encendida)cuenta=0;}
  bool activa()const{return encendida;}
 protected:
  bool __attribute__((noinline)) actualizarLimite(uint32_t tick,int parametro,float medida,bool valida,bool inhibida,
      float limite,float recuperado,bool alta,uint8_t espera,uint8_t escala,CambioLimite &c) {
    if(hayTick && tick<=ultimo)return false;
    hayTick=true;ultimo=tick;
    if(anterior!=parametro)cuenta=0;
    anterior=parametro;
    if(ciclos<espera){++ciclos;cuenta=0;return false;}
    if(!valida || !isfinite(medida) || parametro<=0){cuenta=0;return false;}
    const bool condicion=encendida ? (alta ? medida<=recuperado:medida>=recuperado):
      (!inhibida && (alta ? medida>limite:medida<limite));
    cuenta=condicion ? cuenta+1:0;
    if(cuenta<2)return false;
    encendida=!encendida;cuenta=0;
    c={tick,encendida,lroundf(medida*escala),lroundf((encendida ? limite:recuperado)*escala)};return true;
  }
 private:
  bool encendida=false,hayTick=false;
  uint32_t ultimo=0;
  int anterior=0;
  uint8_t ciclos=0,cuenta=0;
};
