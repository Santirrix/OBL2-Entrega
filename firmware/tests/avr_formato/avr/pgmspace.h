#pragma once
// SOLO PC: permite probar la rama compacta del serializador. No emula un AVR.
#define PROGMEM
#define PSTR(texto) texto
#define pgm_read_byte(p) (*(const unsigned char *)(p))
