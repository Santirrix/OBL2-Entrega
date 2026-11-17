#pragma once
#include <stdint.h>
struct Sensores {
  long dp;        // cuentas del SDP810 (dividir por la escala recibida en K)
  long paw_mv;    // salida del MPX5010DP (mV)
  long pres_mv;   // salida del MPX5100DP (mV)
  long o2_uv;     // salida de la celda de O2 (uV)
  int  din;       // bit 0: alimentación principal
};

struct Actuadores {
  uint8_t vo2, vaire, vinsp, piloto, buzzer;
};


void aplicarActuadores(unsigned long tick, const Actuadores &actuadores);
