#pragma once
#include <stdint.h>
class UartTemporizada {
 public:
  void begin(uint32_t baudios);
  int available();
  int read();
  uint8_t espacioTX();
  void write(uint8_t dato);
};
