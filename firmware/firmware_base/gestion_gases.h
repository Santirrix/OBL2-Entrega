#pragma once
#include <stdint.h>
#include "configuracion.h"
#ifndef GASES_DIAGNOSTICO
#if !defined(__AVR__) || ENSAYO_DIAGNOSTICO_RECURSOS
#define GASES_DIAGNOSTICO 1
#else
#define GASES_DIAGNOSTICO 0
#endif
#endif
#include "sensores_actuadores.h"
enum EstadoGas : uint8_t { GAS_SIN_VERIFICAR=0,GAS_NORMAL=1,GAS_DEGRADADA=2,GAS_BLOQUEADA=3 };
struct CambioGas { uint32_t tick; bool activa; uint8_t linea; };
struct DiagnosticoGas { uint32_t tick; uint8_t aire,o2,sondeo,demora; int ratioAire,ratioO2; };
class GestionGases {
 public:
  void reiniciar(long dt);
  void paso(uint32_t tick,long pres_mv,Actuadores &a);
  bool activa() const { return encendida; }
  uint32_t ultimoCambioTick() const { return cambio.tick; }
  EstadoGas estado(uint8_t linea) const { return estados[linea==2 ? 1 : 0]; }
  bool extraerCambio(CambioGas&);
  bool extraerDiagnostico(DiagnosticoGas&);
 private:
  EstadoGas estados[2]={GAS_SIN_VERIFICAR,GAS_SIN_VERIFICAR};
  uint8_t candidatos[2]={0,0},cuentas[2]={0,0};
  uint32_t usados[2]={0,0},anteriorTick=0;
  long pasoMs=10,anteriorPres=0;
  Actuadores anterior{};
  bool hayAnterior=false,encendida=false,hayCambio=false;
#if GASES_DIAGNOSTICO
  bool hayDiagnostico=false;
#endif
  uint8_t desencadenante=0;
#if GASES_DIAGNOSTICO
  uint8_t sondeo=0,demora=0;
  int ratios[2]={-1,-1};
#endif
  float pendienteFiltrada[2]={0,0};
  bool hayPendiente[2]={false,false};
  CambioGas cambio{};

#if GASES_DIAGNOSTICO
  DiagnosticoGas diagnostico{};
#endif
};
