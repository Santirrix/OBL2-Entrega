#pragma once

#include <stdint.h>

#include <string>

#include <stdio.h>

struct PuertoSimulado {

  std::string entrada;

  std::string salida;

  uint32_t baudios = 0;

  size_t posicion = 0;

  void begin(uint32_t valor) { baudios = valor; }

  int available() const { return posicion < entrada.size(); }

  int read() { return entrada[posicion++]; }

  void write(char c) { salida += c; }

  void flush() {}
  void print(const char *texto) { salida += texto; }

};

extern PuertoSimulado Serial;

unsigned long millis();

unsigned long micros();
#include "SoftwareSerial.h"
#define OUTPUT 1
#define HIGH 1
#define LOW 0
#define INPUT 0
inline void pinMode(uint8_t,int){}
inline void digitalWrite(uint8_t p,int v){if(p<16)uartSimulada().pines[p]=(uint8_t)v;}
inline int digitalRead(uint8_t p){return p<16 ? uartSimulada().pines[p]:LOW;}
