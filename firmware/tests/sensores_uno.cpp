#include <assert.h>
#include <stdio.h>
#include "../firmware_base/sensores_uno.h"
unsigned referencia=0,espera=0,lecturas[3]={};WireSimulada Wire;
int nivelD2=LOW;
int main() {
  Wire.rx={0,123,0,0,0,0,0,60,0};
  for(unsigned i=0;i<9;i+=3){uint8_t crc=255;for(unsigned j=i;j<i+2;j++){crc^=Wire.rx[j];for(unsigned k=0;k<8;k++)crc=(uint8_t)((crc&128)?(crc<<1)^0x31:crc<<1);}Wire.rx[i+2]=crc;}
  SensoresUno hw;AdquisicionSensores<SensoresUno> a(hw);EntradasAdc s{};long escala=0;
  assert(a.iniciar());assert(referencia==DEFAULT && espera==20 && Wire.iniciado && Wire.direccion==0x25);
  assert(Wire.tx.size()==2 && Wire.tx[0]==0x36 && Wire.tx[1]==0x15);
  assert(a.leer(0,s,escala) && s.valida && escala==60 && s.dp==123);
  assert(s.o2==140 && s.paw==42 && s.reservorio==40 && s.din==1);
  assert(lecturas[0]==1 && lecturas[1]==4 && lecturas[2]==1 && Wire.pedidos==1);
  assert(!a.leer(0,s,escala) && Wire.pedidos==1);
  nivelD2=1;assert(hw.digitales()==0); // HIGH: red ausente.
  nivelD2=LOW;assert(hw.digitales()==1); // LOW: red presente.
  Wire.rx[2]^=1;assert(a.leer(1,s,escala) && !s.valida && Wire.pedidos==2);
  assert(Wire.tx.size()==2);
  puts("OK: D2 activo bajo (LOW=red presente), ADC5V, SDP CRC y cuatro Paw finales");
}
