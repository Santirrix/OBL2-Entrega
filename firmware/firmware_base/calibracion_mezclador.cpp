#include "optimizacion_tamano.h"
#include "calibracion_mezclador.h"
#include <math.h>

namespace {
enum Estado { CERO, LLENADO, PAUSA, PULSO, FIN, ERROR };
Estado estado = CERO;
unsigned contador = 0;
unsigned pulsos = 0;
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
  iniciada = false;
}

void pasoCalibracionMezclador(unsigned long tick, float presBar, Actuadores &a) {
  a = Actuadores{};
  if (iniciada && tick != ultimoTick + 1) estado = ERROR;
  iniciada = true;
  ultimoTick = tick;
  if (!isfinite(presBar) || presBar >= 0.8f || presBar < -.01f) estado = ERROR;

  switch (estado) {
    case CERO:
      // El llamador solo entra despues del cero ADC. No volver a poner a cero
      // una medida ya corregida. Mantener los primeros 2 s sin abrir lineas.
      if (presBar > .05f) estado = ERROR;
      else if (tick >= 200) {contador=0;estado=LLENADO;}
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
