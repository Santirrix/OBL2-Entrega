#include <Arduino.h>
#include "Wire.h"
#include <iostream>
#include <sstream>
#include <cstdlib>
#include <cassert>
#include "../firmware_base/firmware_base.ino"
#include "../firmware_base/enlace_procesamiento.h"
#include "../firmware_base/capa_sensores.h"
PuertoSimulado Serial;std::vector<uint8_t> bytesSoftware;unsigned long baudiosSoftware=0;bool recepcionSoftware=false;
uint32_t relojClinico=0;unsigned modosClinicos[20]={},adcClinico[4]={},nAdcClinico[4]={},pwmClinico=0,referenciaClinica=0;
WireSimuladaClinica Wire;
static bool heartbeatClinico=true;
static void peer(uint8_t b){
 static std::vector<uint8_t> p;p.push_back(b);if(p.size()<4)return;const size_t n=p[2]=='D' ? p[3]+6:28;if(p.size()<n)return;
 std::cout<<'!';for(auto x:p){const char*h="0123456789ABCDEF";std::cout<<h[x>>4]<<h[x&15];}std::cout<<'\n';
 if(p[2]=='S' && heartbeatClinico){uint8_t h[11];codificarHeartbeat(h,p.data());for(auto x:h)uartSimulada().rx.push_back(x);}
 p.clear();
}
int main(){
 uartSimulada().pines[2]=LOW;uartSimulada().pines[11]=LOW;uartSimulada().pines[12]=HIGH;uartSimulada().enviar=peer;
 setup();const uint32_t base=relojClinico;assert(referenciaClinica==DEFAULT && Wire.frecuencia==400000 && Wire.limite==1500 && Wire.reset);
 assert(Wire.tx==std::vector<uint8_t>({0x36,0x15}));
 std::string linea;while(std::getline(std::cin,linea)){
  std::istringstream s(linea);uint32_t t;unsigned o,p,r,b,din,sw,rail,fault;long dp,esc;
  if(!(s>>t>>o>>p>>r>>b>>dp>>esc>>din>>sw>>rail>>fault))return 3;
  relojClinico=base+t;adcClinico[0]=o;adcClinico[1]=p;adcClinico[2]=r;adcClinico[3]=b;Wire.dp=dp;Wire.escala=esc;
  heartbeatClinico=fault!=4;Wire.crcMalo=fault==1;Wire.ausente=fault==2;Wire.lenta=fault==3;uartSimulada().pines[2]=din ? LOW:HIGH;uartSimulada().pines[11]=sw ? LOW:HIGH;uartSimulada().pines[12]=rail;
  unsigned antes=Wire.pedidos;unsigned prev[4];for(unsigned j=0;j<4;j++)prev[j]=nAdcClinico[j];Serial.entrada="$K,1,10,60*51\n$S,0,0,0,0,0,1*00\n";loop();loop();
  assert(Serial.salida.empty());assert(!(uartSimulada().pines[4] && uartSimulada().pines[5]));
  std::cout<<'@'<<t<<','<<(int)uartSimulada().pines[4]<<','<<(int)uartSimulada().pines[5]<<','<<(int)uartSimulada().pines[6]<<','<<pwmClinico<<','<<(int)uartSimulada().pines[7]<<','<<(int)uartSimulada().pines[13]<<','<<Wire.pedidos-antes<<','<<capaSensores.medidas().valida;for(unsigned j=0;j<4;j++)std::cout<<','<<nAdcClinico[j]-prev[j];std::cout<<'\n';
 }
}
