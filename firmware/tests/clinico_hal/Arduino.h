#pragma once
#include <stdint.h>
#include <string>
#include "../SoftwareSerial.h"
#define OUTPUT 1
#define INPUT 0
#define DEFAULT 1
#define HIGH 1
#define LOW 0
#define A0 14
#define A1 15
#define A2 16
#define A3 17
extern uint32_t relojClinico;
extern unsigned modosClinicos[20],adcClinico[4],nAdcClinico[4],pwmClinico,referenciaClinica;
struct PuertoSimulado {std::string entrada,salida;void begin(unsigned long){}int available(){return entrada.size();}int read(){return -1;}void write(char c){salida+=c;}void print(const char*s){salida+=s;}void flush(){}};
extern PuertoSimulado Serial;
inline void pinMode(uint8_t p,int m){modosClinicos[p]=m;}
inline void digitalWrite(uint8_t p,int v){uartSimulada().pines[p]=(uint8_t)v;}
inline int digitalRead(uint8_t p){return uartSimulada().pines[p];}
inline void analogReference(unsigned x){referenciaClinica=x;}
inline int analogRead(unsigned p){++nAdcClinico[p-A0];relojClinico+=104;return adcClinico[p-A0];}
inline void analogWrite(unsigned p,unsigned v){if(p==3)pwmClinico=v;}
inline unsigned long millis(){return relojClinico/1000;}
inline unsigned long micros(){return relojClinico;}
inline void delay(unsigned ms){relojClinico+=ms*1000;}
