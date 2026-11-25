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
#include "alarma_apnea.h"
#include "alarma_vt_bajo.h"
#include "alarmas_fio2.h"
#include "alarma_alimentacion.h"
#include "enlace_procesamiento.h"

#include "diagnostico.h"

#include "supervision.h"
#include "protecciones_equipo.h"
#include "ensayo_uart.h"
#include "medicion_flujo.h"
#include "capa_sensores.h"
#include "calibracion_sensores.h"
#ifndef CAL_FM_ID
#define CAL_FM_ID 0UL
#endif
#include "calibracion_mezclador.h"
#include <math.h>

#include "protocolo_sesion.h"
#if ENSAYO_TIEMPOS_MCU
#include "tiempos_mcu.h"
static VentanaTiemposMcu tiemposMcu;
#endif

long dt_ms = 0, escala_dp = 0;
static uint32_t revisionInformada = 0;
#if MODO_CONTROL_VENTILACION
static AlarmaPawAlta alarmaPawAlta;
static AlarmaPeepBaja alarmaPeepBaja;
static AlarmaVtAlto alarmaVtAlto;
static AlarmaApnea alarmaApnea;
static AlarmaVtBajo alarmaVtBajo;
static AlarmasFio2 alarmasFio2;
static AlarmaAlimentacion alarmaAlimentacion;
#endif
static bool huboActuadoresSesion=false,comPorInformar=false;
static unsigned long ultimoTickUSB=0;
static bool sensorFallaInformada=false;
#if !defined(__AVR__) || ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
static bool ceroInformado=false;
#endif
#if !ENSAYO_TIEMPOS_MCU && (!defined(__AVR__) || ENSAYO_EQUIPO)
static uint8_t equipoInformado=255;
#endif
#if ENSAYO_O2_ADC_AIRE
static uint32_t sumaAireAdc=0;
static uint16_t nAireAdc=0;
#endif

void capturarEstadoProcesamiento(EstadoProcesamiento &e) {
  e.revision=revisionParametros();e.watchdog=protecciones.estado() | (ENSAYO_COM_PROCESAMIENTO ? 64u:0u);e.alarmas=0;
  if(colaProcesamientoFallida())e.watchdog|=128;
  e.parametros[0]=vt_ml;e.parametros[1]=fr_x10;e.parametros[2]=ie_x10;
  e.parametros[3]=peep_x10;e.parametros[4]=plim_x10;e.parametros[5]=fio2_pct;
#if MODO_CONTROL_VENTILACION
  if(alarmaPawAlta.activa())e.alarmas|=1u<<0;
  if(pawBajaActiva())e.alarmas|=1u<<1;
  if(alarmaPeepBaja.activa())e.alarmas|=1u<<2;
  if(alarmaApnea.activa())e.alarmas|=1u<<3;
  if(alarmaVtAlto.activa())e.alarmas|=1u<<4;
  if(alarmaVtBajo.activa())e.alarmas|=1u<<5;
  if(alarmasFio2.altaActiva())e.alarmas|=1u<<6;
  if(alarmasFio2.bajaActiva())e.alarmas|=1u<<7;
  if(gasFallaActiva())e.alarmas|=1u<<8;
  if(alarmaAlimentacion.activa())e.alarmas|=1u<<9;
#endif
  if(comFallaActiva())e.alarmas|=1u<<10;
}

// ----------------------------------------------------------- ComunicaciÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â³n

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
// Antes de la primera K, bytes binarios fuera de una trama son ruido de
// arranque. Se registran aparte; nunca se descartan bytes dentro de $...LF.
static bool primeraKRecibida=false;
static uint16_t ruidoInicioPendiente=0;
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

// EnvÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â­a "$<cuerpo>*CC\n".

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
  if(cuerpo[0]=='T' || cuerpo[0]=='R' || cuerpo[0]=='L' || cuerpo[0]=='E' || cuerpo[0]=='P')
    transmitirDatosProcesamiento(cuerpo);

}

// Compartir la serializacion evita duplicar varargs/formatos en cada alarma.
// Indices iguales a los bits del snapshot UART; los nombres permanecen en flash.
static const char codigosAlarma[10][11] ALMACEN_SERIE={"PAW_ALTA","PAW_BAJA","PEEP_BAJA","APNEA","VT_ALTO",
  "VT_BAJO","FIO2_ALTA","FIO2_BAJA","GAS_FALLA","ALIM_FALLA"};
