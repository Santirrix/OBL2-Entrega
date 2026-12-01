#include "optimizacion_tamano.h"
#include "protecciones_equipo.h"
#include <math.h>
ProteccionesEquipo protecciones;
void ProteccionesEquipo::iniciar(uint32_t ahora,bool watchdog,bool interruptor) {
  *this=ProteccionesEquipo{};arranque=ahora;
  flags=watchdog ? EQ_WATCHDOG:0;switchEstado=switchCandidato=interruptor;
  if(!interruptor){flags|=EQ_APAGADO;solicitud=ahora;pendientes|=EV_APAGADO;if(watchdog)flags|=EQ_ESPERA_FIN;}
}
void ProteccionesEquipo::servicio(uint32_t ahora,bool interruptor,bool ventilando) {
  if(flags&EQ_LIBERADA)return;
  if(interruptor!=switchCandidato){switchCandidato=interruptor;desdeSwitch=ahora;}
  if(interruptor!=switchEstado && ahora-desdeSwitch>=50) {
    switchEstado=interruptor;
    if(interruptor){flags&=~(EQ_APAGADO|EQ_ESPERA_FIN);ack=false;pendientes|=EV_CANCELAR;}
    else {flags|=EQ_APAGADO;if(ventilando && !fin)flags|=EQ_ESPERA_FIN;solicitud=ahora;ack=false;pendientes|=EV_APAGADO;}
  }
  if((flags&EQ_APAGADO) && !(flags&EQ_ESPERA_FIN) && (ack || ahora-solicitud>=30000)) {
    flags|=EQ_LIBERADA;pendientes|=EV_LIBERAR;
  }
}
void ProteccionesEquipo::confirmar(uint8_t comandos) {
  if(!(flags&EQ_APAGADO) || flags&EQ_LIBERADA)return;
  if(comandos&1)ack=true;
  if((comandos&2) && (flags&EQ_ESPERA_FIN)){flags&=~EQ_ESPERA_FIN;fin=true;}
}
void ProteccionesEquipo::muestra(uint32_t tick,uint32_t ahora,float p,bool valida,int plim,bool rail,Actuadores &a) {
  if(hayTick && tick<=ultimo){aplicar(a);return;}
  if(hayTick && tick-ultimo!=1)altas=sinValv=0;
  hayTick=true;ultimo=tick;
  const bool alta=valida && isfinite(p) && plim>0 && !a.vinsp && p>plim*.1f+2;
  altas=alta ? (altas<3 ? altas+1:3) : 0;
  if(!(flags&EQ_VINSP) && altas==3){flags|=EQ_VINSP;pendientes|=EV_VINSP;}
  else if((flags&EQ_VINSP) && valida && isfinite(p) && p<=plim*.1f+2)flags&=~EQ_VINSP;
  // La gracia se mide desde boot, no desde una K/reconexion del banco.
  if(ahora-arranque<3000)sinValv=0;
  else if(rail){sinValv=0;flags&=~EQ_VALV;}
  else if(sinValv<10)++sinValv;
  if(sinValv==10 && !(flags&EQ_VALV)){flags|=EQ_VALV;pendientes|=EV_VALV;}
  aplicar(a);
}
void ProteccionesEquipo::aplicar(Actuadores &a) const {
  if((flags&EQ_VINSP) || !permiteVentilar())a.vo2=a.vaire=a.vinsp=a.piloto=0;
  if(flags&(EQ_WATCHDOG|EQ_VINSP|EQ_VALV|EQ_ESPERA_FIN))a.buzzer=1;
}
void ProteccionesEquipo::nuevaSesion() {
  hayTick=false;altas=0;
  if(switchEstado && !(flags&(EQ_APAGADO|EQ_LIBERADA)))fin=false;
}
