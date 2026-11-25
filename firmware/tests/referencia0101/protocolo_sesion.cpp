// Adaptado del ejemplo de protocolo del banco ORT 2026.

#include <Arduino.h>

#include <stdlib.h>


#include "formato_serie.h"

#include <string.h>

#include "configuracion.h"
#include "puerto_banco.h"
#if ENSAYO_DIAGNOSTICO_USB
#include "diagnostico_usb.h"
#endif

#include "control.h"
#include "alarma_paw_alta.h"
#include "alarma_paw_baja.h"
#include "alarma_peep_baja.h"
#include "alarma_vt_alto.h"
#include "alarma_vt_bajo.h"
#include "alarmas_fio2.h"
#include "alarma_alimentacion.h"
#include "enlace_procesamiento.h"

#include "diagnostico.h"

#include "supervision.h"
#include "ensayo_uart.h"
#include "medicion_flujo.h"
#include "capa_sensores.h"
#include "calibracion_sensores.h"
#include "calibracion_mezclador.h"
#include <math.h>

#include "protocolo_sesion.h"

long dt_ms = 0, escala_dp = 0;
static uint32_t revisionInformada = 0;
#if MODO_CONTROL_VENTILACION
static AlarmaPawAlta alarmaPawAlta;
static AlarmaPawBaja alarmaPawBaja;
static AlarmaPeepBaja alarmaPeepBaja;
static AlarmaVtAlto alarmaVtAlto;
static AlarmaVtBajo alarmaVtBajo;
static AlarmasFio2 alarmasFio2;
static AlarmaAlimentacion alarmaAlimentacion;
static bool diagnosticoSupresionFio2=false;
static uint32_t tickSupresionFio2=0;
static bool primerCicloCompleto=false;
#endif
static bool huboActuadoresSesion=false,comPorInformar=false;
static unsigned long ultimoTickUSB=0;
static bool ceroInformado=false, sensorFallaInformada=false;
#if ENSAYO_O2_ADC_AIRE
static uint32_t sumaAireAdc=0;
static uint16_t nAireAdc=0;
#endif

void capturarEstadoProcesamiento(EstadoProcesamiento &e) {
  e.revision=revisionParametros();e.watchdog=reinicioPorWatchdog() ? 1 : 0;e.alarmas=0;
  const uint16_t p[6]={(uint16_t)vt_ml,(uint16_t)fr_x10,(uint16_t)ie_x10,(uint16_t)peep_x10,(uint16_t)plim_x10,(uint16_t)fio2_pct};
  for(uint8_t i=0;i<6;i++)e.parametros[i]=p[i];
#if MODO_CONTROL_VENTILACION
  if(alarmaPawAlta.activa())e.alarmas|=1u<<0;
  if(alarmaPawBaja.activa())e.alarmas|=1u<<1;
  if(alarmaPeepBaja.activa())e.alarmas|=1u<<2;
  if(apneaActiva())e.alarmas|=1u<<3;
  if(alarmaVtAlto.activa())e.alarmas|=1u<<4;
  if(alarmaVtBajo.activa())e.alarmas|=1u<<5;
  if(alarmasFio2.altaActiva())e.alarmas|=1u<<6;
  if(alarmasFio2.bajaActiva())e.alarmas|=1u<<7;
  if(gasFallaActiva())e.alarmas|=1u<<8;
  if(alarmaAlimentacion.activa())e.alarmas|=1u<<9;
#endif
  if(comFallaActiva())e.alarmas|=1u<<10;
}

// ----------------------------------------------------------- Comunicación

bool conectado = false;

static unsigned long ultimaPresentacion = 0;

static char linea[65];
// Uso exclusivo del hilo principal. enviar() copia al puerto antes de reutilizar.
// El checksum usa su propio cc[3], sin modificar este cuerpo.
static char salidaSerie[64];

static uint8_t largo = 0;

static bool finCR = false;

static bool descartar = false;

static bool reinicioPendiente = true;
static float oxigenoMedidoPct = 20.95f;
static float presionMedida = 0;

static uint16_t invalidasPendientes = 0;
#if ENSAYO_DIAGNOSTICO_USB
static DiagnosticoUsb diagUsb;
static uint32_t ultimoByteUsb=0;
static bool silencioUsbInformado=false;
#endif

