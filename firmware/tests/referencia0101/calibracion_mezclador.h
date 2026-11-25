#pragma once
#include "sensores_actuadores.h"

void reiniciarCalibracionMezclador();
void pasoCalibracionMezclador(unsigned long tick, long pres_mv, Actuadores &a);
const char *estadoCalibracionMezclador();
unsigned pulsosCalibracionMezclador();
