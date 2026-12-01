#include "optimizacion_tamano.h"
#include <math.h>
#include "medicion_flujo.h"
#include "calibracion_flujo.h"

static float flujo = 0;
static float volumen = 0;
static uint32_t ultimoTick = 0;
static bool iniciada = false;

void reiniciarMedicionFlujo() {
  flujo = volumen = 0;
  iniciada = false;
}

float densidadRelativaMezcla(float oxigeno_pct) {
  // Aire de referencia y O2 a la misma temperatura: rho es proporcional a M.
  const float x = fminf(1, fmaxf(.2095f, oxigeno_pct / 100));
  const float masaResto = (.028965f - .2095f * .031999f) / (1 - .2095f);
  return (x * .031999f + (1 - x) * masaResto) / .028965f;
}

void actualizarMedicionFlujo(uint32_t tick, long dp, long escala, long dt_ms, float oxigeno_pct) {
  if (escala <= 0 || dt_ms <= 0 || !isfinite(oxigeno_pct)) return;
  const float bMezcla = FLUJO_B * densidadRelativaMezcla(oxigeno_pct);
  const float diferencial = static_cast<float>(dp) / escala - DP_CERO_PA;
  const float magnitud = 2 * fabsf(diferencial) /
      (FLUJO_A + sqrtf(FLUJO_A * FLUJO_A + 4 * bMezcla * fabsf(diferencial)));
  const float nuevoFlujo = copysignf(magnitud, diferencial);
  if (iniciada && tick > ultimoTick) {
    const float segundos = static_cast<float>(tick - ultimoTick) * dt_ms / 1000;
    volumen += (flujo + nuevoFlujo) * 0.5f * segundos * (1000.0f / 60);
  }
  flujo = nuevoFlujo;
  ultimoTick = tick;
  iniciada = true;
}

float flujoLmin() { return flujo; }
float volumenIntegradoMl() { return volumen; }
