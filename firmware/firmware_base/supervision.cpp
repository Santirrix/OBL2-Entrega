#include "supervision.h"

#if defined(__AVR__)

#include <avr/io.h>

#include <avr/wdt.h>
#include <avr/interrupt.h>

// Conservar MCUSR antes de que la inicialización de C borre las variables.

uint8_t causaReinicio __attribute__((section(".noinit")));
volatile uint16_t marcaWd __attribute__((section(".noinit")));
volatile uint16_t inversoWd __attribute__((section(".noinit")));
ISR(WDT_vect) {marcaWd=0xa5c3;inversoWd=0x5a3c;}

void capturarReinicio() __attribute__((used, naked, section(".init3")));

void capturarReinicio() {

  causaReinicio = MCUSR;
  if(marcaWd==0xa5c3 && inversoWd==0x5a3c)causaReinicio|=_BV(WDRF);
  marcaWd=inversoWd=0;

  MCUSR = 0;

  wdt_disable();

}

void iniciarSupervision() {

  // Interrupcion a1s (marca .noinit); reset al siguiente vencimiento.
  wdt_enable(WDTO_1S);
  WDTCSR|=_BV(WDIE);

}

void alimentarWatchdog() {

  const uint8_t s=SREG;cli();
  wdt_reset();marcaWd=inversoWd=0;WDTCSR|=_BV(WDIE);
  SREG=s;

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
