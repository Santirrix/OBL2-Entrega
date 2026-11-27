#pragma once
#include <stdint.h>
#include "control.h"

struct CambioPawAlta {
  uint32_t tick;
  bool activa;
  long pico_x10;
  int limite_x10;
};

class AlarmaPawAlta {
public:
  void reiniciar();
  void reiniciarPersistencias();
  bool actualizar(const ResumenRespiracion &resumen, int limite_x10,
                  CambioPawAlta &cambio);
  bool activa() const { return encendida; }
  bool equipo(uint32_t tick,bool trabada,float p,int limite,CambioPawAlta&);

private:
  bool encendida = false, hayTick = false;
  uint32_t ultimoTick = 0;
  uint8_t conCorte = 0, sinCorte = 0;
  int limiteAnterior = 0;
  bool forzada=false;
};
