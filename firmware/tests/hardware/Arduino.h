#pragma once
#include <stdint.h>
#define DEFAULT 1
#define LOW 0
#define A0 14
#define A1 15
#define A2 16
extern unsigned referencia, espera, lecturas[3];
extern int nivelD2;
inline void analogReference(unsigned r){referencia=r;}
inline void delay(unsigned ms){espera=ms;}
inline int analogRead(unsigned p){++lecturas[p-A0];return p==A0 ? 140 : p==A1 ? 42 : 40;}
inline int digitalRead(unsigned p){return p==2 ? nivelD2 : 0;}
