#include "sensores_actuadores.h"
#include "protocolo_sesion.h"

void aplicarActuadores(unsigned long tick, const Actuadores &actuadores) {
  enviarActuadores(tick, actuadores);
}
