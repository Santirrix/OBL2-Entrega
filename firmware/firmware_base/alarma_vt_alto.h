#pragma once
#include "control.h"
struct CambioVtAlto { uint32_t tick; bool activa; long valor,limite; };
class AlarmaVtAlto {
 public:
  void reiniciar();
  void reiniciarPersistencias();
  bool actualizar(const ResumenRespiracion&,int vt,CambioVtAlto&,bool inhibir=false);
  void inhibirActivacion() { altos=0; }
  bool activa() const { return encendida; }
 private:
  bool encendida=false,hayTick=false;
  uint32_t ultimo=0;
  int anterior=0;
  uint8_t ciclos=0,altos=0,buenos=0;
};
