#include "optimizacion_tamano.h"
#include <Arduino.h>

#include "diagnostico.h"

#if defined(__AVR__)

extern char __heap_start;

extern char *__brkval;

#endif

int ramLibre() {

#if defined(__AVR__)

  char pila;

  return &pila - (__brkval ? __brkval : &__heap_start);

#else

  // La RAM libre de AVR requiere medir en la placa.

  return -1;

#endif

}

unsigned long relojMicros() {

  return micros();

}
