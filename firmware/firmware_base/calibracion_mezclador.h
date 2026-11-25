#pragma once
#include "sensores_actuadores.h"

void reiniciarCalibracionMezclador();
// Presion ya cuantizada y con cero adquirido por CapaSensores, en bar.
void pasoCalibracionMezclador(unsigned long tick, float pres_bar, Actuadores &a);
const char *estadoCalibracionMezclador();
unsigned pulsosCalibracionMezclador();