static void registrarInvalida() {
#if ENSAYO_DIAGNOSTICO_USB
  diagUsb.rechazar();
#endif

  if (invalidasPendientes != UINT16_MAX) ++invalidasPendientes;

}

static uint8_t calcularChecksum(const char *cuerpo, const char *fin) {

  uint8_t x = 0;

  for (const char *p = cuerpo; p < fin; p++) x ^= (uint8_t)*p;

  return x;

}

// Envía "$<cuerpo>*CC\n".

static void enviar(const char *cuerpo) {

  const uint8_t x=calcularChecksum(cuerpo,cuerpo+strlen(cuerpo));
  const uint8_t alto=x>>4,bajo=x&15;
  char cc[3]={(char)(alto<10 ? '0'+alto : 'A'+alto-10),
              (char)(bajo<10 ? '0'+bajo : 'A'+bajo-10),'\0'};

  puertoBanco.write('$');

  puertoBanco.print(cuerpo);

  puertoBanco.write('*');

  puertoBanco.print(cc);

  puertoBanco.write('\n');

}

static void enviarPresentacion() {

  char *const c=salidaSerie;

  FORMATEAR_SERIE(c, 64, "H,%d,%s,%s", VERSION_PROTOCOLO, GRUPO, FIRMWARE);

  enviar(c);

}

#if ENSAYO_DIAGNOSTICO_USB
static void enviarDiagnosticoUsb(unsigned long tick) {
  // U es hexadecimal de32bits; N,V,E,X de16bits. P contiene la longitud
  // parcial (bits0..6, saturada127) y descartar en bit7. Trama maxima62bytes.
  FORMATEAR_SERIE(salidaSerie,64,"D,%lu,U=%08lX N=%04X V=%04X E=%04X X=%04X P=%u",
    tick,(unsigned long)diagUsb.bytes,(unsigned)diagUsb.lineas,(unsigned)diagUsb.validas,
    (unsigned)diagUsb.rechazadas,(unsigned)diagUsb.ultimoCrc,
    (unsigned)(diagUsb.parcial|(descartar ? 128u : 0u)));
  enviar(salidaSerie);
}
#endif

static void enviarParametros(unsigned long tick) {

  char *const c=salidaSerie;

  FORMATEAR_SERIE(c, 64, "P,%lu,%d,%d,%d,%d,%d,%d", tick, vt_ml, fr_x10, ie_x10, peep_x10, plim_x10, fio2_pct);

  enviar(c);

}

void enviarActuadores(unsigned long tick, const Actuadores &a) {

  char *const c=salidaSerie;

  FORMATEAR_SERIE(c, 64, "A,%lu,%u,%u,%u,%u,%u", tick, (unsigned)a.vo2, (unsigned)a.vaire, (unsigned)a.vinsp, (unsigned)a.piloto, (unsigned)a.buzzer);

  enviar(c);

}

// ----------------------------------------------------------- Control

static void enviarTelemetria(unsigned long tick) {

  // >>> A COMPLETAR: presión (cmH2O x 10), flujo (L/min x 10), volumen (mL) y fase (I, P o E).

  char *const c=salidaSerie;

#if MODO_CONTROL_VENTILACION
  FORMATEAR_SERIE(c, 64, "T,%lu,%ld,%ld,%ld,%c", tick,
           lroundf(presionMedida * 10), lroundf(flujoLmin() * 10),
           lroundf(volumenRespiratorioMl()), faseControl());
#elif ENSAYO_CALIBRACION_FLUJO
  FORMATEAR_SERIE(c, 64, "T,%lu,%ld,%ld,%ld,%c", tick,
           lroundf(presionMedida * 10), lroundf(flujoLmin() * 10), lroundf(volumenIntegradoMl()),
           flujoLmin() >= 0 ? 'I' : 'E');
#else
  FORMATEAR_SERIE(c, 64, "T,%lu,%d,%d,%d,%c", tick, 0, 0, 0, 'E');
#endif

  enviar(c);

}

