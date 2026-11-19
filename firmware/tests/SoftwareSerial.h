#pragma once
#include <stdint.h>
#include <vector>

extern std::vector<uint8_t> bytesSoftware;
extern unsigned long baudiosSoftware;
extern bool recepcionSoftware;

class SoftwareSerial {
public:
  SoftwareSerial(uint8_t, uint8_t) {}
  void begin(unsigned long baudios) { baudiosSoftware = baudios; recepcionSoftware = true; }
  void stopListening() { recepcionSoftware = false; }
  void write(uint8_t dato) { bytesSoftware.push_back(dato); }
};
