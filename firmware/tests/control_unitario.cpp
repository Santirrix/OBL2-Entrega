#include <assert.h>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <vector>
#include "../firmware_base/control.h"
#include "../firmware_base/configuracion.h"
#include "../firmware_base/calibracion_sensores.h"
#include "../firmware_base/medicion_flujo.h"

static Sensores lectura(float presion, float reservorio, float q) {
  const float dp = FLUJO_A*q+FLUJO_B*q*std::fabs(q);
  const float factor = 1+presion*98.0665f/101325;
  Sensores s = {
    std::lround((dp+DP_CERO_PA)*60),
    std::lround(PAW_CERO_MV+presion*44.129925f),
    std::lround(PRES_CERO_MV+reservorio*4500),
    std::lround((20.95f*factor-O2_OFFSET)/O2_GANANCIA), 1
  };
  return s;
}

static void paso(unsigned tick,const Sensores &s,Actuadores &a) {
  actualizarMedicionFlujo(tick,s.dp,60,10,20.95f);
  controlar(tick,s,a);
  assert(!(a.vo2 && a.vaire));
}

static void reiniciar() {
  reiniciarMedicionFlujo();
  reiniciarControl(10);
}

static std::vector<unsigned> capturarCiclo() {
  std::vector<unsigned> salida;
  Actuadores a{};
  bool abierto=false;
  for (unsigned tick=0;tick<300;++tick) {
    paso(tick,lectura(15,.81f,abierto ? 75.0f : 0.0f),a);
    abierto=a.vinsp;
    salida.push_back((unsigned(a.piloto)<<3) | (a.vinsp ? 4u : 0u) |
                     (a.vaire ? 2u : 0u) | (a.vo2 ? 1u : 0u));
  }
  return salida;
}