#if MODO_CONTROL_VENTILACION
static bool enviarResumen() {
  ResumenRespiracion r;
  if (!extraerResumen(r)) return false;
  primerCicloCompleto=true;
  char meseta[12] = "", vti[12] = "", vte[12] = "";
  if (r.mesetaValida) FORMATEAR_SERIE(meseta, sizeof meseta, "%ld", lroundf(r.meseta*10));
  if (r.vtiValido) FORMATEAR_SERIE(vti, sizeof vti, "%ld", lroundf(r.vti));
  if (r.vteValido) FORMATEAR_SERIE(vte, sizeof vte, "%ld", lroundf(r.vte));
  char *const cuerpo=salidaSerie;
  FORMATEAR_SERIE(cuerpo, 60, "R,%lu,%ld,%s,%ld,%s,%s,%ld,%ld",
           (unsigned long)r.tick, lroundf(r.pico*10), meseta, lroundf(r.peep*10),
           vti, vte, lroundf(r.frecuencia*10), lroundf(r.oxigeno));
  enviar(cuerpo);
  FORMATEAR_SERIE(cuerpo, 60, "D,%lu,prev=%u corte=%u fin=%u pulso=%u autopeep=%u cont=%u",
           (unsigned long)r.tick, (unsigned)r.bloqueoPreventivo, (unsigned)r.cortePresion,
           (unsigned)r.motivoFinEntrega, (unsigned)r.pulsado, (unsigned)r.autoPeep,
           (unsigned)r.cicloContinuo);
  enviar(cuerpo);
  CambioPeepBaja peep;
  if (alarmaPeepBaja.actualizar(r,peep_x10,alarmaPawBaja.activa() || apneaActiva(),peep)) {
    FORMATEAR_SERIE(cuerpo,60,"L,%lu,PEEP_BAJA,M,%u,%ld,%ld",
             (unsigned long)peep.tick,peep.activa ? 1u : 0u,peep.valor,peep.limite);
    enviar(cuerpo);
  }
  CambioVtAlto volumen;
  if (alarmaVtAlto.actualizar(r,vt_ml,volumen)) {
    FORMATEAR_SERIE(cuerpo,60,"L,%lu,VT_ALTO,A,%u,%ld,%ld",
             (unsigned long)volumen.tick,volumen.activa ? 1u : 0u,volumen.valor,volumen.limite);
    enviar(cuerpo);
  }
  CambioPawAlta cambio;
  if (alarmaPawAlta.actualizar(r, plim_x10, cambio)) {
    FORMATEAR_SERIE(cuerpo, 60, "L,%lu,PAW_ALTA,A,%u,%ld,%d",
             (unsigned long)cambio.tick, cambio.activa ? 1u : 0u,
             cambio.pico_x10, cambio.limite_x10);
    enviar(cuerpo);
  }
  // PAW_ALTA primero: su activacion en este R inhibe VT_BAJO.
  CambioVtBajo bajo;
  if (alarmaVtBajo.actualizar(r,vt_ml,alarmaPawAlta.activa() || alarmaPawBaja.activa() || apneaActiva(),bajo)) {
    FORMATEAR_SERIE(cuerpo,60,"L,%lu,VT_BAJO,M,%u,%ld,%ld",
             (unsigned long)bajo.tick,bajo.activa ? 1u : 0u,bajo.valor,bajo.limite);
    enviar(cuerpo);
  }
  return true;
}
#endif

// ----------------------------------------------------------- Recepción de tramas

static int hex(char c) {

  if (c >= '0' && c <= '9') return c - '0';

  if (c >= 'A' && c <= 'F') return c - 'A' + 10;

  if (c >= 'a' && c <= 'f') return c - 'a' + 10;

  return -1;

}

static bool entero(const char *campo,long &valor) {
  const bool negativo=*campo=='-';
  if(negativo)++campo;
  if(*campo<'0' || *campo>'9')return false;
  uint32_t n=0;
  while(*campo) {
    const uint8_t digito=(uint8_t)(*campo++-'0');
    if(digito>9 || n>214748364UL ||
       (n==214748364UL && digito>(negativo ? 8u : 7u)))return false;
    n=n*10+digito;
  }
  if(!negativo)valor=(long)n;
  else if(n==2147483648UL)valor=INT32_MIN;
  else valor=-(long)n;
  return true;
}

