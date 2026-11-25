#pragma once
#include <stdint.h>
#include <vector>

extern std::vector<uint8_t> bytesSoftware;
extern unsigned long baudiosSoftware;
extern bool recepcionSoftware;
struct UartSimulada {
  std::vector<uint8_t> rx;
  size_t posicion=0;
  void (*enviar)(uint8_t)=nullptr;
  uint8_t pines[16]={};
  uint8_t espacio=255;
};
inline UartSimulada &uartSimulada(){static UartSimulada u;return u;}

class SoftwareSerial {
public:
  SoftwareSerial(uint8_t, uint8_t) {}
  void begin(unsigned long baudios) { baudiosSoftware = baudios; recepcionSoftware = true; }
  void stopListening() { recepcionSoftware = false; }
  bool listen() {recepcionSoftware=true;return true;}
  int available(){return uartSimulada().posicion<uartSimulada().rx.size();}
  int read(){return available() ? uartSimulada().rx[uartSimulada().posicion++] : -1;}
  void write(uint8_t dato) { bytesSoftware.push_back(dato);if(uartSimulada().enviar)uartSimulada().enviar(dato); }
};
