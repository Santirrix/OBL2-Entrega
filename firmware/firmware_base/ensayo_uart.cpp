#include "configuracion.h"
#include "ensayo_uart.h"

#if ENSAYO_UART_SOFTWARE
#include <SoftwareSerial.h>

static SoftwareSerial procesamiento(PIN_RX_PROCESAMIENTO, PIN_TX_PROCESAMIENTO);

void iniciarEnsayoUart() {
  procesamiento.begin(BAUDIOS_UART_SOFTWARE);
  // Este ensayo transmite hacia un receptor pasivo.
  procesamiento.stopListening();
}

void transmitirCargaUart(unsigned long tick) {
  const unsigned char bajo = tick & 0xff;
  const unsigned char alto = (tick >> 8) & 0xff;
  const unsigned char datos[] = {0xa5, bajo, alto,
      static_cast<unsigned char>(0xa5 ^ bajo ^ alto)};
  for (unsigned char dato : datos) procesamiento.write(dato);
}
#else
void iniciarEnsayoUart() {}
void transmitirCargaUart(unsigned long) {}
#endif
