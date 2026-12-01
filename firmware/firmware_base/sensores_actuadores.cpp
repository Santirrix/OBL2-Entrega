#include "optimizacion_tamano.h"
#include "configuracion.h"
#include "sensores_actuadores.h"
#if MODO_INGENIERIA
#include "protocolo_sesion.h"
void aplicarActuadores(unsigned long tick,const Actuadores &a){enviarActuadores(tick,a);}
#else
#include <Arduino.h>
#include "calibracion_piloto.h"
#if defined(__AVR__)
#include <avr/io.h>
#endif
static void pwm(uint8_t valor){
#if defined(__AVR__)
 OCR2B=valor;
#else
 analogWrite(3,valor);
#endif
}
void iniciarSalidasClinicas(){
 digitalWrite(4,LOW);digitalWrite(5,LOW);digitalWrite(6,LOW);digitalWrite(3,LOW);
 pinMode(4,OUTPUT);pinMode(5,OUTPUT);pinMode(6,OUTPUT);pinMode(3,OUTPUT);
#if defined(__AVR__)
 TCCR2A=_BV(COM2B1)|_BV(WGM20);TCCR2B=_BV(CS20);OCR2B=0;
#endif
}
void aplicarActuadores(unsigned long tick,const Actuadores &a){
 (void)tick;digitalWrite(4,a.vo2 ? HIGH:LOW);digitalWrite(5,a.vaire ? HIGH:LOW);
 digitalWrite(6,a.vinsp ? HIGH:LOW);pwm(corregirPiloto(a.piloto));
}
#endif
