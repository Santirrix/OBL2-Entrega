#pragma once
#include <stdint.h>
// Motor 8N1 independiente del hardware. RX muestrea inicio a0.5 bit,
// datos a1.5..8.5 y stop a9.5. TX cambia de nivel en limites de bit.
class RxUartBits {
 public:
  bool ocupada() const {return indice!=-2;}
  void iniciar(){indice=-1;dato=0;}
  int muestra(bool nivel) {
    if(indice==-2)return -1;
    if(indice==-1){indice=nivel ? -2 : 0;return -1;}
    if(indice<8){if(nivel)dato|=(uint8_t)(1u<<indice);indice++;return -1;}
    indice=-2;return nivel ? dato : -1;
  }
 private:
  volatile int8_t indice=-2;volatile uint8_t dato=0;
};
class TxUartBits {
 public:
  void iniciar(uint8_t b){bits=(uint16_t)b|0x100u;restan=9;}
  int siguiente(){if(!restan)return -1;int nivel=bits&1u;bits>>=1;restan--;return nivel;}
 private:
  volatile uint16_t bits=0;volatile uint8_t restan=0;
};
