#include "calibracion_mezclador.h"

namespace {
enum Estado { CERO, LLENADO, PAUSA, PULSO, FIN, ERROR };
Estado estado = CERO;
unsigned contador = 0;
unsigned pulsos = 0;
long sumaCero = 0;
float ceroMv = 200;
unsigned long ultimoTick = 0;
bool iniciada = false;

void abrirLinea(Actuadores &a) {
  if (pulsos < 3) a.vaire = 1;
  else a.vo2 = 1;
}
}

void reiniciarCalibracionMezclador() {
  estado = CERO;
  contador = pulsos = 0;
  sumaCero = 0;
  ceroMv = 200;
  iniciada = false;
}

void pasoCalibracionMezclador(unsigned long tick, long pres_mv, Actuadores &a) {
  a = Actuadores{};
  if (iniciada && tick != ultimoTick + 1) estado = ERROR;
  iniciada = true;
  ultimoTick = tick;
  const float presBar = (pres_mv - ceroMv) / 4500.0f;
  if (estado != CERO && (presBar >= 0.8f || pres_mv >= 4900 || pres_mv < 0)) estado = ERROR;

  switch (estado) {
    case CERO:
      sumaCero += pres_mv;
      if (++contador == 200) {
        ceroMv = sumaCero / 200.0f;
        contador = 0;
        estado = LLENADO;
      }
      break;
    case LLENADO:
      if (presBar < 0.4f) a.vaire = 1;
      else {
        estado = PAUSA;
        contador = 0;
      }
      break;
    case PAUSA:
      if (++contador >= 20) {
        if (pulsos == 6) estado = FIN;
        else {
          estado = PULSO;
          contador = 1;
          abrirLinea(a);
        }
      }
      break;
    case PULSO:
      if (contador < 5) {
        ++contador;
        abrirLinea(a);
      } else {
        ++pulsos;
        contador = 0;
        estado = PAUSA;
      }
      break;
    case FIN:
    case ERROR:
      break;
  }
}

const char *estadoCalibracionMezclador() {
  switch (estado) {
    case CERO: return "CERO";
    case LLENADO: return "LLENADO";
    case PAUSA: return "PAUSA";
    case PULSO: return "PULSO";
    case FIN: return "FIN";
    case ERROR: return "ERROR";
  }
  return "ERROR";
}

unsigned pulsosCalibracionMezclador() { return pulsos; }
