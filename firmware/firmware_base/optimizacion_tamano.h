#pragma once
// 0.12.9: opciones de optimizacion de tamano declaradas en el propio codigo, para que el sketch entre en un
// Arduino Uno estandar del IDE (32256 bytes) sin un perfil de placa propio. Va como primera linea de cada .cpp
// y del .ino, porque un pragma solo afecta a las funciones que se compilan despues de el.
// No cambian la logica del programa, solo como la traduce el compilador:
//   - no-inline-functions-called-once: no copia dentro de quien la llama una funcion que se usa una sola vez;
//   - no-gcse: sin eliminacion global de subexpresiones comunes, que en AVR agranda el codigo;
//   - no-split-wide-types: no parte en registros sueltos las variables de 32 bits.
// Uno estandar, modo ingenieria: 32928 -> 30782 bytes; clinico: 32268 -> 29742 bytes (avr-gcc 7.3, AVR 1.8.6).
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC optimize("no-inline-functions-called-once", "no-gcse", "no-split-wide-types")
#endif
