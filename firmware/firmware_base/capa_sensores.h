#pragma once
#include <stdint.h>
#include "sensores_actuadores.h"

// Contrato comun: O2 ya paso por el filtro ANALOGICO antes de analogRead.
// El adaptador del banco emula ese filtro; procesarAdc NO vuelve a aplicarlo.
struct EntradasAdc {
  uint16_t o2, paw, reservorio;
  long dp;
  uint8_t din;
  bool valida;
};
struct MedidasSensores {
  EntradasAdc adc{};
  float paw=0, pawFiltradaHpa=0, reservorioBar=0, o2Pct=20.95f;
  bool ceroListo=false, valida=false;
};
class CapaSensores {
 public:
  void reiniciar();
  bool desdeBanco(uint32_t tick, const Sensores &s);
  bool desdeAdc(uint32_t tick, const EntradasAdc &s);
  const MedidasSensores &medidas() const { return m; }
  bool calibrada() const;
  bool comprobarAire(float cuentas); // Solo con aire conocido; falla enclavada.
  bool falla() const { return fallo; }
  float ceroPaw() const { return ceroP; }
  float ceroReservorio() const { return ceroR; }
  static uint16_t cuentas(float valor);
 private:
  bool nueva(uint32_t tick) const { return !hayTick || tick>ultimoTick; }
  bool procesar(uint32_t tick,const EntradasAdc &s);
  MedidasSensores m{};
  uint32_t ultimoTick=0;
  bool hayTick=false, filtroInicial=false, pawInicial=false, fallo=false;
  float vf=0, ceroP=0, ceroR=0;
  uint8_t nCero=0;
  uint16_t minP=0,maxP=0,minR=0,maxR=0;
};
extern CapaSensores capaSensores;
