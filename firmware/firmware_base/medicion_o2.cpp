#include "optimizacion_tamano.h"
#include <math.h>
#include "medicion_o2.h"
#include "calibracion_sensores.h"

float presionViaAereaCmH2O(long paw_mv) {
  return (paw_mv - PAW_CERO_MV) / 44.129925f;
}

float oxigenoReferenciaPct(long o2_uv) {
  return O2_GANANCIA * o2_uv + O2_OFFSET;
}

float oxigenoCompensadoPct(long o2_uv, float paw_cmH2O) {
  const float factorPresion = 1 + paw_cmH2O * 98.0665f / 101325.0f;
  if (!isfinite(factorPresion) || factorPresion <= 0) return NAN;
  return oxigenoReferenciaPct(o2_uv) / factorPresion;
}
