#pragma once
#include <stdint.h>

struct EstadoProcesamiento {
  uint32_t revision;
  uint16_t alarmas;
  uint16_t parametros[6];
  uint8_t watchdog; // V2: bit0 WD; bits1..5 equipo; bit6 ensayo COM.
};

uint16_t crcProcesamiento(const uint8_t *datos,uint8_t n,uint16_t crc=0xffff);
void codificarEstado(uint8_t *destino,uint32_t secuencia,const EstadoProcesamiento &estado,char tipo='S');
bool validarEstado(const uint8_t *trama);
void codificarHeartbeat(uint8_t *destino,const uint8_t *estado);

class EnlaceProcesamiento {
 public:
  void iniciar(uint32_t ahora,uint32_t semilla=1);
  void actualizar(uint32_t ahora);
  bool iniciarEnvio(uint32_t ahora,const EstadoProcesamiento &estado);
  bool siguienteByte(uint8_t &b);
  bool transmitiendo() const { return posicionTX<28; }
  void finalizarEnvio(uint32_t ahora) { finTX=ahora; }
  void recibir(uint8_t b,uint32_t ahora,const EstadoProcesamiento &actual);
  bool extraerCambio(bool &estado);
  bool extraerDiagnostico();
  uint8_t extraerComandos(){uint8_t c=comandos;comandos=0;return c;}
  void perderDatos(){buenos=0;sincronizada=false;}
  bool activa() const { return alarma; }
  uint32_t ultimoHeartbeat() const { return ultimoHB; }
  uint8_t consecutivos() const { return buenos; }
  bool sincronizado() const { return sincronizada; }
  uint32_t secuenciaActual() const { return secuencia; }
 private:
  uint8_t tx[28]={};
  uint8_t posicionTX=28,posicionRX=0,buenos=0;
  uint32_t ultimoHB=0,ultimoEnvio=0,secuencia=0,ultimoRX=0,finTX=0;
  bool alarma=false,sincronizada=false,espera=false,primero=true,cambio=false,diagnostico=false;
  uint8_t comandos=0;
  bool respondido=false,aceptado=false;
  uint32_t ultimoComando=0;
  uint16_t crcComando=0;
  uint8_t rx[23]={};
};

// HAL: unico propietario de la UART temporizada en D8/D9.
void iniciarProcesamiento();
void atenderProcesamiento(bool transmitir=true);
bool comFallaActiva();
bool extraerCambioCom(bool &estado);
bool extraerDiagnosticoCom();
void diagnosticoCom(uint32_t &ahora,uint32_t &ultimo,uint8_t &buenos,bool &sync);
void capturarEstadoProcesamiento(EstadoProcesamiento &estado);

bool transmitirTramaProcesamiento(const uint8_t *p,uint8_t n,bool estado=false);
void transmitirDatosProcesamiento(const char *cuerpo);
bool colaProcesamientoFallida();
bool extraerFalloCola();
void informarProcesamiento(const uint8_t *trama);
