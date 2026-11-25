#include "../firmware_base/bus_sdp810.h"
#include <vector>
#include <cassert>
#include <iostream>
struct Hw {
 std::vector<uint8_t> estados,controles,datos;size_t pos=0,lecturas=0;unsigned resets=0,stops=0;
 uint32_t reloj=0,pasoUs=10;int bloqueo=-1;bool stopBloqueado=false;uint8_t ctl=4,st=0;
 void iniciar(){++resets;ctl=4;}
 uint32_t micros(){uint32_t r=reloj;reloj+=pasoUs;return r;}
 void control(uint8_t x){
  controles.push_back(x);
  if(x&0x10){++stops;ctl=stopBloqueado ? 0x14:4;return;}
  if((int)pos==bloqueo){ctl=4;return;}
  assert(pos<estados.size());st=estados[pos++];ctl=0x84;
 }
 uint8_t control(){return ctl;}
 uint8_t estado(){return st;}
 void dato(uint8_t x){datos.push_back(x);}
 uint8_t dato(){return (uint8_t)lecturas++;}
};
int main(){
 Hw h;h.estados={8,0x18,0x28,0x28};BusSdp810<Hw> b(h);b.iniciar();assert(b.comando());
 assert(h.datos==std::vector<uint8_t>({0x4a,0x36,0x15}));assert(h.stops==1&&h.resets==1);
 assert(b.ultimoError()==0);
 h=Hw{};h.estados={0x10,0x18,0x28,0x28};assert(b.comando());assert(b.ultimoError()==0);
 for(size_t i=0;i<4;i++){
  Hw f;f.estados={8,0x18,0x28,0x28};f.estados[i]=0x38;BusSdp810<Hw> x(f);assert(!x.comando());assert(f.stops==1&&f.resets==1);assert((x.ultimoError()&255)==0x38);
 }
 auto lectura=[](){Hw x;x.estados={8,0x40};for(unsigned i=0;i<8;i++)x.estados.push_back(0x50);x.estados.push_back(0x58);return x;};
 h=lectura();uint8_t bytes[9]={};assert(b.leer(bytes));assert(h.datos==std::vector<uint8_t>({0x4b}));
 assert(h.lecturas==9&&bytes[0]==0&&bytes[8]==8&&h.controles[9]==0xc4&&h.controles[10]==0x84);
 h=lectura();h.estados[0]=0x10;assert(b.leer(bytes)&&b.ultimoError()==0);
 for(size_t i=0;i<11;i++){
  Hw f=lectura();f.estados[i]=0x38;BusSdp810<Hw> x(f);assert(!x.leer(bytes));assert(f.stops==1&&f.resets==1);
 }
 for(int i=0;i<11;i++){
  Hw f=lectura();f.bloqueo=i;f.reloj=0xfffffe00u;BusSdp810<Hw> x(f);assert(!x.leer(bytes));assert(f.resets==1&&f.stops==1);assert((x.ultimoError()&255)==255);
 }
 h=lectura();h.pasoUs=150;assert(!b.leer(bytes));assert(h.resets==1); // Plazo TOTAL, no1500us por byte.
 h=lectura();h.stopBloqueado=true;assert(!b.leer(bytes));assert(h.resets==1&&h.stops==1&&b.ultimoError()==0xe0ff);
 std::cout<<"OK: START/repeated START, TWI0x25/0x3615, 9bytes/ACK/NACK, timeout1500us, STOP/reset, error y rollover\n";
}
