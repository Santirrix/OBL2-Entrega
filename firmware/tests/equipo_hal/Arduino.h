#pragma once
#include <stdint.h>
#include <assert.h>
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
extern bool consultoWd;
extern int gpioEquipo[20];
unsigned long millis();
inline void digitalWrite(uint8_t p,int v){if(p==7)assert(consultoWd);gpioEquipo[p]=v;}
inline void pinMode(uint8_t p,int){if(p==7)assert(consultoWd);}
inline int digitalRead(uint8_t p){return gpioEquipo[p];}
