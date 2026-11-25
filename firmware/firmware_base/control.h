#pragma once
#include <stdint.h>
#include "sensores_actuadores.h"

enum MotivoFinEntrega : uint8_t {
  FIN_NINGUNO = 0, FIN_OBJETIVO = 1, FIN_CUOTA = 2, FIN_TIEMPO = 3,
  FIN_PRESION = 4, FIN_DISCONTINUIDAD = 5, FIN_TIEMPO_PRESION = 6
};

struct ResumenRespiracion {
  uint32_t tick;
  float pico, meseta, peep, vti, vte, frecuencia, oxigeno;
  bool mesetaValida, vtiValido, vteValido;
  bool cicloContinuo; // Sin saltos de muestras; independiente de saturacion de flujo.
  bool bloqueoPreventivo; // Predictor positivo, sin implicar fin de entrega.
  bool cortePresion, pulsado, autoPeep; // Corte efectivo: motivos 4 o 6.
  bool compensada, espiracionCompensada, compensacionInhibida, presionFallida;
  int peepReferencia;
  MotivoFinEntrega motivoFinEntrega;
};

void reiniciarControl(long dt_ms);
void controlar(unsigned long tick, const Sensores &sensores, Actuadores &actuadores);
bool extraerResumen(ResumenRespiracion &resumen);
char faseControl();
float volumenRespiratorioMl();

bool ventilacionIniciada();

#include "alarma_paw_baja.h"
bool pawBajaActiva();
bool extraerCambioPawBaja(CambioPawBaja&);

bool extraerFalloSecuenciador();

#include "gestion_gases.h"
bool gasFallaActiva();
bool extraerCambioGas(CambioGas&);
bool extraerDiagnosticoGas(DiagnosticoGas&);
