#pragma once
#include <stdint.h>
#include <vector>
struct WireSimulada {
  bool iniciado=false;uint8_t direccion=0;unsigned pedidos=0,pos=0;
  std::vector<uint8_t> tx,rx;
  void begin(){iniciado=true;}
  void beginTransmission(uint8_t d){direccion=d;}
  void write(uint8_t x){tx.push_back(x);}
  uint8_t endTransmission(){return 0;}
  uint8_t requestFrom(uint8_t d,uint8_t n){direccion=d;++pedidos;pos=0;return rx.size()==n ? n : 0;}
  int read(){return rx[pos++];}
};
extern WireSimulada Wire;
