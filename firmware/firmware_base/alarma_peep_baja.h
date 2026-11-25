#pragma once
#include "control.h"
struct CambioPeepBaja { uint32_t tick; bool activa; long valor,limite; };
class AlarmaPeepBaja {
 public:
  void reiniciar();
  void reiniciarPersistencias();
  bool actualizar(const ResumenRespiracion&,int peep,bool pawBaja,CambioPeepBaja&);
  void inhibirActivacion() { bajas=0; }
  bool activa() const { return encendida; }
 private:
  bool encendida=false,hayTick=false;
  uint32_t ultimo=0;
  int anterior=0;
  uint8_t bajas=0,buenas=0;
};