static void procesarLinea(char *l) {

  if (l[0] != '$') { registrarInvalida(); return; }

  char *asterisco = strchr(l + 1, '*');

  if (!asterisco || strlen(asterisco + 1) != 2) { registrarInvalida(); return; }

  int alto = hex(asterisco[1]), bajo = hex(asterisco[2]);

  if (alto < 0 || bajo < 0 || calcularChecksum(l + 1, asterisco) != alto * 16 + bajo) { registrarInvalida(); return; }

  *asterisco = '\0';

  if (l[1] == '\0' || l[2] != ',') { registrarInvalida(); return; }

  const char tipo = l[1];

  if (tipo != 'K' && tipo != 'S' && tipo != 'X') { registrarInvalida(); return; }

  const uint8_t esperados = tipo == 'K' ? 3 : tipo == 'S' ? 6 : tipo == 'X' ? 2 : 0;

  char *campo = l + 3;

  long valores[6];

  for (uint8_t i = 0; i < esperados; ++i) {

    char *coma = strchr(campo, ',');

    if ((coma != nullptr) != (i + 1 < esperados)) { registrarInvalida(); return; }

    if (coma) *coma = '\0';

    // X termina con un motivo textual. Los campos numéricos son obligatorios.

    if (tipo == 'X' && i == 1) {

      if (!*campo) { registrarInvalida(); return; }

    } else if (!entero(campo, valores[i])) {

      { registrarInvalida(); return; }

    }

    if (coma) campo = coma + 1;

  }

  if (tipo == 'K' && !conectado && valores[0] == VERSION_PROTOCOLO &&

      valores[1] > 0 && valores[2] > 0) {

    if (valores[1] != 10) {
      registrarInvalida();
      return;
    }
    dt_ms = valores[1];

    escala_dp = valores[2];

    conectado = true;
    huboActuadoresSesion=false;comPorInformar=comFallaActiva();
    reiniciarMedicionFlujo();
    reiniciarControl(dt_ms);
    ceroInformado=sensorFallaInformada=false;
#if ENSAYO_O2_ADC_AIRE
    sumaAireAdc=0;nAireAdc=0;
#endif
#if MODO_CONTROL_VENTILACION
    alarmaPawAlta.reiniciar();
    alarmaPawBaja.reiniciar();
    alarmaPeepBaja.reiniciar();
    alarmaVtAlto.reiniciar();
    alarmaVtBajo.reiniciar();
    alarmasFio2.reiniciar();diagnosticoSupresionFio2=false;
    alarmaAlimentacion.reiniciar();
    primerCicloCompleto=false;
#endif
    revisionInformada = revisionParametros();

    enviarParametros(0);
    FORMATEAR_SERIE(salidaSerie,64,"D,0,sens=adc1 cal=%u",capaSensores.calibrada() ? 1u : 0u);
    enviar(salidaSerie);

#if MODO_CONTROL_VENTILACION
    char *const secuenciador=salidaSerie;
#if ENSAYO_FALLO_SECUENCIADOR
    FORMATEAR_SERIE(secuenciador,60,"D,0,seq_fault=1 from=%lu to=%lu",
             (unsigned long)ENSAYO_APNEA_DESDE,(unsigned long)ENSAYO_APNEA_HASTA);
#else
    FORMATEAR_SERIE(secuenciador,60,"D,0,seq_fault=0");
#endif
    enviar(secuenciador);
    FORMATEAR_SERIE(secuenciador,60,"D,0,com_test=%u",(unsigned)ENSAYO_COM_PROCESAMIENTO);
    enviar(secuenciador);
#if ENSAYO_WOKWI_TX_USB
    FORMATEAR_SERIE(secuenciador,60,"D,0,usb_tx=poll");
    enviar(secuenciador);
#endif
#if ENSAYO_DIAGNOSTICO_USB
    FORMATEAR_SERIE(secuenciador,60,"D,0,usb_diag=1");
    enviar(secuenciador);
    enviarDiagnosticoUsb(0);
#endif
#endif
#if ENSAYO_CALIBRACION_O2 || ENSAYO_CALIBRACION_FLUJO
    char *const identificacion=salidaSerie;
    FORMATEAR_SERIE(identificacion, 48, "D,0,juego=%s", JUEGO_SENSORES);
    enviar(identificacion);
#endif

  } else if (tipo == 'S' && conectado && valores[0] >= 0 &&

             valores[5] >= 0 && valores[5] <= 255) {
#if ENSAYO_DIAGNOSTICO_USB
    diagUsb.aceptar();
#endif

    unsigned long tick = (unsigned long)valores[0];

    Sensores sensores = {valores[1], valores[2], valores[3], valores[4], (int)valores[5]};
#if ENSAYO_COM_PROCESAMIENTO
    for(uint8_t i=0;i<4;i++)digitalWrite(4+i,(sensores.din & (2<<i)) ? HIGH : LOW);
#endif

    Actuadores actuadores;

    const unsigned long inicio = relojMicros();

    capaSensores.desdeBanco(tick,sensores);
    const MedidasSensores &medida=capaSensores.medidas();
    presionMedida=medida.paw;
    oxigenoMedidoPct=medida.o2Pct;
#if ENSAYO_O2_ADC_AIRE
    if(tick>=4000 && tick<6000 && medida.valida){sumaAireAdc+=medida.adc.o2;++nAireAdc;}
    if(tick==5999)capaSensores.comprobarAire(nAireAdc==2000 ? sumaAireAdc/2000.0f : -1);
#endif
#if ENSAYO_CALIBRACION_FLUJO
    if(medida.valida)actualizarMedicionFlujo(tick, medida.adc.dp, escala_dp, dt_ms, oxigenoMedidoPct);
#endif
    controlar(tick, sensores, actuadores);

#if MODO_CONTROL_VENTILACION
    ResultadoFio2 resultadoFio2;
    alarmasFio2.actualizar(tick,medida.o2Pct,medida.valida && capaSensores.calibrada(),fio2_pct,
      gasFallaActiva(),dt_ms,resultadoFio2);
    CambioAlimentacion cambioAlimentacion;
    const bool cambioAlim=alarmaAlimentacion.actualizar(tick,sensores.din,dt_ms,cambioAlimentacion);
    // Combinar causas: resolver ALIM no debe apagar un watchdog persistente.
    if(alarmaAlimentacion.activa())actuadores.buzzer=1;
#endif
    const unsigned long controlUs = relojMicros() - inicio;
    (void)controlUs;

    if (reinicioPorWatchdog() || comFallaActiva()) actuadores.buzzer = 1;
    if(capaSensores.falla() || (medida.ceroListo && !medida.valida))actuadores.buzzer=1;
#if MODO_CONTROL_VENTILACION
    if(!capaSensores.calibrada())actuadores.buzzer=1;
#endif

    aplicarActuadores(tick, actuadores);
    huboActuadoresSesion=true;ultimoTickUSB=tick;
    // Terminar de enviar A antes de ocupar CPU con UART de procesamiento.
    if (ENSAYO_UART_SOFTWARE) puertoBanco.flush();
    transmitirCargaUart(tick);
    if(medida.ceroListo && !ceroInformado) {
      FORMATEAR_SERIE(salidaSerie,64,"D,%lu,adc0=%ld/%ld",tick,
        lroundf(capaSensores.ceroPaw()*100),lroundf(capaSensores.ceroReservorio()*100));
      enviar(salidaSerie);ceroInformado=true;
    }
    const bool sensorFalla=capaSensores.falla() || (medida.ceroListo && !medida.valida)
#if MODO_CONTROL_VENTILACION
      || !capaSensores.calibrada()
#endif
      ;
    if(sensorFalla && !sensorFallaInformada) {
      FORMATEAR_SERIE(salidaSerie,64,"E,%lu,SENSOR_FALLA,ADC o calibracion O2",tick);
      enviar(salidaSerie);
    }
    sensorFallaInformada=sensorFalla;

    if (tick % 4 == 0) enviarTelemetria(tick);
#if MODO_CONTROL_VENTILACION
    CambioPawBaja baja;
    if (alarmaPawBaja.actualizar(tick, medida.paw,
        peep_x10, ventilacionIniciada(), primerCicloCompleto, baja)) {
      char *const aviso=salidaSerie;
      FORMATEAR_SERIE(aviso,60,"L,%lu,PAW_BAJA,A,%u,%ld,%ld",
               (unsigned long)baja.tick,baja.activa ? 1u : 0u,baja.valor,baja.limite);
      enviar(aviso);
    }
    if (alarmaPawBaja.activa() || apneaActiva()) alarmaPeepBaja.inhibirActivacion();
    if (alarmaPawBaja.activa() || alarmaPawAlta.activa() || apneaActiva()) alarmaVtBajo.inhibirActivacion();
    CambioApnea apnea;
    if(extraerCambioApnea(apnea)) {
      char *const aviso=salidaSerie;
      FORMATEAR_SERIE(aviso,60,"L,%lu,APNEA,A,%u,%ld,%ld",
               (unsigned long)apnea.tick,apnea.activa ? 1u : 0u,apnea.valor,apnea.limite);
      enviar(aviso);
      if(apnea.activa) {
        FORMATEAR_SERIE(aviso,60,"E,%lu,SECUENCIADOR,reintento por apnea",(unsigned long)apnea.tick);
        enviar(aviso);
      }
    }
    CambioGas gas;
    if(extraerCambioGas(gas)) {
      char *const aviso=salidaSerie;
      FORMATEAR_SERIE(aviso,60,"L,%lu,GAS_FALLA,A,%u,%u,",
        (unsigned long)gas.tick,gas.activa ? 1u : 0u,(unsigned)gas.linea);
      enviar(aviso);
    }
    if(cambioAlim) {
      FORMATEAR_SERIE(salidaSerie,60,"L,%lu,ALIM_FALLA,A,%u,%u,1",
        (unsigned long)cambioAlimentacion.tick,cambioAlimentacion.activa ? 1u : 0u,
        (unsigned)cambioAlimentacion.valor);
      enviar(salidaSerie);
    }
    for(uint8_t i=0;i<resultadoFio2.cantidad;i++) {
      const CambioFio2 &c=resultadoFio2.cambios[i];
      char valor[12]="";
      if(c.valorValido)FORMATEAR_SERIE(valor,sizeof valor,"%ld",c.valor);
      if(c.alta)FORMATEAR_SERIE(salidaSerie,60,"L,%lu,FIO2_ALTA,M,%u,%s,%d",
        (unsigned long)c.tick,c.activa ? 1u : 0u,valor,c.limite);
      else FORMATEAR_SERIE(salidaSerie,60,"L,%lu,FIO2_BAJA,A,%u,%s,%d",
        (unsigned long)c.tick,c.activa ? 1u : 0u,valor,c.limite);
      enviar(salidaSerie);
    }
    if(resultadoFio2.suprimioActiva){diagnosticoSupresionFio2=true;tickSupresionFio2=tick;}
    const bool resumenEnviado=enviarResumen();
    DiagnosticoGas dg;
    if(!resumenEnviado && diagnosticoSupresionFio2) {
      FORMATEAR_SERIE(salidaSerie,60,"D,%lu,fio2_sup=GAS_FALLA",(unsigned long)tickSupresionFio2);
      enviar(salidaSerie);diagnosticoSupresionFio2=false;
    } else if(!resumenEnviado && extraerDiagnosticoGas(dg)) {
      char *const aviso=salidaSerie;
      FORMATEAR_SERIE(aviso,60,"D,%lu,gas=%u/%u r=%d/%d p=%u w=%u",
        (unsigned long)dg.tick,(unsigned)dg.aire,(unsigned)dg.o2,dg.ratioAire,dg.ratioO2,
        (unsigned)dg.sondeo,(unsigned)dg.demora);
      enviar(aviso);
    }
#endif
    if (revisionInformada != revisionParametros()) {
#if MODO_CONTROL_VENTILACION
      alarmaPawAlta.reiniciarPersistencias();
      alarmaPeepBaja.reiniciarPersistencias();
      alarmaVtAlto.reiniciarPersistencias();
      alarmaVtBajo.reiniciarPersistencias();
#endif
      enviarParametros(tick);
      revisionInformada = revisionParametros();
    }

    // Agrupar errores limita el tráfico y conserva A como primera respuesta.

    char *const diagnostico=salidaSerie;

    if (reinicioPendiente) {

      if (reinicioPorWatchdog()) {

        FORMATEAR_SERIE(diagnostico, 60, "E,%lu,WATCHDOG,reinicio watchdog", tick);

      } else {

        FORMATEAR_SERIE(diagnostico, 60, "E,%lu,REINICIO,inicio firmware", tick);

      }

      enviar(diagnostico);

      reinicioPendiente = false;

    } else if (invalidasPendientes) {

      FORMATEAR_SERIE(diagnostico, 60, "E,%lu,TRAMA_INVALIDA,cantidad=%u",

               tick, (unsigned)invalidasPendientes);

      enviar(diagnostico);

      invalidasPendientes = 0;

    }

    if (tick % 100 == 0) {

#if ENSAYO_CALIBRACION_O2
      FORMATEAR_SERIE(diagnostico, 60, "D,%lu,adc_o2=%u o2_x100=%ld pf_x100=%ld",
               tick,(unsigned)medida.adc.o2,lroundf(oxigenoMedidoPct*100),lroundf(medida.pawFiltradaHpa*100));
#else
      FORMATEAR_SERIE(diagnostico, 60, "D,%lu,ram=%d control_us=%lu",

               tick, ramLibre(), controlUs);
#endif

      enviar(diagnostico);
#if ENSAYO_CALIBRACION_MEZCLADOR
      FORMATEAR_SERIE(diagnostico, 60, "D,%lu,mix=%s pulsos=%u",
               tick, estadoCalibracionMezclador(), pulsosCalibracionMezclador());
      enviar(diagnostico);
#endif
    }

    // Separar memoria/tiempo del tick de O2 para limitar la rafaga de salida.
    if(tick%100==2) {
      FORMATEAR_SERIE(diagnostico,60,"D,%lu,ram=%d control_us=%lu",tick,ramLibre(),controlUs);
      enviar(diagnostico);
    }

#if defined(__AVR__)
    if (ENSAYO_BLOQUEO_WATCHDOG && tick == 50) {
      // A ya se envió. Vaciar UART permite observar el último tick antes del bloqueo.
      puertoBanco.flush();
      while (true) {}
    }
#endif
  } else if (tipo == 'X' && conectado && valores[0] >= 0) {

    conectado = false;

    dt_ms = escala_dp = 0;

    ultimaPresentacion = millis();

  }

}