static void __attribute__((noinline)) enviarAlarma(unsigned long tick,uint8_t codigo,
    bool activa,long valor,long limite,bool valorValido=true) {
  FORMATEAR_SERIE(salidaSerie,64,"L,%lu,%S,%c,%u,%v,%v",tick,codigosAlarma[codigo],
    (codigo==2 || codigo==5 || codigo==6) ? 'M':'A',activa ? 1u:0u,
    valorValido ? valor:(long)INT32_MIN,codigo!=8 ? limite:(long)INT32_MIN);
  enviar(salidaSerie);
}

static void avisarEquipo(unsigned long tick) {
  const uint8_t eventos=protecciones.eventos();
  for(uint8_t bit=1;bit<=16;bit<<=1)if(eventos&bit) {
    const char *texto=bit==EV_VINSP ? TEXTO_SERIE("VINSP_TRABADA"):bit==EV_VALV ? TEXTO_SERIE("V_VALV"):
      bit==EV_APAGADO ? TEXTO_SERIE("APAGADO_SOL"):bit==EV_CANCELAR ? TEXTO_SERIE("APAGADO_CANCEL"):TEXTO_SERIE("RETENCION_LIBRE");
    FORMATEAR_SERIE(salidaSerie,64,"E,%lu,OTRO,%S",tick,texto);enviar(salidaSerie);
  }
#if !ENSAYO_TIEMPOS_MCU && (!defined(__AVR__) || ENSAYO_EQUIPO)
  const uint8_t estado=protecciones.estado();
  if(estado!=equipoInformado) {
    FORMATEAR_SERIE(salidaSerie,64,"D,%lu,equipo=%u ret=%u",tick,(unsigned)estado,protecciones.retener() ? 1u:0u);
    enviar(salidaSerie);equipoInformado=estado;
  }
#endif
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

  // >>> A COMPLETAR: presiÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â³n (cmH2O x 10), flujo (L/min x 10), volumen (mL) y fase (I, P o E).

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
  char *const cuerpo=salidaSerie;
  FORMATEAR_SERIE(cuerpo,60,"R,%lu,%ld,%v,%ld,%v,%v,%ld,%ld",(unsigned long)r.tick,
    lroundf(r.pico*10),r.mesetaValida ? lroundf(r.meseta*10):(long)INT32_MIN,lroundf(r.peep*10),
    r.vtiValido ? lroundf(r.vti):(long)INT32_MIN,r.vteValido ? lroundf(r.vte):(long)INT32_MIN,
    lroundf(r.frecuencia*10),lroundf(r.oxigeno));
  enviar(cuerpo);
#if !defined(__AVR__) || ENSAYO_DIAGNOSTICO_CONTROL
  FORMATEAR_SERIE(cuerpo, 60, "D,%lu,prev=%u corte=%u fin=%u pulso=%u autopeep=%u cont=%u",
           (unsigned long)r.tick, (unsigned)r.bloqueoPreventivo, (unsigned)r.cortePresion,
           (unsigned)r.motivoFinEntrega, (unsigned)r.pulsado, (unsigned)r.autoPeep,
           (unsigned)r.cicloContinuo);
  enviar(cuerpo);
  const unsigned flags=(r.compensada ? 1u:0u) | (r.espiracionCompensada ? 2u:0u) |
    (r.compensacionInhibida ? 4u:0u) | (r.presionFallida ? 8u:0u);
  FORMATEAR_SERIE(cuerpo,64,"D,%lu,r6=%u ref=%d",(unsigned long)r.tick,flags,r.peepReferencia);
  enviar(cuerpo);
#endif
  CambioApnea apnea;
  if(alarmaApnea.actualizar(r,pawBajaActiva(),apnea)) {
    enviarAlarma(apnea.tick,3,apnea.activa,apnea.valor,apnea.limite);
  }
  CambioPeepBaja peep;
  if (alarmaPeepBaja.actualizar(r,peep_x10,pawBajaActiva() || alarmaApnea.activa(),peep)) {
    enviarAlarma(peep.tick,2,peep.activa,peep.valor,peep.limite);
  }
  CambioVtAlto volumen;
  if (alarmaVtAlto.actualizar(r,vt_ml,volumen,pawBajaActiva())) {
    enviarAlarma(volumen.tick,4,volumen.activa,volumen.valor,volumen.limite);
  }
  CambioPawAlta cambio;
  if (alarmaPawAlta.actualizar(r, plim_x10, cambio)) {
    enviarAlarma(cambio.tick,0,cambio.activa,cambio.pico_x10,cambio.limite_x10);
  }
  // PAW_ALTA primero: su activacion en este R inhibe VT_BAJO.
  CambioVtBajo bajo;
  if (alarmaVtBajo.actualizar(r,vt_ml,alarmaPawAlta.activa() || pawBajaActiva() || alarmaApnea.activa(),bajo)) {
    enviarAlarma(bajo.tick,5,bajo.activa,bajo.valor,bajo.limite);
  }
  return true;
}
#endif

