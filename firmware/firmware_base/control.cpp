#include "control.h"
#include "configuracion.h"
#include "calibracion_mezclador.h"

void controlar(unsigned long tick, const Sensores &s, Actuadores &a) {
#if ENSAYO_CALIBRACION_MEZCLADOR
  pasoCalibracionMezclador(tick, s.pres_mv, a);
#else
  (void)tick;
  (void)s;
  a = Actuadores{};
#endif
}
