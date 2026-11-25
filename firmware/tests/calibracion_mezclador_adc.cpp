#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <vector>
#include "../firmware_base/calibracion_mezclador.h"
#include "../firmware_base/capa_sensores.h"
int main() {
  for(unsigned mv=0;mv<=5000;mv++)
    assert(CapaSensores::cuentas(1023.0f*mv/5000.0f)==(1023UL*mv+2500)/5000);
  reiniciarCalibracionMezclador();float p=0;Actuadores a{};std::vector<unsigned> grupos;unsigned largo=0;uint8_t gas=0;
  for(unsigned k=0;k<1200;k++) {
    pasoCalibracionMezclador(k,p,a);
    assert(!a.vinsp && !a.piloto && !(a.vo2&&a.vaire));
    if(k<200)assert(!a.vo2 && !a.vaire);
    const uint8_t nuevo=a.vaire ? 1 : a.vo2 ? 2 : 0;
    if(nuevo!=gas){if(largo)grupos.push_back(largo);largo=0;gas=nuevo;}
    if(gas)++largo;
    if(a.vaire)p+=.0127f;
    if(a.vo2)p+=.01205f;
    assert(p<.8f);
  }
  assert(grupos.size()==7 && grupos[0]>5);
  for(unsigned i=1;i<7;i++)assert(grupos[i]==5);
  assert(pulsosCalibracionMezclador()==6 && strcmp(estadoCalibracionMezclador(),"FIN")==0);
  reiniciarCalibracionMezclador();pasoCalibracionMezclador(318,0,a);pasoCalibracionMezclador(320,0,a);
  assert(strcmp(estadoCalibracionMezclador(),"ERROR")==0 && !a.vaire && !a.vo2);
  for(float mal : {NAN,.8f,-.02f,.1f}) {
    reiniciarCalibracionMezclador();pasoCalibracionMezclador(200,mal,a);
    assert(strcmp(estadoCalibracionMezclador(),"ERROR")==0 && !a.vaire && !a.vo2);
  }
  puts("OK: conversion ADC5001valores, mezclador, arranque cerrado, 3x5ticks por linea, FIN, invalidez y huecos");
}
