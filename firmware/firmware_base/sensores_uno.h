#pragma once
// Adaptador de adquisicion para la futura integracion del planificador fisico.
// No se instancia en el modo ingenieria: no agrega Wire a ese binario.
#include <Arduino.h>
#include <Wire.h>
#include "adquisicion_sensores.h"
class SensoresUno {
 public:
  void referencia5V(){analogReference(DEFAULT);}
  bool iniciarDpPromedio() {
    Wire.begin();
    Wire.beginTransmission(0x25);
    Wire.write(0x36);Wire.write(0x15); // DP, average till read (SDP810).
    const bool ok=Wire.endTransmission()==0;
    delay(20); // Primera muestra a los 8 ms; estabilizacion adicional 12 ms.
    return ok;
  }
  uint16_t adcO2(){return analogRead(A0);}
  uint16_t adcReservorio(){return analogRead(A2);}
  uint16_t adcPaw(){return analogRead(A1);}
  // D2 activo bajo: bit0=1 significa red presente, igual que S.din del banco.
  uint8_t digitales(){return digitalRead(2)==LOW ? 1 : 0;}
  bool leerDp(long &dp,long &escala) {
    if(Wire.requestFrom((uint8_t)0x25,(uint8_t)9)!=9)return false;
    uint8_t b[9];for(uint8_t i=0;i<9;i++)b[i]=(uint8_t)Wire.read();
    return decodificarSdp810(b,dp,escala);
  }
};
