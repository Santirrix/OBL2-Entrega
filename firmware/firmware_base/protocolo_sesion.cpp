// Adaptado del ejemplo de protocolo del banco ORT 2026.

#include <Arduino.h>

#include <stdlib.h>

#include <errno.h>

#include <stdio.h>

#include <string.h>

#include "configuracion.h"

#include "control.h"

#include "diagnostico.h"

#include "supervision.h"
#include "ensayo_uart.h"
#include "medicion_flujo.h"
#include "medicion_o2.h"
#include "calibracion_sensores.h"
#include "calibracion_mezclador.h"
#include <math.h>

#include "protocolo_sesion.h"

long dt_ms = 0, escala_dp = 0;
static uint32_t revisionInformada = 0;

// ----------------------------------------------------------- Comunicación

bool conectado = false;

static unsigned long ultimaPresentacion = 0;

static char linea[65];

static uint8_t largo = 0;

static bool finCR = false;

static bool descartar = false;

static bool reinicioPendiente = true;
#if ENSAYO_CALIBRACION_O2 || ENSAYO_CALIBRACION_FLUJO
static float oxigenoMedidoPct = 20.95f;
static float presionMedida = 0;
#endif

static uint16_t invalidasPendientes = 0;

static void registrarInvalida() {

  if (invalidasPendientes != UINT16_MAX) ++invalidasPendientes;

}

static uint8_t calcularChecksum(const char *cuerpo, const char *fin) {

  uint8_t x = 0;

  for (const char *p = cuerpo; p < fin; p++) x ^= (uint8_t)*p;

  return x;

}

// Envía "$<cuerpo>*CC\n".

static void enviar(const char *cuerpo) {

  char cc[3];

  snprintf(cc, sizeof cc, "%02X", (unsigned)calcularChecksum(cuerpo, cuerpo + strlen(cuerpo)));

  Serial.write('$');

  Serial.print(cuerpo);

  Serial.write('*');

  Serial.print(cc);

  Serial.write('\n');

}

static void enviarPresentacion() {

  char c[64];

  snprintf(c, sizeof c, "H,%d,%s,%s", VERSION_PROTOCOLO, GRUPO, FIRMWARE);

  enviar(c);

}

