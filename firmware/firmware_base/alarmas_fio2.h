#pragma once
#include <stdint.h>
struct CambioFio2 { uint32_t tick; long valor; int limite; bool alta,activa,suprimida,valorValido; };
struct ResultadoFio2 { CambioFio2 cambios[2]; uint8_t cantidad; bool suprimioActiva; };
class AlarmasFio2 {
 public:
  void reiniciar();
  void actualizar(uint32_t tick,float valor,bool datoValido,int consigna,bool gas,long dt_ms,ResultadoFio2&);
  bool altaActiva() const { return alta.activa; }
  bool bajaActiva() const { return baja.activa; }
  bool habilitada() const { return armada; }
 private:
  struct Estado { uint32_t desvio=0,recuperacion=0;bool activa=false,hayDesvio=false,hayRecuperacion=false; };
  Estado alta,baja;
  bool iniciada=false,armada=false,hayEstable=false;
  uint32_t ultimo=0,origen=0,estable=0;
  int anterior=0;
  void persistencias();
};
