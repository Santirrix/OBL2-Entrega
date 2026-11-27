#pragma once
#include <stdint.h>

void reiniciarMedicionFlujo();
void actualizarMedicionFlujo(uint32_t tick, long dp, long escala, long dt_ms, float oxigeno_pct = 20.95f);
float flujoLmin();
float volumenIntegradoMl();

float densidadRelativaMezcla(float oxigeno_pct);
