#pragma once
#include <stdio.h>
#if defined(__AVR__)
#include <avr/pgmspace.h>
// Los formatos literales permanecen en flash; salida siempre en SRAM.
#define FORMATEAR_SERIE(destino,tamano,formato,...) \
  snprintf_P(destino,tamano,PSTR(formato), ##__VA_ARGS__)
#else
#define FORMATEAR_SERIE snprintf
#endif