// ----------------------------------------------------------- RecepciÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â³n de tramas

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
#if ENSAYO_TIEMPOS_MCU
  const uint32_t inicioMcu=micros(); // Trama completa: antes de CRC y parser.
#endif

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

    // X termina con un motivo textual. Los campos numÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â©ricos son obligatorios.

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
#if ENSAYO_TIEMPOS_MCU
    tiemposMcu.reiniciar();
#endif
    primeraKRecibida=true;
    huboActuadoresSesion=false;comPorInformar=comFallaActiva();
    reiniciarMedicionFlujo();
    protecciones.nuevaSesion();
#if !ENSAYO_TIEMPOS_MCU && (!defined(__AVR__) || ENSAYO_EQUIPO)
    equipoInformado=255;
#endif
    reiniciarControl(dt_ms);
    sensorFallaInformada=false;
#if !defined(__AVR__) || ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
    ceroInformado=false;
#endif
#if ENSAYO_O2_ADC_AIRE
    sumaAireAdc=0;nAireAdc=0;
#endif
#if MODO_CONTROL_VENTILACION
    alarmaPawAlta.reiniciar();
    alarmaPeepBaja.reiniciar();
    alarmaVtAlto.reiniciar();
    alarmaVtBajo.reiniciar();
    alarmasFio2.reiniciar();
    alarmaApnea.reiniciar();
    alarmaAlimentacion.reiniciar();
#endif
    revisionInformada = revisionParametros();

    enviarParametros(0);
#if !defined(__AVR__) || ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
    FORMATEAR_SERIE(salidaSerie,64,"D,0,sens=adc1 cal=%u",capaSensores.calibrada() ? 1u : 0u);
    enviar(salidaSerie);

#if ENSAYO_CALIBRACION_JERINGA || ENSAYO_CALIBRACION_MEZCLADOR
    FORMATEAR_SERIE(salidaSerie,64,"D,0,cal_fm=1 perfil=%c dt=%ld esc=%ld id=%08lX",
      ENSAYO_CALIBRACION_JERINGA ? 'J' : 'M',dt_ms,escala_dp,(unsigned long)CAL_FM_ID);
    enviar(salidaSerie);
#endif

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

#if ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
    const unsigned long inicio = relojMicros();
#endif
    prepararEntradaEquipo(sensores.din);atenderProteccionesEquipo();

    capaSensores.desdeBanco(tick,sensores);
    const MedidasSensores &medida=capaSensores.medidas();
    presionMedida=medida.paw;
    oxigenoMedidoPct=medida.o2Pct;
#if ENSAYO_O2_ADC_AIRE
    if(tick>=4000 && tick<6000 && medida.valida){sumaAireAdc+=medida.adc.o2;++nAireAdc;}
    if(tick==5999)capaSensores.comprobarAire(nAireAdc==2000 ? sumaAireAdc/2000.0f : -1);
#endif
#if ENSAYO_CALIBRACION_FLUJO
#if ENSAYO_CALIBRACION_JERINGA
    // La jeringa del banco usa aire conocido. DP es digital y no depende del
    // cero ADC de presion: no perder el comienzo de la primera embolada.
    actualizarMedicionFlujo(tick,sensores.dp,escala_dp,dt_ms,20.95f);
#else
    if(medida.valida)actualizarMedicionFlujo(tick, medida.adc.dp, escala_dp, dt_ms, oxigenoMedidoPct);
#endif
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
#if ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
    const unsigned long controlUs = relojMicros() - inicio;
#endif

    if (reinicioPorWatchdog() || comFallaActiva() || colaProcesamientoFallida()) actuadores.buzzer = 1;
    if(capaSensores.falla() || (medida.ceroListo && !medida.valida))actuadores.buzzer=1;
#if MODO_CONTROL_VENTILACION
    if(!capaSensores.calibrada())actuadores.buzzer=1;
