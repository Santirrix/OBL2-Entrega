#include <math.h>
#include <stdlib.h>
#include "control.h"
#include "configuracion.h"
#include "calibracion_mezclador.h"
#include "calibracion_sensores.h"
#include "medicion_flujo.h"
#include "medicion_o2.h"

#if MODO_CONTROL_VENTILACION
namespace {
const float PRES_RES_TOPE_BAR = .8f;
const float PAUSA_MS = 150;
const float RAMPA_ESP_CM = 7.5f;
const float SUBIDA_INICIAL_CM = 11.1f;
const float FLUJO_FIN_ESP_LMIN = .5f;

enum Etapa { LLENANDO, ENTREGA, PAUSA, ESPIRACION };
Etapa etapa = LLENANDO;
long pasoMs = 10;
uint32_t inicioCiclo = 0, ultimoTick = 0, ticksCiclo = 300, ticksInsp = 100;
uint32_t tickCierre = 0, revisionAplicada = 0;
bool iniciada = false, hayCiclo = false, hayResumen = false;
bool entregaLimitada = false;
bool corte = false, pulsado = false, mesetaLista = false;
bool satInsp = false, satEsp = false, continua = true;
bool aperturaAnterior = false, primerPulso = true;
unsigned cerradas = 0;
float qAnterior = 0, pAnterior = 0, neto = 0;
float pico = 0, meseta = 0, vti = 0, sumaO2 = 0;
uint32_t muestrasO2 = 0, ticksAbiertos = 0, presupuestoPulsos = 0;
float subida = SUBIDA_INICIAL_CM, subidaPrimerTick = SUBIDA_INICIAL_CM;
float correccionVol = 0, objetivo = 400;
float correccionMezcla = 0, acumuladorMezcla = 0;
float volumenTick = 15;
float subidaReapertura = SUBIDA_INICIAL_CM;
bool inicioPulsoAnterior = false;
float vtiAnterior = 0;
bool hayVtiAnterior = false;
ResumenRespiracion pendiente{};

float limitar(float valor, float minimo, float maximo) {
  return fminf(maximo, fmaxf(minimo, valor));
}

uint8_t piloto(float cm) {
  return static_cast<uint8_t>(lroundf(limitar(cm * 255 / 75, 0, 255)));
}

void duraciones() {
  ticksCiclo = static_cast<uint32_t>(lroundf(600000.0f / (fr_x10 * pasoMs)));
  ticksInsp = static_cast<uint32_t>(lroundf(ticksCiclo * 10.0f / (10 + ie_x10)));
}

void comenzar(uint32_t tick, float q, float p) {
  duraciones();
  const float tiempoEntrega = fmaxf(1, ticksInsp - PAUSA_MS / pasoMs);
  // Distribuir pulsos evita terminar la entrega muy pronto dentro de Ti.
  const bool distribuir = vt_ml / tiempoEntrega < .9f * volumenTick;
  if (distribuir && !pulsado) correccionVol = 0;
  pulsado = pulsado || distribuir;
  inicioCiclo = tick;
  etapa = ENTREGA;
  hayCiclo = true;
  neto = 0;
  qAnterior = q;
  pAnterior = p;
  pico = p;
  sumaO2 = 0;
  muestrasO2 = 0;
  ticksAbiertos = 0;
  meseta = vti = 0;
  mesetaLista = satInsp = satEsp = corte = false;
  continua = true;
  entregaLimitada = false;
  primerPulso = true;
  cerradas = 0;
  aperturaAnterior = false;
  subida = subidaPrimerTick;
  objetivo = limitar(vt_ml + correccionVol, 50, 700);
  presupuestoPulsos = hayVtiAnterior && pulsado ?
      static_cast<uint32_t>(ceilf(objetivo/volumenTick)) : 0;
}

void terminar(uint32_t tick, float p, float q) {
  pendiente.tick = tick;
  pendiente.pico = pico;
  pendiente.meseta = meseta;
  pendiente.peep = p;
  pendiente.vti = vti;
  pendiente.vte = fmaxf(0, vti - neto);
  pendiente.frecuencia = 60000.0f / (ticksCiclo * pasoMs);
  pendiente.oxigeno = muestrasO2 ? sumaO2 / muestrasO2 : 0;
  pendiente.mesetaValida = mesetaLista && continua;
  pendiente.vtiValido = continua && !satInsp;
  pendiente.vteValido = continua && !satEsp;
  pendiente.cortePresion = corte;
  pendiente.pulsado = pulsado;
  pendiente.autoPeep = q < -FLUJO_FIN_ESP_LMIN;
  hayResumen = true;
  if (pendiente.vtiValido && ticksAbiertos && vti>0)
    volumenTick = limitar(vti/ticksAbiertos,1,30);
  if (corte && !pulsado) {
    pulsado = true;
    correccionVol = 0;
  } else if (pendiente.vtiValido && fabsf(p-peep_x10/10.0f)<=2.0f &&
             (!entregaLimitada || vti>vt_ml)) {
    const float gananciaNormal = 2.0f;
    const float ganancia = pulsado ? .3f*gananciaNormal : gananciaNormal;
    // Banda interna de adaptacion; la matriz mantiene VT +/-10 mL.
    // Evitar acumular ruido de pocos mL o un error de entrega limitada.
    float previsto = vti;
    const float cambio = vti-vtiAnterior;
    if (hayVtiAnterior && cambio<-.15f*volumenTick && fabsf(cambio)<.5f*volumenTick)
      previsto += limitar(cambio,-.25f*volumenTick,.25f*volumenTick);
    const float error = vt_ml-previsto;
    const float inferior = fminf(2.0f,.15f*volumenTick);
    const float superior = fminf(11.0f,volumenTick);
    float ajuste = error > 0 ? fmaxf(0,error-inferior) : fminf(0,error+superior);
    // Confirmar un cruce pequeno del borde superior: no deshacer por ruido
    // la seleccion de un pulso completo que acaba de corregir subentrega.
    if (ajuste<0 && ajuste>-2 && hayVtiAnterior && vtiAnterior<=vt_ml+superior)
      ajuste=0;
    const float pasoMax = (ajuste<0 ? .4f : .3f)*volumenTick;
    float cambioObjetivo = limitar(ganancia*ajuste,-pasoMax,pasoMax);
    if (cambioObjetivo>0) cambioObjetivo=fmaxf(.15f*volumenTick,cambioObjetivo);
    // La adaptacion de cuantizacion no acumula mas de medio pulso.
    const float limiteCorreccion = .5f*volumenTick;
    correccionVol = limitar(correccionVol + cambioObjetivo, -limiteCorreccion, limiteCorreccion);
  }
  hayVtiAnterior = pendiente.vtiValido && !entregaLimitada;
  if (hayVtiAnterior) vtiAnterior=vti;
  // La celda es lenta: corregir solo después de 30 s, con acción acotada.
  if (tick * (float)pasoMs >= 30000 && muestrasO2 && fio2_pct > 21 && fio2_pct < 100) {
    const float segundos = (tick-inicioCiclo) * pasoMs / 1000.0f;
    correccionMezcla = limitar(correccionMezcla +
        .00015f * (fio2_pct-pendiente.oxigeno) * segundos, -.1f, .1f);
  }
}

void cerrarEntrega(uint32_t tick) {
  etapa = PAUSA;
  tickCierre = tick;
  cerradas = 0;
}

void mezclar(float presBar, Actuadores &a) {
  if (presBar >= PRES_RES_TOPE_BAR) return;
  const float puro = limitar((fio2_pct/100.0f - .2095f) / (1-.2095f) +
                            correccionMezcla, 0, 1);
  // Pasar fracción volumétrica a fracción temporal con los dos caudales medidos.
  const float tiempoO2 = puro * CAUDAL_AIRE_LMIN /
      (puro * CAUDAL_AIRE_LMIN + (1-puro) * CAUDAL_O2_LMIN);
  acumuladorMezcla += tiempoO2;
  if (acumuladorMezcla >= 1) {
    acumuladorMezcla -= 1;
    a.vo2 = 1;
  } else a.vaire = 1;
}
}
#endif

