#include "optimizacion_tamano.h"
#include <Arduino.h>
#include "configuracion.h"
#include "protecciones_equipo.h"
#include "supervision.h"
#include "control.h"
#include "enlace_procesamiento.h"
#if ENSAYO_EQUIPO
static uint8_t entradaEnsayo=0;
#endif
static bool buzzerBase=false;
void iniciarProteccionesEquipo() {
  const bool wd=reinicioPorWatchdog(); // Causa antes de tocar D7.
  digitalWrite(13,HIGH);pinMode(13,OUTPUT);
  digitalWrite(7,wd ? HIGH:LOW);pinMode(7,OUTPUT);
  if(!MODO_INGENIERIA){pinMode(11,INPUT);pinMode(12,INPUT);}
  protecciones.iniciar(millis(),wd,MODO_INGENIERIA || digitalRead(11)==LOW);
}
void prepararEntradaEquipo(int din) {
#if ENSAYO_EQUIPO
  entradaEnsayo=(uint8_t)din;
  confirmarEquipo((entradaEnsayo>>3)&3);
#else
  (void)din;
#endif
}
void confirmarEquipo(uint8_t comandos){protecciones.confirmar(comandos);}
void buzzerBaseEquipo(bool activo){buzzerBase=activo;}
void atenderProteccionesEquipo() {
  bool interruptor=true;
#if ENSAYO_EQUIPO
  interruptor=!(entradaEnsayo&2);
#endif
  if(!MODO_INGENIERIA)interruptor=digitalRead(11)==LOW;
  protecciones.servicio(millis(),interruptor,ventilacionIniciada());
  aplicarHardwareEquipo();
}
void aplicarHardwareEquipo() {
  Actuadores a{};a.buzzer=buzzerBase || comFallaActiva() || colaProcesamientoFallida();protecciones.aplicar(a);
  digitalWrite(7,a.buzzer ? HIGH:LOW);
  digitalWrite(13,protecciones.retener() ? HIGH:LOW);
}
bool rielValvulasPresente() {
  if(!MODO_INGENIERIA)return digitalRead(12)==HIGH;
#if ENSAYO_EQUIPO
  return !(entradaEnsayo&4);
#else
  return true;
#endif
}
