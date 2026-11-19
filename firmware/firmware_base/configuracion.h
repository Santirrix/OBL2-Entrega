#pragma once

const int  VERSION_PROTOCOLO = 1;

const char GRUPO[] = "GRUPO-A-C-O";

// Cambiar a true solo para el ensayo de bloqueo del watchdog.
const bool ENSAYO_BLOQUEO_WATCHDOG = false;

// 0 para referencia sin carga; 1 para el ensayo de transmisión por software.
#ifndef ENSAYO_UART_SOFTWARE
#define ENSAYO_UART_SOFTWARE 1
#endif
const unsigned long BAUDIOS_UART_SOFTWARE = 38400;
const unsigned char PIN_RX_PROCESAMIENTO = 8;
const unsigned char PIN_TX_PROCESAMIENTO = 9;
// Habilitar la medicion calibrada de flujo y volumen.
#ifndef ENSAYO_CALIBRACION_FLUJO
#define ENSAYO_CALIBRACION_FLUJO 1
#endif
#ifndef ENSAYO_CALIBRACION_O2
#define ENSAYO_CALIBRACION_O2 1
#endif
#ifndef ENSAYO_CALIBRACION_MEZCLADOR
#define ENSAYO_CALIBRACION_MEZCLADOR 0
#endif
#if ENSAYO_CALIBRACION_MEZCLADOR
const char FIRMWARE[] = "0.8-mezclador";
#else
const char FIRMWARE[] = "0.8-medicion";
#endif

// ----------------------------------------------------------- Modo ingeniería

// En modo ingeniería los parámetros se cargan acá y la base de tiempo es el tick del banco.

const bool MODO_INGENIERIA = true;

extern int vt_ml, fr_x10, ie_x10, peep_x10, plim_x10, fio2_pct;