static void enviarParametros(unsigned long tick) {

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

static void enviarTelemetria(unsigned long tick) {

  // >>> A COMPLETAR: presión (cmH2O x 10), flujo (L/min x 10), volumen (mL) y fase (I, P o E).

  char c[64];

#if MODO_CONTROL_VENTILACION
  snprintf(c, sizeof c, "T,%lu,%ld,%ld,%ld,%c", tick,
           lroundf(presionMedida * 10), lroundf(flujoLmin() * 10),
           lroundf(volumenRespiratorioMl()), faseControl());
#elif ENSAYO_CALIBRACION_FLUJO
  snprintf(c, sizeof c, "T,%lu,%ld,%ld,%ld,%c", tick,
           lroundf(presionMedida * 10), lroundf(flujoLmin() * 10), lroundf(volumenIntegradoMl()),
           flujoLmin() >= 0 ? 'I' : 'E');
#else
  snprintf(c, sizeof c, "T,%lu,%d,%d,%d,%c", tick, 0, 0, 0, 'E');
#endif

  enviar(c);

}

#if MODO_CONTROL_VENTILACION
static void enviarResumen() {
  ResumenRespiracion r;
  if (!extraerResumen(r)) return;
  char meseta[12] = "", vti[12] = "", vte[12] = "";
  if (r.mesetaValida) snprintf(meseta, sizeof meseta, "%ld", lroundf(r.meseta*10));
  if (r.vtiValido) snprintf(vti, sizeof vti, "%ld", lroundf(r.vti));
  if (r.vteValido) snprintf(vte, sizeof vte, "%ld", lroundf(r.vte));
  char cuerpo[60];
  snprintf(cuerpo, sizeof cuerpo, "R,%lu,%ld,%s,%ld,%s,%s,%ld,%ld",
           (unsigned long)r.tick, lroundf(r.pico*10), meseta, lroundf(r.peep*10),
           vti, vte, lroundf(r.frecuencia*10), lroundf(r.oxigeno));
  enviar(cuerpo);
  snprintf(cuerpo, sizeof cuerpo, "D,%lu,lim=%u pulso=%u autopeep=%u",
           (unsigned long)r.tick, (unsigned)r.cortePresion,
           (unsigned)r.pulsado, (unsigned)r.autoPeep);
  enviar(cuerpo);
}
#endif

// ----------------------------------------------------------- Recepción de tramas

static int hex(char c) {

  if (c >= '0' && c <= '9') return c - '0';

  if (c >= 'A' && c <= 'F') return c - 'A' + 10;

  if (c >= 'a' && c <= 'f') return c - 'a' + 10;

  return -1;

}

static bool entero(const char *campo, long &valor) {

  const char *digito = *campo == '-' ? campo + 1 : campo;

  if (*digito < '0' || *digito > '9') return false;

  char *fin;

  errno = 0;

  valor = strtol(campo, &fin, 10);

  return !*fin && errno != ERANGE && valor >= INT32_MIN && valor <= INT32_MAX;

}

static void procesarLinea(char *l) {

  if (l[0] != '$') { registrarInvalida(); return; }

  char *asterisco = strchr(l + 1, '*');

  if (!asterisco || strlen(asterisco + 1) != 2) { registrarInvalida(); return; }

  int alto = hex(asterisco[1]), bajo = hex(asterisco[2]);

  if (alto < 0 || bajo < 0 || calcularChecksum(l + 1, asterisco) != alto * 16 + bajo) { registrarInvalida(); return; }

  *asterisco = '\0';

  if (l[1] == '\0' || l[2] != ',') { registrarInvalida(); return; }

  const char tipo = l[1];

  if (tipo != 'K' && tipo != 'S' && tipo != 'X') { registrarInvalida(); return; }

  const uint8_t esperados = tipo == 'K' ? 3 : tipo == 'S' ? 6 : tipo == 'X' ? 2 : 0;

  char *campo = l + 3;

  long valores[6];

  for (uint8_t i = 0; i < esperados; ++i) {

    char *coma = strchr(campo, ',');

    if ((coma != nullptr) != (i + 1 < esperados)) { registrarInvalida(); return; }

    if (coma) *coma = '\0';

    // X termina con un motivo textual. Los campos numéricos son obligatorios.

    if (tipo == 'X' && i == 1) {

      if (!*campo) { registrarInvalida(); return; }

    } else if (!entero(campo, valores[i])) {

      { registrarInvalida(); return; }

    }

    if (coma) campo = coma + 1;

  }

  if (tipo == 'K' && !conectado && valores[0] == VERSION_PROTOCOLO &&

      valores[1] > 0 && valores[2] > 0) {

    if ((ENSAYO_CALIBRACION_MEZCLADOR || MODO_CONTROL_VENTILACION) && valores[1] != 10) {
      registrarInvalida();
      return;
    }
    dt_ms = valores[1];

    escala_dp = valores[2];

    conectado = true;
    reiniciarMedicionFlujo();
    reiniciarControl(dt_ms);
    revisionInformada = revisionParametros();

    enviarParametros(0);
#if ENSAYO_CALIBRACION_O2 || ENSAYO_CALIBRACION_FLUJO
    char identificacion[48];
    snprintf(identificacion, sizeof identificacion, "D,0,juego=%s", JUEGO_SENSORES);
    enviar(identificacion);
#endif

  } else if (tipo == 'S' && conectado && valores[0] >= 0 &&

             valores[5] >= 0 && valores[5] <= 255) {

    unsigned long tick = (unsigned long)valores[0];

    Sensores sensores = {valores[1], valores[2], valores[3], valores[4], (int)valores[5]};

    Actuadores actuadores;

    const unsigned long inicio = relojMicros();

#if ENSAYO_CALIBRACION_O2 || ENSAYO_CALIBRACION_FLUJO
    presionMedida = presionViaAereaCmH2O(sensores.paw_mv);
    oxigenoMedidoPct = oxigenoCompensadoPct(sensores.o2_uv, presionMedida);
#endif
#if ENSAYO_CALIBRACION_FLUJO
    actualizarMedicionFlujo(tick, sensores.dp, escala_dp, dt_ms, oxigenoMedidoPct);
#endif
    controlar(tick, sensores, actuadores);

    const unsigned long controlUs = relojMicros() - inicio;

    if (reinicioPorWatchdog()) actuadores.buzzer = 1;

    aplicarActuadores(tick, actuadores);
    // Terminar de enviar A antes de ocupar CPU con SoftwareSerial.
    if (ENSAYO_UART_SOFTWARE) Serial.flush();
    transmitirCargaUart(tick);

    if (tick % 4 == 0) enviarTelemetria(tick);
#if MODO_CONTROL_VENTILACION
    enviarResumen();
#endif
    if (revisionInformada != revisionParametros()) {
      enviarParametros(tick);
      revisionInformada = revisionParametros();
    }

    // Agrupar errores limita el tráfico y conserva A como primera respuesta.

    char diagnostico[60];

    if (reinicioPendiente) {

      if (reinicioPorWatchdog()) {

        snprintf(diagnostico, sizeof diagnostico, "E,%lu,WATCHDOG,reinicio watchdog", tick);

      } else {

        snprintf(diagnostico, sizeof diagnostico, "E,%lu,REINICIO,inicio firmware", tick);

      }

      enviar(diagnostico);

      reinicioPendiente = false;

    } else if (invalidasPendientes) {

      snprintf(diagnostico, sizeof diagnostico, "E,%lu,TRAMA_INVALIDA,cantidad=%u",

               tick, (unsigned)invalidasPendientes);

      enviar(diagnostico);

      invalidasPendientes = 0;

    }

    if (tick % 100 == 0) {

#if ENSAYO_CALIBRACION_O2
      snprintf(diagnostico, sizeof diagnostico, "D,%lu,ram=%d control_us=%lu o2_x100=%ld",
               tick, ramLibre(), controlUs, lroundf(oxigenoMedidoPct * 100));
#else
      snprintf(diagnostico, sizeof diagnostico, "D,%lu,ram=%d control_us=%lu",

               tick, ramLibre(), controlUs);
#endif

      enviar(diagnostico);
#if ENSAYO_CALIBRACION_MEZCLADOR
      snprintf(diagnostico, sizeof diagnostico, "D,%lu,mix=%s pulsos=%u",
               tick, estadoCalibracionMezclador(), pulsosCalibracionMezclador());
      enviar(diagnostico);
#endif
    }

#if defined(__AVR__)
    if (ENSAYO_BLOQUEO_WATCHDOG && tick == 50) {
      // A ya se envió. Vaciar UART permite observar el último tick antes del bloqueo.
      Serial.flush();
      while (true) {}
    }
#endif
  } else if (tipo == 'X' && conectado && valores[0] >= 0) {

    conectado = false;

    dt_ms = escala_dp = 0;

    ultimaPresentacion = millis();

  }

}

void iniciarSesion() {

  Serial.begin(250000);
  iniciarEnsayoUart();

}

void atenderSesion() {

  if (MODO_INGENIERIA && !conectado && millis() - ultimaPresentacion >= 500) {

    ultimaPresentacion = millis();

    enviarPresentacion();

  }

  uint16_t atendidos = 0;

  while (Serial.available() > 0 && atendidos++ < 128) {

    char c = (char)Serial.read();

    if (c == '\n') {

      if (descartar) registrarInvalida();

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
