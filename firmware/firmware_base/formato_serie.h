#pragma once
#include <stddef.h>
#if defined(__AVR__)
#include <avr/pgmspace.h>
#define TEXTO_SERIE PSTR
#define ALMACEN_SERIE PROGMEM
// Subconjunto: d/u/ld/lu/c/s, S (texto flash) y X con ceros iniciales.
// No enlaza printf. Los formatos literales permanecen en flash.
#define FORMATEAR_SERIE(destino,tamano,formato,...) \
  formatearSerie(destino,tamano,PSTR(formato), ##__VA_ARGS__)
#else
#define FORMATEAR_SERIE formatearSerie
#define TEXTO_SERIE(texto) texto
#define ALMACEN_SERIE
#endif
int formatearSerie(char *destino,size_t capacidad,const char *formato,...);
