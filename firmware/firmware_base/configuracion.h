#pragma once
#ifndef MODO_INGENIERIA
#define MODO_INGENIERIA 1
#endif
#define VERSION_CLINICA "0.12.8-vol"

const int  VERSION_PROTOCOLO = 1;

const char GRUPO[] = "GRUPO-A-C-O";

// Bateria de plomo 12 V en A3 (divisor 100k/33k, fondo de escala 20,15 V). Alarma tecnica BAT_BAJA con
// histeresis: se activa bajo 11,0 V y se resuelve sobre 11,5 V, cada una sostenida 5 s (5 lecturas de 1 s).
const unsigned BATERIA_BAJA_MV = 11000;
const unsigned BATERIA_NORMAL_MV = 11500;
const unsigned char BATERIA_SEGUNDOS = 5;

// Cambiar a true solo para el ensayo de bloqueo del watchdog.
const bool ENSAYO_BLOQUEO_WATCHDOG = false;
#ifndef ENSAYO_TIEMPOS_MCU
#define ENSAYO_TIEMPOS_MCU 0
#endif
#ifndef ENSAYO_EQUIPO
#define ENSAYO_EQUIPO 0
#endif
#ifndef ENSAYO_DIAGNOSTICO_RECURSOS
#define ENSAYO_DIAGNOSTICO_RECURSOS 0
#endif
#ifndef ENSAYO_DIAGNOSTICO_CONTROL
#define ENSAYO_DIAGNOSTICO_CONTROL 0
#endif

// 0 para referencia sin carga; 1 para el ensayo de transmisiÃƒÆ’Ã‚Â³n por software.
#ifndef ENSAYO_UART_SOFTWARE
#define ENSAYO_UART_SOFTWARE 1
#endif
// 19200 desde 0.12.5: a 38400 la deteccion del bit de arranque por PCINT0 perdia bytes con el USB del banco
// cargado (ensayo fisico del 27/11). Ocupacion medida < 45 %.
const unsigned long BAUDIOS_UART_SOFTWARE = 19200;
const unsigned char PIN_RX_PROCESAMIENTO = 8;
const unsigned char PIN_TX_PROCESAMIENTO = 9;
#ifndef ENSAYO_COM_PROCESAMIENTO
#define ENSAYO_COM_PROCESAMIENTO 0
#endif
#if ENSAYO_EQUIPO && ENSAYO_COM_PROCESAMIENTO
#error "No mezclar ensayos de equipo y de comunicacion."
#endif
// Temporal: contadores de recepcion USB para diagnosticar muestras sin A.
// Volver a0 al terminar el diagnostico.
#ifndef ENSAYO_DIAGNOSTICO_USB
#define ENSAYO_DIAGNOSTICO_USB 0
#endif
// Compatibilidad temporal de TX para Wokwi; usar0 en la placa fisica.
#ifndef ENSAYO_WOKWI_TX_USB
#define ENSAYO_WOKWI_TX_USB 0
#endif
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
// Jeringa virtual de 1 L: aire conocido, DP digital desde el primer tick.
#ifndef ENSAYO_CALIBRACION_JERINGA
#define ENSAYO_CALIBRACION_JERINGA 0
#endif
#ifndef MODO_CONTROL_VENTILACION
#define MODO_CONTROL_VENTILACION 1
#endif
#if MODO_CONTROL_VENTILACION && ENSAYO_CALIBRACION_MEZCLADOR
#error "Seleccionar ventilacion o calibracion del mezclador."
#endif
// Adquisicion O2: 1 solo durante calibracion_o2, con todas las valvulas cerradas.
#ifndef ENSAYO_O2_ADC_AIRE
#define ENSAYO_O2_ADC_AIRE 0
#endif
#if MODO_CONTROL_VENTILACION && ENSAYO_O2_ADC_AIRE
#error "Desactivar ENSAYO_O2_ADC_AIRE para ventilar."
#endif
#if ENSAYO_CALIBRACION_JERINGA && (MODO_CONTROL_VENTILACION || ENSAYO_CALIBRACION_MEZCLADOR || ENSAYO_O2_ADC_AIRE)
#error "Jeringa, mezclador, O2 y control son perfiles separados."
#endif
#if ENSAYO_CALIBRACION_MEZCLADOR && ENSAYO_O2_ADC_AIRE
#error "Desactivar el ensayo de O2 para calibrar el mezclador."
#endif
#if MODO_CONTROL_VENTILACION
#if ENSAYO_TIEMPOS_MCU
const char FIRMWARE[] = "0.10.5-time";
#else
#if MODO_INGENIERIA
const char FIRMWARE[] = VERSION_CLINICA;
#else
const char FIRMWARE[] = VERSION_CLINICA;
#endif
#endif
#elif ENSAYO_CALIBRACION_MEZCLADOR
const char FIRMWARE[] = "0.10.2-mix";
#elif ENSAYO_CALIBRACION_JERINGA
const char FIRMWARE[] = "0.10.2-flujo";
#else
const char FIRMWARE[] = "0.10-adc-cal";
#endif

#if ENSAYO_TIEMPOS_MCU && (!MODO_CONTROL_VENTILACION || ENSAYO_EQUIPO || ENSAYO_COM_PROCESAMIENTO)
#error "Medir con perfil normal de control, sin inyeccion de fallas."
#endif

// ----------------------------------------------------------- Modo ingenierÃƒÆ’Ã‚Â­a

// En modo ingenierÃƒÆ’Ã‚Â­a los parÃƒÆ’Ã‚Â¡metros se cargan acÃƒÆ’Ã‚Â¡ y la base de tiempo es el tick del banco.

// MODO_INGENIERIA es una seleccion de compilacion, no una orden remota.

extern int vt_ml, fr_x10, ie_x10, peep_x10, plim_x10, fio2_pct;

#include <stdint.h>
bool configurarParametros(int vt, int fr, int ie, int peep, int plim, int fio2);
uint32_t revisionParametros();

// Solo para ensayos: omitir inicios logicos, manteniendo CPU y puerto activos.
#ifndef ENSAYO_FALLO_SECUENCIADOR
#define ENSAYO_FALLO_SECUENCIADOR 0
#endif
#ifndef ENSAYO_APNEA_DESDE
#define ENSAYO_APNEA_DESDE 1000UL
#endif
#ifndef ENSAYO_APNEA_HASTA
#define ENSAYO_APNEA_HASTA 1800UL
#endif

#if ENSAYO_FALLO_SECUENCIADOR && ENSAYO_APNEA_HASTA <= ENSAYO_APNEA_DESDE
#error "La ventana de fallo del secuenciador debe tener fin posterior al inicio."
#endif

#if !MODO_INGENIERIA && (!MODO_CONTROL_VENTILACION || ENSAYO_EQUIPO || ENSAYO_COM_PROCESAMIENTO || ENSAYO_TIEMPOS_MCU || ENSAYO_DIAGNOSTICO_USB)
#error "Perfil clinico: control normal, sin inyecciones del banco ni instrumentacion USB."
#endif