void iniciarSesion() {

  puertoBanco.begin(250000);
  iniciarEnsayoUart();

}

void atenderSesion() {

  atenderProcesamiento(false);

  if (MODO_INGENIERIA && !conectado && millis() - ultimaPresentacion >= 500) {

    ultimaPresentacion = millis();

    enviarPresentacion();

  }

  uint16_t atendidos = 0;

  while (puertoBanco.available() > 0 && atendidos++ < 128) {

    char c = (char)puertoBanco.read();
#if ENSAYO_DIAGNOSTICO_USB
    diagUsb.recibir((uint8_t)c);ultimoByteUsb=millis();silencioUsbInformado=false;
#endif

    if (c == '\n') {

      if (descartar) registrarInvalida();

      if (!descartar && largo) {

        linea[largo] = '\0';

        procesarLinea(linea);

      }

      largo = 0;

      finCR = descartar = false;

    } else if (!descartar) {

      if (finCR) descartar = true;

      else if (c == '\r') finCR = true;

      else if (c < ' ' || c > '~' || largo == sizeof(linea) - 1) descartar = true;

      else linea[largo++] = c;

    }

  }

  atenderProcesamiento();
  bool estadoCom;uint32_t demoraCom;
  if(extraerCambioCom(estadoCom,demoraCom))comPorInformar=true;
  if(conectado && huboActuadoresSesion) {
    if(comPorInformar) {
      uint32_t ahora,ultimo;uint8_t buenos;bool sync;
      diagnosticoCom(ahora,ultimo,buenos,sync);
      const uint32_t demora=comFallaActiva() ? ahora-ultimo : 0;
      FORMATEAR_SERIE(salidaSerie,60,"L,%lu,COM_FALLA,A,%u,%lu,1500",ultimoTickUSB,
        comFallaActiva() ? 1u : 0u,(unsigned long)demora);
      enviar(salidaSerie);comPorInformar=false;
    }
    if(extraerDiagnosticoCom()) {
      uint32_t ahora,ultimo;uint8_t buenos;bool sync;
      diagnosticoCom(ahora,ultimo,buenos,sync);
      FORMATEAR_SERIE(salidaSerie,60,"D,%lu,C=%lu h=%lu q=%u s=%u a=%u",ultimoTickUSB,
        (unsigned long)ahora,(unsigned long)ultimo,(unsigned)buenos,(unsigned)sync,comFallaActiva() ? 1u : 0u);
      enviar(salidaSerie);
    }
#if ENSAYO_DIAGNOSTICO_USB
    // Una sola instantanea por silencio, incluso si no vuelve a llegar una S
    // valida. No depende del envio de A ni vacia invalidasPendientes.
    if(!silencioUsbInformado && (uint32_t)(millis()-ultimoByteUsb)>=200) {
      enviarDiagnosticoUsb(ultimoTickUSB);silencioUsbInformado=true;
    }
#endif
  }

}
