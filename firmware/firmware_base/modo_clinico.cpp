#include "optimizacion_tamano.h"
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
static bool bateriaBaja=false;
static uint8_t segundosBateria=0;
bool fallaPlanificadorClinico(){return falloTiempo;}
// Una vez por segundo: E OTRO BAT_BAJA=1/0 cuando la tension cruza el umbral BATERIA_SEGUNDOS lecturas seguidas.
static void vigilarBateria(uint32_t tick,uint32_t mv){
  const bool cruza=bateriaBaja ? mv>=BATERIA_NORMAL_MV : mv<BATERIA_BAJA_MV;
  segundosBateria=cruza ? segundosBateria+1 : 0;
  if(segundosBateria<BATERIA_SEGUNDOS)return;
  bateriaBaja=!bateriaBaja;segundosBateria=0;eventoClinico(tick,"BAT_BAJA",bateriaBaja ? 1:0);
}
static void detener(uint32_t tick){
  Actuadores segura{};segura.buzzer=1;buzzerBaseEquipo(true);aplicarActuadores(tick,segura);aplicarHardwareEquipo();
  if(!falloTiempo){falloTiempo=true;eventoClinico(tick,"TICK_10MS",1);}
}
void iniciarModoClinico(){
  pinMode(2,INPUT);falloTiempo=false;bateriaBaja=false;segundosBateria=0;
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
  if(tick%100==0){
    const uint32_t mv=((uint32_t)bateria*20150u+511)/1023;
    eventoClinico(tick,"VBAT_MV",mv);vigilarBateria(tick,mv);
  }
}
#endif
