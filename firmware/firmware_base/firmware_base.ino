#include "optimizacion_tamano.h"
#include "configuracion.h"
#include "protocolo_sesion.h"
#if !MODO_INGENIERIA
#include "modo_clinico.h"
#endif
#include "supervision.h"
#include "protecciones_equipo.h"
void setup() {
  iniciarProteccionesEquipo();
#if !MODO_INGENIERIA
  iniciarSalidasClinicas();
#endif
  iniciarSupervision();
  iniciarSesion();
#if !MODO_INGENIERIA
  iniciarModoClinico();
#endif
}
void loop() {
  atenderProteccionesEquipo();
#if !MODO_INGENIERIA
  atenderModoClinico();
#endif
  atenderSesion();
  alimentarWatchdog();
}
