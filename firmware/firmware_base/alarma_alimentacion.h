#pragma once
#include <stdint.h>

struct CambioAlimentacion {
  uint32_t tick;
  bool activa;
  uint8_t valor;
};

class AlarmaAlimentacion {
 public:
  void reiniciar();
  bool actualizar(uint32_t tick, int din, long dt_ms, CambioAlimentacion &cambio);
  bool activa() const { return encendida; }
 private:
  bool iniciada=false, encendida=false, pendiente=false, entradaAnterior=true;
  uint32_t ultimo=0, desde=0;
};
