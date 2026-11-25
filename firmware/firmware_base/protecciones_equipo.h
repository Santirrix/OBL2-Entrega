#pragma once
#include <stdint.h>
#include "sensores_actuadores.h"
enum EstadoEquipo : uint8_t { EQ_WATCHDOG=1, EQ_VINSP=2, EQ_VALV=4, EQ_APAGADO=8,
  EQ_ESPERA_FIN=16, EQ_LIBERADA=32 };
enum EventoEquipo : uint8_t { EV_VINSP=1, EV_VALV=2, EV_APAGADO=4, EV_CANCELAR=8, EV_LIBERAR=16 };
class ProteccionesEquipo {
 public:
  void iniciar(uint32_t ahora,bool watchdog,bool interruptor=true);
  void servicio(uint32_t ahora,bool interruptor,bool ventilando);
  void muestra(uint32_t tick,uint32_t ahora,float p,bool valida,int plim,bool rail,Actuadores &a);
  void confirmar(uint8_t comandos); // bit0 ACK_APAGADO; bit1 FIN_VENTILACION.
  void aplicar(Actuadores &a) const;
  void nuevaSesion();
  uint8_t estado() const { return flags; }
  uint8_t eventos() { uint8_t e=pendientes;pendientes=0;return e; }
  bool retener() const { return !(flags&EQ_LIBERADA); }
  bool permiteVentilar() const { return !fin && retener() && (!(flags&EQ_APAGADO) || (flags&EQ_ESPERA_FIN)); }
 private:
  uint32_t arranque=0,solicitud=0,desdeSwitch=0,ultimo=0;
  uint8_t flags=0,pendientes=0,altas=0,sinValv=0;
  bool switchEstado=true,switchCandidato=true,hayTick=false,ack=false,fin=false;
};
extern ProteccionesEquipo protecciones;
void iniciarProteccionesEquipo();
void atenderProteccionesEquipo();
void prepararEntradaEquipo(int din);
void confirmarEquipo(uint8_t comandos);
void aplicarHardwareEquipo();
bool rielValvulasPresente();
void buzzerBaseEquipo(bool activo);
