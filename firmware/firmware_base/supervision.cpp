#include "supervision.h"

#if defined(__AVR__)

#include <avr/io.h>

#include <avr/wdt.h>

// Conservar MCUSR antes de que la inicialización de C borre las variables.

uint8_t causaReinicio __attribute__((section(".noinit")));

void capturarReinicio() __attribute__((used, naked, section(".init3")));

void capturarReinicio() {

  causaReinicio = MCUSR;

  MCUSR = 0;

  wdt_disable();

}

void iniciarSupervision() {

  wdt_enable(WDTO_2S);

}

void alimentarWatchdog() {

  wdt_reset();

}

bool reinicioPorWatchdog() {

  return (causaReinicio & _BV(WDRF)) != 0;

}

#else

// El test de PC sustituye estas funciones para observar las llamadas.

#ifndef PRUEBA_HOST

void iniciarSupervision() {}

void alimentarWatchdog() {}

bool reinicioPorWatchdog() { return false; }

#endif

#endif
