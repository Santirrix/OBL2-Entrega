#pragma once
#include "control.h"
struct CambioVtBajo { uint32_t tick; bool activa; long valor,limite; };
class AlarmaVtBajo {
 public:
  void reiniciar();
  void reiniciarPersistencias();
  bool actualizar(const ResumenRespiracion&,int vt,bool inhibida,CambioVtBajo&);
  void inhibirActivacion() { bajos=0; }
  bool activa() const { return encendida; }
 private:
  bool encendida=false,hayTick=false;
  uint32_t ultimo=0;
  int anterior=0;
  uint8_t ciclos=0,bajos=0,buenos=0;
};
