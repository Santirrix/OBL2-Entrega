#include "protocolo_sesion.h"
#include "supervision.h"
#include "protecciones_equipo.h"
void setup() {
  iniciarProteccionesEquipo();
  iniciarSupervision();
  iniciarSesion();
}
void loop() {
  atenderProteccionesEquipo();
  atenderSesion();
  alimentarWatchdog();
}
