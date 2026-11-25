#pragma once
#include <stdint.h>

// Solo lo toca el hilo principal. CRC de los bytes crudos previos a LF,
// antes de que el parser modifique el buffer para separar sus campos.
class DiagnosticoUsb {
 public:
  uint32_t bytes=0;
  uint16_t lineas=0,validas=0,rechazadas=0,ultimoCrc=0xffff;
  uint8_t parcial=0;

  static uint16_t crcByte(uint16_t crc,uint8_t b) {
    crc^=(uint16_t)b<<8;
    for(uint8_t i=0;i<8;i++)crc=(crc&0x8000) ? (uint16_t)((crc<<1)^0x1021u) : (uint16_t)(crc<<1);
    return crc;
  }
  void recibir(uint8_t b) {
    ++bytes;
    if(b=='\n') {
      incrementar(lineas);ultimoCrc=crcActual;crcActual=0xffff;parcial=0;
    } else {
      crcActual=crcByte(crcActual,b);
      if(parcial<127)++parcial;
    }
  }
  void aceptar(){incrementar(validas);}
  void rechazar(){incrementar(rechazadas);}
 private:
  uint16_t crcActual=0xffff;
  static void incrementar(uint16_t &n){if(n!=UINT16_MAX)++n;}
};
