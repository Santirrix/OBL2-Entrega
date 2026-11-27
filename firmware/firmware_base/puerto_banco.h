#pragma once
#include <Arduino.h>
#include "configuracion.h"

#if defined(__AVR__) && ENSAYO_WOKWI_TX_USB
#include <avr/io.h>
#if !defined(__AVR_ATmega328P__)
#error "La salida USB directa de este ensayo corresponde al Arduino Uno."
#endif

// Compatibilidad del simulador: conservar la RX de Arduino y evitar los
// cambios de UCSR0A/UCSR0B que hace HardwareSerial al comenzar una TX.
// Solo se usa desde el hilo principal, con interrupciones habilitadas.
class PuertoBanco {
 public:
  void begin(unsigned long baud) {
    Serial.begin(baud);
    esperaFin=(unsigned int)((10000000UL+baud-1)/baud+2);
    pendiente=false;
  }
  int available(){return Serial.available();}
  int read(){return Serial.read();}
  size_t write(uint8_t b) {
    while(!(UCSR0A&_BV(UDRE0))) {}
    UDR0=b;pendiente=true;return 1;
  }
  size_t print(const char *s) {
    size_t n=0;while(*s){write((uint8_t)*s++);++n;}return n;
  }
  void flush() {
    if(!pendiente)return;
    while(!(UCSR0A&_BV(UDRE0))) {}
    // UDRE no implica fin del ultimo byte fisico. Esperar un caracter
    // completo sin escribir TXC; las interrupciones siguen habilitadas.
    delayMicroseconds(esperaFin);pendiente=false;
  }
 private:
  unsigned int esperaFin=42;
  bool pendiente=false;
};
static PuertoBanco puertoBanco;
#else
#define puertoBanco Serial
#endif
