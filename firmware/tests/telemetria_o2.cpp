#include "Arduino.h"
#include "SoftwareSerial.h"
#include <assert.h>
#include <cmath>
#include "../firmware_base/firmware_base.ino"
#include "../firmware_base/medicion_o2.h"
#include "../firmware_base/calibracion_sensores.h"

PuertoSimulado Serial;
std::vector<uint8_t> bytesSoftware;
unsigned long baudiosSoftware = 0;
bool recepcionSoftware = false;
unsigned long millis() { return 0; }
unsigned long micros() { return 123; }

static std::string trama(const std::string &cuerpo) {
  unsigned x = 0;
  for (unsigned char c : cuerpo) x ^= c;
  char fin[5];
  snprintf(fin, sizeof fin, "*%02X\n", x);
  return "$" + cuerpo + fin;
}

int main() {
  const long aireUv = std::lround((20.95f - O2_OFFSET) / O2_GANANCIA);
  const long puroUv = std::lround((100.0f - O2_OFFSET) / O2_GANANCIA);
  assert(std::fabs(oxigenoReferenciaPct(aireUv) - 20.95f) < .005f);
  assert(std::fabs(oxigenoReferenciaPct(puroUv) - 100.0f) < .005f);
  assert(oxigenoReferenciaPct(puroUv) > oxigenoReferenciaPct(aireUv));
  setup();
  const std::string sensores = "S,0," + std::to_string(std::lround(DP_CERO_PA*60)) +
      "," + std::to_string(std::lround(PAW_CERO_MV)) +
      "," + std::to_string(std::lround(PRES_CERO_MV)) +
      "," + std::to_string(aireUv) + ",1";
  Serial.entrada = trama("K,1,10,60") + trama(sensores);
  loop();
  const char fase = (std::lround(DP_CERO_PA*60)/60.0f >= DP_CERO_PA) ? 'I' : 'E';
  const std::string esperada =
    trama("P,0,400,200,20,150,350,100") +
    trama(std::string("D,0,juego=") + JUEGO_SENSORES) +
    trama("A,0,0,0,0,0,0") +
    trama(std::string("T,0,0,0,0,") + fase) +
    trama("E,0,REINICIO,inicio firmware") +
    trama("D,0,ram=-1 control_us=0 o2_x100=2095");
  assert(Serial.salida == esperada);
  puts("OK: conversion O2 y trama D del sketch real");
}
