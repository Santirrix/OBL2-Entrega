#include "protocolo_sesion.h"

#include "supervision.h"

void setup() {

  iniciarSesion();

  iniciarSupervision();

}

void loop() {

  atenderSesion();

  // Se alimenta al terminar una vuelta, incluso mientras el banco está desconectado.

  alimentarWatchdog();

}
