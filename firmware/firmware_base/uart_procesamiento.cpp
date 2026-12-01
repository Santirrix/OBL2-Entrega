#include "optimizacion_tamano.h"
#include <Arduino.h>
#include <string.h>
#include "uart_temporizada.h"
#include "configuracion.h"
#include "enlace_procesamiento.h"
#include "protecciones_equipo.h"
static UartTemporizada uart;
static EnlaceProcesamiento enlace;
static bool falloCola=false,avisoCola=false;
bool colaProcesamientoFallida(){return falloCola;}
bool extraerFalloCola(){bool r=avisoCola;avisoCola=false;return r;}
bool transmitirTramaProcesamiento(const uint8_t *p,uint8_t n,bool estado) {
  if(uart.espacioTX()<n){if(!estado){if(!falloCola){avisoCola=true;enlace.perderDatos();}falloCola=true;}return false;}
  while(n--)uart.write(*p++);
  return true;
}
void transmitirDatosProcesamiento(const char *c) {
  const uint8_t n=strlen(c);
  // Reservar28bytes para estado/ACK; descartar siempre una trama entera.
  if(uart.espacioTX()<n+6+(c[0]=='T' ? 28:0)) {
    if(!falloCola){avisoCola=true;enlace.perderDatos();}
    falloCola=true;return;
  }
  const uint8_t h[4]={0xa6,3,'D',n};
  uint16_t crc=crcProcesamiento(h,4);crc=crcProcesamiento((const uint8_t*)c,n,crc);
  transmitirTramaProcesamiento(h,4);transmitirTramaProcesamiento((const uint8_t*)c,n);
  uart.write((uint8_t)crc);uart.write((uint8_t)(crc>>8));
}
void iniciarProcesamiento() {
  enlace.iniciar(millis(),micros());uart.begin(BAUDIOS_UART_SOFTWARE);
  while(uart.available())uart.read();
}
void atenderProcesamiento(bool transmitir) {
  enlace.actualizar(millis());EstadoProcesamiento actual;capturarEstadoProcesamiento(actual);
  uint8_t limite=32;
  while(limite-- && uart.available())enlace.recibir((uint8_t)uart.read(),millis(),actual);
  confirmarEquipo(enlace.extraerComandos());
  if(enlace.consecutivos()>=3 && enlace.sincronizado() && uart.espacioTX()>=192)falloCola=false;
  if(!transmitir || uart.espacioTX()<28)return;
  capturarEstadoProcesamiento(actual);enlace.iniciarEnvio(millis(),actual);
  if(!enlace.transmitiendo())return;
  uint8_t b;while(enlace.siguienteByte(b))uart.write(b);
  enlace.finalizarEnvio(millis());
}
bool comFallaActiva(){return enlace.activa();}
bool extraerCambioCom(bool &estado){return enlace.extraerCambio(estado);}
bool extraerDiagnosticoCom(){return enlace.extraerDiagnostico();}
void diagnosticoCom(uint32_t &ahora,uint32_t &ultimo,uint8_t &buenos,bool &sync) {
  ahora=millis();ultimo=enlace.ultimoHeartbeat();buenos=enlace.consecutivos();sync=enlace.sincronizado();
}
