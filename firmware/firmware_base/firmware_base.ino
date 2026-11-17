// Base de simulación adaptada del ejemplo docente del banco ORT 2026.
#include <Arduino.h>
#include <stdlib.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>

// ----------------------------------------------------------- Identificación
const int  VERSION_PROTOCOLO = 1;
const char GRUPO[] = "GRUPO-A-C-O";
const char FIRMWARE[] = "0.1";

// ----------------------------------------------------------- Modo ingeniería
// En modo ingeniería los parámetros se cargan acá y la base de tiempo es el tick del banco.
const bool MODO_INGENIERIA = true;
int vt_ml    = 400;    // volumen corriente (mL)
int fr_x10   = 200;    // frecuencia (rpm x 10)
int ie_x10   = 20;     // relación I:E, parte espiratoria x 10 (20 = 1:2,0)
int peep_x10 = 150;     // PEEP (cmH2O x 10)
int plim_x10 = 350;    // límite de presión (cmH2O x 10)
int fio2_pct = 100;     // FiO2 (%)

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

void enviarActuadores(unsigned long tick, const Actuadores &a);
void controlar(unsigned long tick, const Sensores &s, Actuadores &a);

long dt_ms = 0, escala_dp = 0;

// ----------------------------------------------------------- Comunicación
bool conectado = false;
unsigned long ultimaPresentacion = 0;
char linea[65];
uint8_t largo = 0;
bool finCR = false;
bool descartar = false;

uint8_t calcularChecksum(const char *cuerpo, const char *fin) {
  uint8_t x = 0;
  for (const char *p = cuerpo; p < fin; p++) x ^= (uint8_t)*p;
  return x;
}

// Envía "$<cuerpo>*CC\n".
void enviar(const char *cuerpo) {
  char cc[3];
  snprintf(cc, sizeof cc, "%02X", (unsigned)calcularChecksum(cuerpo, cuerpo + strlen(cuerpo)));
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
void controlar(unsigned long, const Sensores &, Actuadores &a) {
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
int hex(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  return -1;
}

bool entero(const char *campo, long &valor) {
  const char *digito = *campo == '-' ? campo + 1 : campo;
  if (*digito < '0' || *digito > '9') return false;
  char *fin;
  errno = 0;
  valor = strtol(campo, &fin, 10);
  return !*fin && errno != ERANGE && valor >= INT32_MIN && valor <= INT32_MAX;
}

void procesarLinea(char *l) {
  if (l[0] != '$') return;
  char *asterisco = strchr(l + 1, '*');
  if (!asterisco || strlen(asterisco + 1) != 2) return;
  int alto = hex(asterisco[1]), bajo = hex(asterisco[2]);
  if (alto < 0 || bajo < 0 || calcularChecksum(l + 1, asterisco) != alto * 16 + bajo) return;
  *asterisco = '\0';
  if (l[1] == '\0' || l[2] != ',') return;

  const char tipo = l[1];
  const uint8_t esperados = tipo == 'K' ? 3 : tipo == 'S' ? 6 : tipo == 'X' ? 2 : 0;
  char *campo = l + 3;
  long valores[6];
  for (uint8_t i = 0; i < esperados; ++i) {
    char *coma = strchr(campo, ',');
    if ((coma != nullptr) != (i + 1 < esperados)) return;
    if (coma) *coma = '\0';
    // X termina con un motivo textual. Los campos numéricos son obligatorios.
    if (tipo == 'X' && i == 1) {
      if (!*campo) return;
    } else if (!entero(campo, valores[i])) {
      return;
    }
    if (coma) campo = coma + 1;
  }

  if (tipo == 'K' && !conectado && valores[0] == VERSION_PROTOCOLO &&
      valores[1] > 0 && valores[2] > 0) {
    dt_ms = valores[1];
    escala_dp = valores[2];
    conectado = true;
    enviarParametros(0);
  } else if (tipo == 'S' && conectado && valores[0] >= 0 &&
             valores[5] >= 0 && valores[5] <= 255) {
    unsigned long tick = (unsigned long)valores[0];
    Sensores sensores = {valores[1], valores[2], valores[3], valores[4], (int)valores[5]};
    Actuadores actuadores;
    controlar(tick, sensores, actuadores);
    enviarActuadores(tick, actuadores);
    if (tick % 4 == 0) enviarTelemetria(tick);
  } else if (tipo == 'X' && conectado && valores[0] >= 0) {
    conectado = false;
    dt_ms = escala_dp = 0;
    ultimaPresentacion = millis();
  }
}

void setup() {
  Serial.begin(250000);
}

void loop() {
  if (MODO_INGENIERIA && !conectado && millis() - ultimaPresentacion >= 500) {
    ultimaPresentacion = millis();
    enviarPresentacion();
  }
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n') {
      if (!descartar && largo) {
        linea[largo] = '\0';
        procesarLinea(linea);
      }
      largo = 0;
      finCR = descartar = false;
    } else if (!descartar) {
      if (finCR) descartar = true;
      else if (c == '\r') finCR = true;
      else if (c < ' ' || c > '~' || largo == sizeof(linea) - 1) descartar = true;
      else linea[largo++] = c;
    }
  }
}


