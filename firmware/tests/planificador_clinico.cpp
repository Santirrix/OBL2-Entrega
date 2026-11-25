#include "../firmware_base/planificador_clinico.h"
#include "../firmware_base/calibracion_piloto.h"
#include <cassert>
#include <iostream>
int main(){
 PlanificadorClinico p;uint32_t t=99,n=99;p.iniciar(100);
 assert(!p.tomar(10099,t,n));assert(p.tomar(10100,t,n)&&t==0&&n==0);
 assert(!p.tomar(10101,t,n));assert(p.tomar(20100,t,n)&&t==1&&n==0);
 assert(!p.excedido(30099));assert(p.excedido(30100));
 assert(p.tomar(50100,t,n)&&t==4&&n==2);assert(!p.tomar(50100,t,n));
 p.iniciar(0xfffff000u);assert(!p.tomar(0xffffffffu,t,n));
 assert(p.tomar(0x1710u,t,n)&&t==0&&n==0);
 assert(p.tomar(0x3e20u,t,n)&&t==1&&n==0);
 assert(corregirPiloto(0)==0&&corregirPiloto(255)==255);
 std::cout<<"OK: 10ms, sin rafagas, omisiones y rollover de micros; piloto nominal\n";
}
