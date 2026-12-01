#include "optimizacion_tamano.h"
#include "uart_temporizada.h"
#if defined(__AVR__)
#if !defined(__AVR_ATmega328P__)
#error "UART temporizada asignada al ATmega328P del Arduino Uno."
#endif
#include <avr/io.h>
#include <avr/interrupt.h>
#include "uart_bits.h"
namespace {
volatile uint8_t rx[64],tx[256],rh=0,rt=0,th=0,tt=0;
volatile bool enviando=false;
volatile uint16_t periodo=104;
RxUartBits receptor;
TxUartBits transmisor;
void salida(bool valor){if(valor)PORTB|=_BV(PB1);else PORTB&=(uint8_t)~_BV(PB1);}
void iniciarTX() {
  const uint8_t dato=tx[tt];++tt;
  transmisor.iniciar(dato);enviando=true;salida(false);
  OCR1A=(uint16_t)(TCNT1+periodo);TIFR1=_BV(OCF1A);TIMSK1|=_BV(OCIE1A);
}
}
void UartTemporizada::begin(uint32_t baudios) {
  const uint8_t sr=SREG;cli();
  periodo=(uint16_t)((F_CPU+baudios*4)/(baudios*8));
  rh=rt=th=tt=0;enviando=false;
  DDRB=(DDRB|_BV(PB1))&(uint8_t)~_BV(PB0);PORTB|=_BV(PB1)|_BV(PB0);
  TCCR1A=0;TCCR1B=_BV(CS11);TCNT1=0;TIMSK1=0;
  PCMSK0|=_BV(PCINT0);PCIFR=_BV(PCIF0);PCICR|=_BV(PCIE0);
  SREG=sr;
}
int UartTemporizada::available(){return rh!=rt;}
int UartTemporizada::read(){if(rh==rt)return -1;const uint8_t b=rx[rt];rt=(rt+1)&63;return b;}
uint8_t UartTemporizada::espacioTX(){return (uint8_t)(tt-th-1);}
void UartTemporizada::write(uint8_t b) {
  const uint8_t sr=SREG;cli();const uint8_t n=th+1;
  // Trama completa reservada por el unico productor, sin espera activa.
  if(n!=tt){tx[th]=b;th=n;if(!enviando)iniciarTX();}
  SREG=sr;
}
ISR(PCINT0_vect) {
  if(!receptor.ocupada() && !(PINB&_BV(PB0))) {
    receptor.iniciar();OCR1B=(uint16_t)(TCNT1+periodo/2);TIFR1=_BV(OCF1B);TIMSK1|=_BV(OCIE1B);
  }
}
ISR(TIMER1_COMPB_vect) {
  const int b=receptor.muestra((PINB&_BV(PB0))!=0);
  if(b>=0){const uint8_t n=(rh+1)&63;if(n!=rt){rx[rh]=(uint8_t)b;rh=n;}}
  if(receptor.ocupada())OCR1B=(uint16_t)(OCR1B+periodo);
  else TIMSK1&=(uint8_t)~_BV(OCIE1B);
}
ISR(TIMER1_COMPA_vect) {
  const int b=transmisor.siguiente();
  if(b>=0){salida(b!=0);OCR1A=(uint16_t)(OCR1A+periodo);}
  else if(th!=tt)iniciarTX();
  else {enviando=false;salida(true);TIMSK1&=(uint8_t)~_BV(OCIE1A);}
}
#else
#include <SoftwareSerial.h>
static SoftwareSerial doble(8,9);
void UartTemporizada::begin(uint32_t b){doble.begin(b);}
int UartTemporizada::available(){return doble.available();}
int UartTemporizada::read(){return doble.read();}
uint8_t UartTemporizada::espacioTX(){return uartSimulada().espacio;}
void UartTemporizada::write(uint8_t b){doble.write(b);}
#endif