#endif

    buzzerBaseEquipo(actuadores.buzzer);
    protecciones.muestra(tick,millis(),medida.paw,medida.valida && medida.ceroListo,plim_x10,
                         rielValvulasPresente(),actuadores);
#if ENSAYO_TIEMPOS_MCU
    const uint32_t calculoMcu=deltaMcu(inicioMcu,micros());
#endif
    aplicarActuadores(tick, actuadores);
#if ENSAYO_TIEMPOS_MCU
    puertoBanco.flush();
    const uint32_t aMcu=deltaMcu(inicioMcu,micros());
#endif
    aplicarHardwareEquipo();
#if MODO_CONTROL_VENTILACION
    CambioPawAlta equipoPaw;
    if(alarmaPawAlta.equipo(tick,(protecciones.estado()&EQ_VINSP)!=0,medida.paw,plim_x10,equipoPaw)) {
      enviarAlarma(tick,0,true,equipoPaw.pico_x10,equipoPaw.limite_x10);
    }
#endif
    avisarEquipo(tick);
    huboActuadoresSesion=true;ultimoTickUSB=tick;
    // Terminar de enviar A antes de ocupar CPU con UART de procesamiento.
    if (ENSAYO_UART_SOFTWARE) puertoBanco.flush();
    transmitirCargaUart(tick);
#if !defined(__AVR__) || ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
    if(medida.ceroListo && !ceroInformado) {
      FORMATEAR_SERIE(salidaSerie,64,"D,%lu,adc0=%ld/%ld",tick,
        lroundf(capaSensores.ceroPaw()*100),lroundf(capaSensores.ceroReservorio()*100));
      enviar(salidaSerie);ceroInformado=true;
    }
#endif
    const bool sensorFalla=capaSensores.falla() || (medida.ceroListo && !medida.valida)
#if MODO_CONTROL_VENTILACION
      || !capaSensores.calibrada()
#endif
      ;
    if(sensorFalla && !sensorFallaInformada) {
      FORMATEAR_SERIE(salidaSerie,64,"E,%lu,SENSOR_FALLA,ADC/O2",tick);
      enviar(salidaSerie);
    }
    sensorFallaInformada=sensorFalla;

    if (tick % 4 == 0) enviarTelemetria(tick);
#if MODO_CONTROL_VENTILACION
    CambioPawBaja baja;
    if (extraerCambioPawBaja(baja)) {
      enviarAlarma(baja.tick,1,baja.activa,baja.valor,baja.limite);
    }
    if (pawBajaActiva() || alarmaApnea.activa()) alarmaPeepBaja.inhibirActivacion();
    if (pawBajaActiva() || alarmaPawAlta.activa() || alarmaApnea.activa()) alarmaVtBajo.inhibirActivacion();
    if(pawBajaActiva())alarmaVtAlto.inhibirActivacion();
    if(extraerFalloSecuenciador()) {
      FORMATEAR_SERIE(salidaSerie,60,"E,%lu,SECUENCIADOR,sin inicio",tick);
      enviar(salidaSerie);
    }
    CambioGas gas;
    if(extraerCambioGas(gas)) {
      enviarAlarma(gas.tick,8,gas.activa,gas.linea,0);
    }
    if(cambioAlim) {
      enviarAlarma(cambioAlimentacion.tick,9,cambioAlimentacion.activa,cambioAlimentacion.valor,1);
    }
    for(uint8_t i=0;i<resultadoFio2.cantidad;i++) {
      const CambioFio2 &c=resultadoFio2.cambios[i];
      enviarAlarma(c.tick,c.alta ? 6:7,c.activa,c.valor,c.limite,c.valorValido);

    }
#if !defined(__AVR__) || ENSAYO_DIAGNOSTICO_RECURSOS
    const bool resumenEnviado=enviarResumen();
    DiagnosticoGas dg;
    if(!resumenEnviado && extraerDiagnosticoGas(dg)) {
      char *const aviso=salidaSerie;
      FORMATEAR_SERIE(aviso,60,"D,%lu,gas=%u/%u r=%d/%d p=%u w=%u",
        (unsigned long)dg.tick,(unsigned)dg.aire,(unsigned)dg.o2,dg.ratioAire,dg.ratioO2,
        (unsigned)dg.sondeo,(unsigned)dg.demora);
      enviar(aviso);
    }
#else
    enviarResumen();
