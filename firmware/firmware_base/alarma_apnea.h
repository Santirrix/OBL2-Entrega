#pragma once
#include <stdint.h>
#include "control.h"
struct CambioApnea { uint32_t tick; bool activa; long valor,limite; };
class AlarmaApnea {
 public:
  void reiniciar();
  bool actualizar(const ResumenRespiracion&,bool inhibir,CambioApnea&);
  bool activa() const { return encendida; }
 private:
  bool encendida=false,hayTick=false;
  uint32_t ultimoTick=0;
  uint8_t bajas=0,buenas=0;
};
