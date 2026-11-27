#include "Arduino.h"
#include "SoftwareSerial.h"
#include <iostream>
#include <cstdlib>
#include "../firmware_base/firmware_base.ino"
#include "../firmware_base/configuracion.h"
#include "../firmware_base/enlace_procesamiento.h"

PuertoSimulado Serial;
std::vector<uint8_t> bytesSoftware;
unsigned long baudiosSoftware = 0;
bool recepcionSoftware = false;
unsigned long reloj = 0;
bool vioSensores=false;
unsigned long millis() { return reloj; }
unsigned long micros() { static unsigned long t=0; return ++t; }

static bool heartbeatAutomatico=true;
static std::vector<std::string> recibidasUart;
static void peer(uint8_t b) {
  static std::vector<uint8_t> trama;
  trama.push_back(b);if(trama.size()<4)return;
  const size_t n=trama[2]=='D' ? trama[3]+6:28;
  if(trama.size()<n)return;
  recibidasUart.push_back(std::string(trama.begin(),trama.end()));
  if(trama[2]=='S' && heartbeatAutomatico && validarEstado(trama.data())) {
    uint8_t h[11];codificarHeartbeat(h,trama.data());
    auto &u=uartSimulada();if(u.posicion==u.rx.size()){u.rx.clear();u.posicion=0;}
    for(uint8_t x:h)u.rx.push_back(x);
  }
  trama.clear();
}

#if defined(PRUEBA_WATCHDOG_PERSISTENTE)
// Solo en PC, junto a -DPRUEBA_HOST para sustituir supervision.cpp.
void iniciarSupervision() {}
void alimentarWatchdog() {}
bool reinicioPorWatchdog() { return true; }
#endif

int main(int argc,char **argv) {
  uartSimulada().enviar=peer;
  if (argc==7 && !configurarParametros(std::atoi(argv[1]),std::atoi(argv[2]),
      std::atoi(argv[3]),std::atoi(argv[4]),std::atoi(argv[5]),std::atoi(argv[6]))) {
    std::cerr << "Parametros fuera de rango\n";
    return 2;
  }
  setup();
  reloj=500;
  loop();
  std::cout << Serial.salida << std::flush;
  std::string linea;
  while (std::getline(std::cin,linea)) {
    if(linea=="@U") {
      Serial.salida.clear();loop();std::cout<<Serial.salida;
      for(const auto &r:recibidasUart){std::cout<<"!";for(unsigned char b:r){const char *h="0123456789ABCDEF";std::cout<<h[b>>4]<<h[b&15];}std::cout<<"\n";}
      recibidasUart.clear();std::cout<<"!FIN\n"<<std::flush;continue;
    }
    if(linea.substr(0,3)=="@H,"){heartbeatAutomatico=linea[3]!='0';continue;}
    if(linea.substr(0,3)=="@E,"){uartSimulada().espacio=(uint8_t)std::atoi(linea.c_str()+3);continue;}
    if(linea.substr(0,3)=="@R,") {
      auto &u=uartSimulada();if(u.posicion==u.rx.size()){u.rx.clear();u.posicion=0;}
      for(size_t i=3;i+1<linea.size();i+=2)u.rx.push_back((uint8_t)std::strtoul(linea.substr(i,2).c_str(),nullptr,16));
      Serial.salida.clear();do{loop();}while(u.posicion<u.rx.size());
      std::cout<<Serial.salida<<std::flush;continue;
    }

    if(linea.size()>=3 && linea.substr(0,3)=="@B,") {
      // Solo en PC: inyectar bytes sin agregar LF para probar entradas parciales.
      const std::string hex=linea.substr(3);
      if(hex.size()%2)return 3;
      Serial.entrada.clear();
      for(size_t i=0;i<hex.size();i+=2) {
        char *fin=nullptr;const std::string par=hex.substr(i,2);
        const unsigned long b=std::strtoul(par.c_str(),&fin,16);
        if(!fin || *fin || b>255)return 3;
        Serial.entrada.push_back((char)b);
      }
      Serial.posicion=0;Serial.salida.clear();
      do {loop();} while(Serial.available());
      std::cout<<Serial.salida<<std::flush;continue;
    }
    if(linea.size()>3 && linea.substr(0,3)=="@T,") {
      reloj=std::strtoul(linea.c_str()+3,nullptr,10);
      Serial.entrada.clear();Serial.posicion=0;Serial.salida.clear();loop();
      std::cout<<Serial.salida<<std::flush;continue;
    }
    if (linea.size()>3 && linea[1]=='S') {
      // Reloj simulado independiente del numero de tick: saltos/reinicios de
      // la sesion USB no alteran el supervisor del enlace. @T permite avanzar
      // este reloj sin enviar ninguna muestra clinica.
      if(vioSensores)reloj+=10;
      vioSensores=true;
    }
    Serial.entrada=linea+"\n";
    Serial.posicion=0;
    Serial.salida.clear();
    bytesSoftware.clear();
    do { loop(); } while (Serial.available());
    std::cout << Serial.salida << std::flush;
  }
}
