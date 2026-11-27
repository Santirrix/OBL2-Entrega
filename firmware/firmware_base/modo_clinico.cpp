#include "configuracion.h"
#if !MODO_INGENIERIA
#include <Arduino.h>
#include "modo_clinico.h"
#include "planificador_clinico.h"
#include "sensores_uno.h"
#include "protocolo_sesion.h"
#include "protecciones_equipo.h"
static SensoresUno hardware;
static AdquisicionSensores<SensoresUno> adquisicion(hardware);
static PlanificadorClinico plan;
static bool falloTiempo=false;
static uint16_t errorTwiInformado=0;
bool fallaPlanificadorClinico(){return falloTiempo;}
static void detener(uint32_t tick){
  Actuadores segura{};segura.buzzer=1;buzzerBaseEquipo(true);aplicarActuadores(tick,segura);aplicarHardwareEquipo();
  if(!falloTiempo){falloTiempo=true;eventoClinico(tick,"TICK_10MS",1);}
}
void iniciarModoClinico(){
  pinMode(2,INPUT);falloTiempo=false;
  adquisicion.iniciar();iniciarSesionClinica();plan.iniciar(micros());
}
void atenderModoClinico(){
  uint32_t tick,omitidos;
  if(!plan.tomar(micros(),tick,omitidos))return;
  if(omitidos || falloTiempo){detener(tick);return;}
  const uint16_t bateria=hardware.adcBateria();
  EntradasAdc adc{};long escala=60;adquisicion.leer(tick,adc,escala);
  if(plan.excedido(micros())){detener(tick);return;}
  muestraClinica(tick,adc,escala);
  if(plan.excedido(micros())){detener(tick);return;}
  if(hardware.errorDp()!=errorTwiInformado){
    errorTwiInformado=hardware.errorDp();eventoClinico(tick,"TWI_ERR",errorTwiInformado);
  }
  if(tick%100==0)eventoClinico(tick,"VBAT_MV",((uint32_t)bateria*20150u+511)/1023);
}
#endif