void reiniciarControl(long dt_ms) {
  reiniciarCalibracionMezclador();
#if MODO_CONTROL_VENTILACION
  pasoMs = dt_ms;
  etapa = LLENANDO;
  iniciada = hayCiclo = hayResumen = false;
  pulsado = false;
  correccionVol = correccionMezcla = acumuladorMezcla = 0;
  subidaPrimerTick = SUBIDA_INICIAL_CM;
  hayVtiAnterior = false;
  volumenTick = 15;
  subidaReapertura = SUBIDA_INICIAL_CM;
  inicioPulsoAnterior = false;
  revisionAplicada = revisionParametros();
#else
  (void)dt_ms;
#endif
}

void controlar(unsigned long tick, const Sensores &s, Actuadores &a) {
  a = Actuadores{};
#if ENSAYO_CALIBRACION_MEZCLADOR
  pasoCalibracionMezclador(tick, s.pres_mv, a);
#elif MODO_CONTROL_VENTILACION
  const float p = presionViaAereaCmH2O(s.paw_mv);
  const float presBar = (s.pres_mv-PRES_CERO_MV) / 4500.0f;
  const float q = flujoLmin();
  const float oxigeno = oxigenoCompensadoPct(s.o2_uv,p);
  if (!isfinite(p) || !isfinite(q) || !isfinite(oxigeno) || pasoMs<=0) return;
  if (iniciada && tick<=ultimoTick) return;
  const uint32_t delta = iniciada ? tick-ultimoTick : 0;
  iniciada = true;
  ultimoTick = tick;
  if (hayCiclo) {
    if (delta != 1) {
      continua = false;
      if (etapa==ENTREGA) cerrarEntrega(tick);
    }
    neto += (qAnterior+q) * .5f * delta * pasoMs / 60.0f;
    pico = fmaxf(pico,p);
    if (aperturaAnterior) {
      subida = fmaxf(0,p-pAnterior);
      if (inicioPulsoAnterior) subidaReapertura = subida;
      if (primerPulso) {
        subidaPrimerTick = subida;
        primerPulso = false;
      }

    }
    if (labs(s.dp)>=30000) {
      if (etapa==ESPIRACION) satEsp=true;
      else satInsp=true;
    }
  }
  qAnterior = q;
  pAnterior = p;

  if (revisionAplicada != revisionParametros()) {
    // Aplicar los seis valores juntos, sin reutilizar un ciclo parcial.
    hayCiclo = false;
    etapa = LLENANDO;
    correccionVol = correccionMezcla = 0;
    pulsado = false;
    hayVtiAnterior = false;
    revisionAplicada = revisionParametros();
  }

  if (!hayCiclo && presBar>=.78f) comenzar(tick,q,p);
  if (hayCiclo && tick-inicioCiclo>=ticksCiclo) {
    comenzar(tick,q,p);
  }
  if (hayCiclo) {
    const uint32_t transcurridos = tick-inicioCiclo;
    if (etapa!=ESPIRACION && transcurridos>=ticksInsp) {
      if (etapa==PAUSA && tick-tickCierre>=5 && !mesetaLista) {
        meseta=p;
        mesetaLista=true;
      }
      vti=neto;
      etapa=ESPIRACION;
    }
    if (etapa==ENTREGA) {
      a.piloto=255;
      const float medioTick = fmaxf(0,q) * pasoMs / 120.0f;
      // Anticipar el coste del siguiente pulso (55%, con margen de cuantizacion)
      // incluso cuando el caudal actual es cero.
      const float alCerrar = neto + medioTick;
      const float reservaPulso = .55f*volumenTick;
      const uint32_t entregaTicks = ticksInsp > 15 ? ticksInsp-15 : 1;
      if (alCerrar + reservaPulso >= objetivo || transcurridos>=ticksInsp-5 ||
          (presupuestoPulsos && ticksAbiertos>=presupuestoPulsos)) {
        cerrarEntrega(tick);
      } else {
        bool abrir=true;
        if (pulsado) {
          const float trayectoria = objetivo * fminf(1,(transcurridos+1.0f)/entregaTicks);
          const float banda = aperturaAnterior ? .75f*volumenTick : -.25f*volumenTick;
          abrir = neto + medioTick < trayectoria + banda;
        }
        // Tras un tick cerrado no reutilizar la pequena subida de flujo continuo.
        const float prediccion = aperturaAnterior ? subida : fmaxf(subida,subidaReapertura);
        const bool bloqueo = p + prediccion + 1.0f >= plim_x10/10.0f;
        if (bloqueo) {
          abrir=false;
          corte=true;
        }
        cerradas=abrir ? 0 : cerradas+1;
        if (cerradas>=25) {
          if (bloqueo) {
            entregaLimitada=true;
            cerrarEntrega(tick);
          }
          else {
            abrir=true;
            cerradas=0;
          }
        }
        a.vinsp = etapa==ENTREGA && abrir;
      }
    }
    if (etapa==PAUSA) {
      a.piloto=255;
      const uint32_t pausaTicks = static_cast<uint32_t>(lroundf(PAUSA_MS/pasoMs));
      if (!mesetaLista && tick-tickCierre>=pausaTicks && pausaTicks>=5) {
        meseta=p;
        mesetaLista=true;
      }
    }
    if (etapa==ESPIRACION) {
      a.piloto=piloto(fmaxf(peep_x10/10.0f,p-RAMPA_ESP_CM));
    } else {
      sumaO2+=oxigeno;
      ++muestrasO2;
    }
  } else a.piloto=piloto(peep_x10/10.0f);
  if (a.vinsp) ++ticksAbiertos;
  inicioPulsoAnterior=a.vinsp && !aperturaAnterior;
  aperturaAnterior=a.vinsp;
  mezclar(presBar,a);
  if (hayCiclo && tick-inicioCiclo==ticksCiclo-1) terminar(tick,p,q);
#else
  (void)tick;
  (void)s;
#endif
}

bool extraerResumen(ResumenRespiracion &resumen) {
#if MODO_CONTROL_VENTILACION
  if (!hayResumen) return false;
  resumen=pendiente;
  hayResumen=false;
  return true;
#else
  (void)resumen;
  return false;
#endif
}

char faseControl() {
#if MODO_CONTROL_VENTILACION
  if (etapa==ENTREGA) return 'I';
  if (etapa==PAUSA) return 'P';
#endif
  return 'E';
}

float volumenRespiratorioMl() {
#if MODO_CONTROL_VENTILACION
  return neto;
#else
  return 0;
#endif
}
