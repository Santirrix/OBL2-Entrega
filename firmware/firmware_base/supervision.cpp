#include "optimizacion_tamano.h"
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

  // Interrupcion a0,5s (marca .noinit); reset al siguiente vencimiento: ~1s tras un cuelgue.
  // Con WDTO_1S eran ~2s, lo mismo que el banco espera antes de abortar (SIN_RESPUESTA), y el
  // reinicio no llegaba a verse (PF-06, 27/11). El lazo no bloquea y el arranque espera <0,1s.
  wdt_enable(WDTO_500MS);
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