int main() {
  assert(configurarParametros(400,200,20,150,350,100));
  const auto revision=revisionParametros();
  assert(configurarParametros(400,200,20,150,350,100));
  assert(revisionParametros()==revision);
  assert(!configurarParametros(401,200,20,150,350,100));
  assert(vt_ml==400 && revisionParametros()==revision);
  assert(!configurarParametros(400,55,20,150,350,100));
  assert(!configurarParametros(400,200,22,150,350,100));
  assert(!configurarParametros(400,200,20,155,350,100));
  assert(!configurarParametros(400,200,20,150,351,100));
  assert(!configurarParametros(400,200,20,150,350,20));

  reiniciar();
  Actuadores a;
  paso(0,lectura(0,0,0),a);
  assert(!a.vinsp && (a.vo2 || a.vaire));
  paso(1,lectura(15,.81f,0),a);
  assert(!a.vo2 && !a.vaire && a.piloto==255);

  // Un límite ya cercano debe inhibir el primer pulso y acabar la entrega.
  reiniciar();
  for (unsigned tick=0;tick<300;++tick) {
    paso(tick,lectura(34,.81f,0),a);
    assert(!a.vinsp);
    if (tick>100) assert(faseControl()=='E');
  }
  ResumenRespiracion r;
  assert(extraerResumen(r));
  assert(r.bloqueoPreventivo && r.cortePresion && r.motivoFinEntrega==FIN_PRESION && r.tick==299);
  assert(std::fabs(r.frecuencia-20)<.01);
  assert(!extraerResumen(r));

  // Un bloqueo transitorio no es corte efectivo si luego se termina por tiempo.
  reiniciar();
  for (unsigned tick=0;tick<300;++tick)
    paso(tick,lectura(tick<3 ? 34.0f : 15.0f,.81f,0),a);
  assert(extraerResumen(r));
  assert(r.bloqueoPreventivo && !r.cortePresion && r.motivoFinEntrega==FIN_TIEMPO);

  // Una entrega que alcanza su objetivo tras un veto transitorio no es corte.
  reiniciar();
  for (unsigned tick=0;tick<300;++tick)
    paso(tick,lectura(tick<3 ? 34.0f : 15.0f,.81f,
                     tick>=10 && tick<50 ? 60.0f : 0.0f),a);
  assert(extraerResumen(r));
  assert(r.bloqueoPreventivo && !r.cortePresion);
  assert(r.motivoFinEntrega==FIN_OBJETIVO || r.motivoFinEntrega==FIN_CUOTA);

  // Al agotarse Ti con la ultima apertura solicitada aun impedida, hay corte.
  reiniciar();
  for (unsigned tick=0;tick<300;++tick)
    paso(tick,lectura(tick>=93 && tick<100 ? 34.0f : 15.0f,.81f,0),a);
  assert(extraerResumen(r));
  assert(r.bloqueoPreventivo && r.cortePresion && r.motivoFinEntrega==FIN_TIEMPO_PRESION);

  // Margen de presion aun si la ultima subida observada fue cero.
  reiniciar();
  for (unsigned tick=0;tick<10;++tick) paso(tick,lectura(0,.81f,0),a);
  for (unsigned tick=10;tick<35;++tick) {
    paso(tick,lectura(34.2f,.81f,0),a);
    assert(!a.vinsp);
  }

  // Con caudal cero sigue contando el coste de un nuevo pulso.
  assert(configurarParametros(100,60,10,50,700,21));
  reiniciar();
  for (unsigned tick=0;tick<=10;++tick)
    paso(tick,lectura(5,.81f,(tick>0 && tick<10) ? 64.0f : 0.0f),a);
  assert(volumenRespiratorioMl()<100 && volumenRespiratorioMl()>93);
  assert(faseControl()=='P' && !a.vinsp);
  assert(configurarParametros(400,200,20,150,350,100));

  // Saturación espiratoria se publica como Vte no disponible.
  reiniciar();
  for (unsigned tick=0;tick<300;++tick) {
    auto s=lectura(15,.81f,0);
    if (tick==150) s.dp=-30000;
    paso(tick,s,a);
  }
  assert(extraerResumen(r));
  assert(!r.vteValido && r.vtiValido);

  // Una muestra omitida invalida las cifras del ciclo, sin inventar volumen.
  reiniciar();
  for (unsigned tick=0;tick<300;++tick) {
    if (tick==20) continue;
    paso(tick,lectura(15,.81f,0),a);
  }
  assert(extraerResumen(r));
  assert(!r.vtiValido && !r.vteValido);
  assert(!r.cortePresion && r.motivoFinEntrega==FIN_DISCONTINUIDAD);

  // Reiniciar sesión elimina resumen, estado y correcciones.
  reiniciar();
  assert(!extraerResumen(r) && faseControl()=='E');
  paso(0,lectura(15,.81f,0),a);
  assert(faseControl()=='I');
  assert(configurarParametros(300,120,30,50,300,40));
  paso(1,lectura(5,.81f,0),a);
  assert(faseControl()=='I');

  // Incluso con ciclos de 10 s, el reparto no deja 25 ticks cerrados en I.
  assert(configurarParametros(100,60,10,50,350,21));
  reiniciar();
  unsigned cerrados=0;
  bool anterior=false;
  for (unsigned tick=0;tick<1000;++tick) {
    paso(tick,lectura(5,.81f,anterior ? 80 : 0),a);
    if (faseControl()=='I') {
      cerrados=a.vinsp ? 0 : cerrados+1;
      assert(cerrados<25);
    } else cerrados=0;
    anterior=a.vinsp;
  }
  assert(extraerResumen(r));
  assert(std::fabs(r.frecuencia-6)<.01);
  // El historial adaptativo de sesiones anteriores no altera una nueva sesion.
  assert(configurarParametros(400,200,20,150,350,100));
  reiniciar();
  const auto referencia=capturarCiclo();
  bool abierto=false;
  for (unsigned tick=300;tick<900;++tick) {
    paso(tick,lectura(15,.81f,abierto ? 90.0f : 0.0f),a);
    abierto=a.vinsp;
  }
  reiniciar();
  assert(capturarCiclo()==referencia);
  std::cout<<"OK: control, bloqueos preventivos, corte efectivo, tiempo con presion, datos omitidos y reinicio\n";
}
