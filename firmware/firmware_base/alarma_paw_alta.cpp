#include "optimizacion_tamano.h"
#include <math.h>
#include "alarma_paw_alta.h"

void AlarmaPawAlta::reiniciarPersistencias() {
  conCorte = sinCorte = 0;
}

void AlarmaPawAlta::reiniciar() {
  encendida = hayTick = forzada = false;
  ultimoTick = 0;
  limiteAnterior = 0;
  reiniciarPersistencias();
}

bool AlarmaPawAlta::actualizar(const ResumenRespiracion &r, int limite,
                             CambioPawAlta &cambio) {
  // Un mismo resumen no puede contar dos veces; tampoco uno antiguo.
  if (hayTick && r.tick <= ultimoTick) return false;
  ultimoTick = r.tick;
  hayTick = true;
  if (limiteAnterior && limite != limiteAnterior) reiniciarPersistencias();
  limiteAnterior = limite;
  // Saturacion de flujo no invalida por si sola el corte de presion.
  // La continuidad del ciclo y la medicion de pico se validan por separado.
  if (!r.cicloContinuo || !isfinite(r.pico) || limite <= 0) {
    reiniciarPersistencias();
    return false; // Nunca resolver por falta de una medicion valida.
  }
  if (r.cortePresion || forzada) {
    sinCorte = 0;
    if (conCorte < 2) ++conCorte;
  } else {
    conCorte = 0;
    if (sinCorte < 2) ++sinCorte;
  }
  const bool activar = !encendida && conCorte == 2;
  const bool resolver = encendida && sinCorte == 2;
  if (!activar && !resolver) return false;
  encendida = activar;
  cambio = CambioPawAlta{r.tick, encendida, lroundf(r.pico*10), limite};
  return true;
}

bool AlarmaPawAlta::equipo(uint32_t tick,bool trabada,float p,int limite,CambioPawAlta &c) {
  forzada=trabada;
  if(!trabada || encendida)return false;
  encendida=true;reiniciarPersistencias();
  c={tick,true,lroundf(p*10),limite};return true;
}
