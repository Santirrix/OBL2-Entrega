#include "Arduino.h"
#include "SoftwareSerial.h"
#include <iostream>
#include <cstdlib>
#include "../firmware_base/firmware_base.ino"
#include "../firmware_base/configuracion.h"

PuertoSimulado Serial;
std::vector<uint8_t> bytesSoftware;
unsigned long baudiosSoftware = 0;
bool recepcionSoftware = false;
unsigned long reloj = 0;
unsigned long millis() { return reloj; }
unsigned long micros() { static unsigned long t=0; return ++t; }

int main(int argc,char **argv) {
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
    if (linea.size()>3 && linea[1]=='S') {
      reloj=500+std::strtoul(linea.c_str()+3,nullptr,10)*10;
    }
    Serial.entrada=linea+"\n";
    Serial.posicion=0;
    Serial.salida.clear();
    bytesSoftware.clear();
    do { loop(); } while (Serial.available());
    std::cout << Serial.salida << std::flush;
  }
}
