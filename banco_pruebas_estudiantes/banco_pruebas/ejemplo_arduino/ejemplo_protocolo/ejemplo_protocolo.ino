/*
  Ejemplo del protocolo USB con el banco de pruebas – Obligatorio 2, Opción A
  Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026

  Este sketch NO ventila: solo muestra cómo presentarse al banco, validar las
  tramas, leer la trama S y responder la trama A en cada tick. Es un punto de
  partida para que el grupo construya su firmware.

  Lo que el grupo debe completar está marcado con  >>> A COMPLETAR.
  Formato de las tramas: ver la sección 4 del manual del banco de pruebas.
*/

#include <Arduino.h>
#include <stdlib.h>
#include <string.h>

// ----------------------------------------------------------- Identificación
const int  VERSION_PROTOCOLO = 1;
const char GRUPO[] = "GRUPO0";       // >>> A COMPLETAR: identificador del grupo (sin comas)
const char FIRMWARE[] = "0.1";

// ----------------------------------------------------------- Modo ingeniería
// En modo ingeniería los parámetros se cargan acá y la base de tiempo es el tick del banco.
const bool MODO_INGENIERIA = true;
int vt_ml    = 420;    // volumen corriente (mL)
int fr_x10   = 200;    // frecuencia (rpm x 10)
int ie_x10   = 20;     // relación I:E, parte espiratoria x 10 (20 = 1:2,0)
int peep_x10 = 80;     // PEEP (cmH2O x 10)
int plim_x10 = 350;    // límite de presión (cmH2O x 10)
int fio2_pct = 60;     // FiO2 (%)

// ----------------------------------------------------------- Capa de sensores y actuadores
struct Sensores {
  long dp;        // cuentas del SDP810 (dividir por la escala recibida en K)
  long paw_mv;    // salida del MPX5010DP (mV)
  long pres_mv;   // salida del MPX5100DP (mV)
  long o2_uv;     // salida de la celda de O2 (uV)
  int  din;       // bit 0: alimentación principal
};

struct Actuadores {
  uint8_t vo2, vaire, vinsp, piloto, buzzer;
};

int escala_dp = 60;   // cuentas por Pa, informado por el banco en la trama K

// ----------------------------------------------------------- Comunicación
bool conectado = false;
unsigned long ultimaPresentacion = 0;
char linea[72];
uint8_t largo = 0;

uint8_t calcularChecksum(const char *cuerpo, const char *fin) {
  uint8_t x = 0;
  for (const char *p = cuerpo; p < fin; p++) x ^= (uint8_t)*p;
  return x;
}

// Envía "$<cuerpo>*CC\n".
void enviar(const char *cuerpo) {
  char cc[3];
  snprintf(cc, sizeof cc, "%02X", calcularChecksum(cuerpo, cuerpo + strlen(cuerpo)));
  Serial.write('$');
  Serial.print(cuerpo);
  Serial.write('*');
  Serial.print(cc);
  Serial.write('\n');
}

void enviarPresentacion() {
  char c[64];
  snprintf(c, sizeof c, "H,%d,%s,%s", VERSION_PROTOCOLO, GRUPO, FIRMWARE);
  enviar(c);
}

void enviarParametros(unsigned long tick) {
  char c[64];
  snprintf(c, sizeof c, "P,%lu,%d,%d,%d,%d,%d,%d", tick, vt_ml, fr_x10, ie_x10, peep_x10, plim_x10, fio2_pct);
  enviar(c);
}

void enviarActuadores(unsigned long tick, const Actuadores &a) {
  char c[64];
  snprintf(c, sizeof c, "A,%lu,%u,%u,%u,%u,%u", tick, a.vo2, a.vaire, a.vinsp, a.piloto, a.buzzer);
  enviar(c);
}

// ----------------------------------------------------------- Control
void controlar(unsigned long tick, const Sensores &s, Actuadores &a) {
  // >>> A COMPLETAR: conversión de los sensores, ciclo ventilatorio, mezclador,
  //     PEEP, límite de presión y alarmas. Este ejemplo deja todo cerrado.
  a.vo2 = 0;
  a.vaire = 0;
  a.vinsp = 0;
  a.piloto = 0;
  a.buzzer = 0;
}

void enviarTelemetria(unsigned long tick) {
  // >>> A COMPLETAR: presión (cmH2O x 10), flujo (L/min x 10), volumen (mL) y fase (I, P o E).
  char c[64];
  snprintf(c, sizeof c, "T,%lu,%d,%d,%d,%c", tick, 0, 0, 0, 'E');
  enviar(c);
}

// ----------------------------------------------------------- Recepción de tramas
void procesarLinea(char *l) {
  if (l[0] != '$') return;
  char *asterisco = strrchr(l, '*');
  if (asterisco == NULL) return;
  uint8_t recibido = (uint8_t)strtol(asterisco + 1, NULL, 16);
  if (calcularChecksum(l + 1, asterisco) != recibido) return;   // trama inválida: se descarta
  *asterisco = '\0';

  char tipo = l[1];
  char *campo = strtok(l + 2, ",");   // primer campo después del tipo

  if (tipo == 'K') {
    // K,proto,dt_ms,escala_dp
    strtok(NULL, ",");                 // dt_ms (10)
    char *escala = strtok(NULL, ",");
    if (escala) escala_dp = atoi(escala);
    conectado = true;
    enviarParametros(0);
  } else if (tipo == 'S' && conectado) {
    // S,tick,dp,paw_mv,pres_mv,o2_uv,din
    unsigned long tick = strtoul(campo, NULL, 10);
    Sensores s;
    s.dp      = strtol(strtok(NULL, ","), NULL, 10);
    s.paw_mv  = strtol(strtok(NULL, ","), NULL, 10);
    s.pres_mv = strtol(strtok(NULL, ","), NULL, 10);
    s.o2_uv   = strtol(strtok(NULL, ","), NULL, 10);
    s.din     = atoi(strtok(NULL, ","));

    Actuadores a;
    controlar(tick, s, a);
    enviarActuadores(tick, a);          // siempre primero la trama A
    if (tick % 4 == 0) enviarTelemetria(tick);   // 25 por segundo
  } else if (tipo == 'X') {
    conectado = false;                  // fin de la prueba
  }
}

void setup() {
  Serial.begin(250000);
}

void loop() {
  // Presentación cada 500 ms hasta que el banco responda con K.
  if (MODO_INGENIERIA && !conectado && millis() - ultimaPresentacion >= 500) {
    ultimaPresentacion = millis();
    enviarPresentacion();
  }
  // Lectura no bloqueante del puerto: se arma la línea carácter a carácter.
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n') {
      linea[largo] = '\0';
      procesarLinea(linea);
      largo = 0;
    } else if (c != '\r') {
      if (largo < sizeof(linea) - 1) linea[largo++] = c;
      else largo = 0;                   // línea demasiado larga: se descarta
    }
  }
}
