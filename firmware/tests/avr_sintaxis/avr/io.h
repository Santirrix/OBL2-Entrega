#pragma once
#include <stdint.h>
extern volatile uint8_t SREG,DDRB,PORTB,PINB,TCCR1A,TCCR1B,TIMSK1,PCMSK0,PCIFR,PCICR,TIFR1;
extern volatile uint16_t TCNT1,OCR1A,OCR1B;
#define _BV(x) (1u<<(x))
enum {PB0=0,PB1=1,CS11=1,PCINT0=0,PCIF0=0,PCIE0=0,OCIE1A=1,OCIE1B=2,OCF1A=1,OCF1B=2};
