#pragma once
#include <stdint.h>
#include "sensores_actuadores.h"

struct ResumenRespiracion {
  uint32_t tick;
  float pico, meseta, peep, vti, vte, frecuencia, oxigeno;
  bool mesetaValida, vtiValido, vteValido;
  bool cortePresion, pulsado, autoPeep;
};

void reiniciarControl(long dt_ms);
void controlar(unsigned long tick, const Sensores &sensores, Actuadores &actuadores);
bool extraerResumen(ResumenRespiracion &resumen);
char faseControl();
float volumenRespiratorioMl();