#endif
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

    // Agrupar errores limita el trÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¡fico y conserva A como primera respuesta.

    char *const diagnostico=salidaSerie;

    if (reinicioPendiente) {

      if (reinicioPorWatchdog()) {

        FORMATEAR_SERIE(diagnostico, 60, "E,%lu,WATCHDOG,wdt", tick);

      } else {

        FORMATEAR_SERIE(diagnostico, 60, "E,%lu,REINICIO,boot", tick);

      }

      enviar(diagnostico);

      reinicioPendiente = false;

    } else if (invalidasPendientes) {

      FORMATEAR_SERIE(diagnostico, 60, "E,%lu,TRAMA_INVALIDA,cantidad=%u",

               tick, (unsigned)invalidasPendientes);

      enviar(diagnostico);

      invalidasPendientes = 0;

    }

    if(ruidoInicioPendiente) {
      FORMATEAR_SERIE(diagnostico,60,"E,%lu,OTRO,RUIDO_INICIO cantidad=%u",tick,(unsigned)ruidoInicioPendiente);
      enviar(diagnostico);ruidoInicioPendiente=0;
    }

#if ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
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

#endif
#if defined(__AVR__)
    if (ENSAYO_BLOQUEO_WATCHDOG && tick == 50) {
      // A ya se enviÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â³. Vaciar UART permite observar el ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Âºltimo tick antes del bloqueo.
      puertoBanco.flush();
      while (true) {}
    }
#endif
#if ENSAYO_TIEMPOS_MCU
    // Drenaje conservador de T/R/L/E. El coste del D de medicion va despues.
    puertoBanco.flush();
    const uint32_t relojMcu=micros();
    if(tiemposMcu.agregar(calculoMcu,aMcu,deltaMcu(inicioMcu,relojMcu))) {
      FORMATEAR_SERIE(salidaSerie,64,"D,%lu,m=%08lX/%08lX/%08lX/%08lX/64",tick,
        (unsigned long)tiemposMcu.maximos[0],(unsigned long)tiemposMcu.maximos[1],
        (unsigned long)tiemposMcu.maximos[2],(unsigned long)relojMcu);
      enviar(salidaSerie);tiemposMcu.reiniciar();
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

    if(MODO_INGENIERIA && !primeraKRecibida && !conectado && !largo && !descartar && (uint8_t)c>=0x80) {
      if(ruidoInicioPendiente!=UINT16_MAX)++ruidoInicioPendiente;
      continue;
    }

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
  if(extraerFalloCola()) {
    FORMATEAR_SERIE(salidaSerie,64,"E,%lu,OTRO,UART_TX_SAT",ultimoTickUSB);enviar(salidaSerie);
  }
  bool estadoCom;
  if(extraerCambioCom(estadoCom))comPorInformar=true;
  if(conectado && huboActuadoresSesion) {
    avisarEquipo(ultimoTickUSB);
    if(comPorInformar) {
      uint32_t ahora,ultimo;uint8_t buenos;bool sync;
      diagnosticoCom(ahora,ultimo,buenos,sync);
      const uint32_t demora=comFallaActiva() ? ahora-ultimo : 0;
      FORMATEAR_SERIE(salidaSerie,60,"L,%lu,COM_FALLA,A,%u,%lu,1500",ultimoTickUSB,
        comFallaActiva() ? 1u : 0u,(unsigned long)demora);
      enviar(salidaSerie);comPorInformar=false;
    }
#if ENSAYO_DIAGNOSTICO_RECURSOS
    if(extraerDiagnosticoCom()) {
      uint32_t ahora,ultimo;uint8_t buenos;bool sync;
      diagnosticoCom(ahora,ultimo,buenos,sync);
      FORMATEAR_SERIE(salidaSerie,60,"D,%lu,C=%lu h=%lu q=%u s=%u a=%u",ultimoTickUSB,
        (unsigned long)ahora,(unsigned long)ultimo,(unsigned)buenos,(unsigned)sync,comFallaActiva() ? 1u : 0u);
      enviar(salidaSerie);
    }
#endif
#if ENSAYO_DIAGNOSTICO_USB
    // Una sola instantanea por silencio, incluso si no vuelve a llegar una S
    // valida. No depende del envio de A ni vacia invalidasPendientes.
    if(!silencioUsbInformado && (uint32_t)(millis()-ultimoByteUsb)>=200) {
      enviarDiagnosticoUsb(ultimoTickUSB);silencioUsbInformado=true;
    }
#endif
  }

}

