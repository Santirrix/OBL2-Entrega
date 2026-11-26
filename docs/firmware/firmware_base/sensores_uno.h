#pragma once
// Adaptador ADC/I2C del planificador clinico de10ms.
// No se instancia en el modo ingenieria: no agrega Wire a ese binario.
#include <Arduino.h>
#include <Wire.h>
#include "adquisicion_sensores.h"
class SensoresUno {
 public:
  void referencia5V(){analogReference(DEFAULT);}
  bool iniciarDpPromedio() {
    Wire.begin();Wire.setClock(400000);Wire.setWireTimeout(1500,true);
    const bool ok=comenzar();delay(20);return ok;
  }
  uint16_t adcBateria(){return analogRead(A3);}
  uint16_t adcO2(){return analogRead(A0);}
  uint16_t adcReservorio(){return analogRead(A2);}
  uint16_t adcPaw(){return analogRead(A1);}
  // D2 activo bajo: bit0=1 significa red presente, igual que S.din del banco.
  uint8_t digitales(){return digitalRead(2)==LOW ? 1 : 0;}
  bool leerDp(long &dp,long &escala) {
    if(!listo){if((uint32_t)(millis()-ultimoIntento)>=250)comenzar();return false;}
    if((uint32_t)(millis()-ultimoIntento)<20)return false;
    Wire.clearWireTimeoutFlag();
    const uint8_t n=Wire.requestFrom((uint8_t)0x25,(uint8_t)9);
    if(n!=9 || Wire.getWireTimeoutFlag()){listo=false;return false;}
    uint8_t b[9];for(uint8_t i=0;i<9;i++)b[i]=(uint8_t)Wire.read();
    if(!decodificarSdp810(b,dp,escala)){listo=false;return false;}
    return true;
  }
 private:
  bool listo=false;uint32_t ultimoIntento=0;
  bool comenzar(){
    ultimoIntento=millis();Wire.clearWireTimeoutFlag();Wire.beginTransmission(0x25);
    Wire.write(0x36);Wire.write(0x15);listo=Wire.endTransmission()==0 && !Wire.getWireTimeoutFlag();return listo;
  }

};
