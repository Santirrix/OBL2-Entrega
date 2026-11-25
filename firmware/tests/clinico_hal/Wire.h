#pragma once
#include <stdint.h>
#include <vector>
#include "Arduino.h"
struct WireSimuladaClinica {
 std::vector<uint8_t> tx,rx;uint8_t direccion=0;unsigned pedidos=0,pos=0,reintentos=0;uint32_t frecuencia=0,limite=0;bool reset=false,timeout=false,ausente=false,crcMalo=false,lenta=false;
 long dp=0,escala=60;
 void begin(){}
 void setClock(uint32_t x){frecuencia=x;}
 void setWireTimeout(uint32_t x,bool b){limite=x;reset=b;}
 void clearWireTimeoutFlag(){timeout=false;}
 bool getWireTimeoutFlag(){return timeout;}
 void beginTransmission(uint8_t x){direccion=x;tx.clear();++reintentos;}
 void write(uint8_t x){tx.push_back(x);}
 uint8_t endTransmission(){return ausente ? 2:0;}
 uint8_t requestFrom(uint8_t a,uint8_t n){
  direccion=a;++pedidos;relojClinico+=lenta ? 12000:(ausente ? limite:250);if(ausente){timeout=true;return 0;}
  rx={(uint8_t)((uint16_t)dp>>8),(uint8_t)dp,0,0,0,0,(uint8_t)((uint16_t)escala>>8),(uint8_t)escala,0};
  for(unsigned i=0;i<9;i+=3){uint8_t c=255;for(unsigned j=i;j<i+2;j++){c^=rx[j];for(unsigned k=0;k<8;k++)c=(uint8_t)((c&128)?(c<<1)^0x31:c<<1);}rx[i+2]=c;}
  if(crcMalo)rx[2]^=1;
  pos=0;return n;
 }
 int read(){return rx[pos++];}
};
extern WireSimuladaClinica Wire;
