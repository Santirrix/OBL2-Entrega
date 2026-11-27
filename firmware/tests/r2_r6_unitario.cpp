#include <assert.h>
#include <cmath>
#include <iostream>
#include "../firmware_base/control.cpp"

static unsigned k=0;
static Actuadores a{};
static void paso(float p,float tanque=.81f,long dp=0) {
  const EntradasAdc adc={136,static_cast<uint16_t>(41+std::lround(p*44.129925f*1023/5000)),
    static_cast<uint16_t>(39+std::lround(tanque*4500*1023/5000)),dp,1,true};
  capaSensores.desdeAdc(k,adc);
  actualizarMedicionFlujo(k,dp,60,10,20.95f);
  const Sensores s={dp,200,200,10000,1};
  controlar(k++,s,a);assert(!(a.vo2 && a.vaire));
}
static void inicio(int peep=100) {
  assert(configurarParametros(400,200,20,peep,350,21));
  reiniciarMedicionFlujo();reiniciarControl(10);k=0;
  for(unsigned i=0;i<32;i++)paso(0,0);
  paso(peep*.1f);
  assert(hayCiclo && inicioCiclo==32);
}
int main() {
  // Duraciones limite: meseta al FINAL real, no 150 ms antes ni a fin de Ti.
  for(unsigned disponible: {0u,1u,4u,5u,14u,15u,30u}) {
    inicio();const unsigned cierre=32+100-disponible;
    while(k<cierre)paso(20);
    cerrarEntrega(cierre,FIN_OBJETIVO);
    const unsigned fin=cierre+(disponible<15 ? disponible : 15);
    while(k<fin){paso(20);assert(etapa==PAUSA);}
    paso(23);
    assert(etapa==ESPIRACION && mesetaLista==(disponible>=5));
    const float ultima=capaSensores.medidas().paw;
    while(k<332)paso(10);
    ResumenRespiracion r;assert(extraerResumen(r));
    assert(r.mesetaValida==(disponible>=5));
    assert(std::fabs(r.meseta-ultima)<.001f);
  }
  // R6: caida estricta >0.5 en cinco intervalos y pulsos de un tick.
  CompensacionPeep cp;cp.comenzar(false);
  for(int n=0;n<5;n++)assert(!cp.paso(10,10,true,true,true));
  assert(!cp.paso(7.99f,10,false,true,true)); // nunca en entrega
  cp.comenzar(false);
  for(int n=0;n<5;n++)assert(!cp.paso(8.4f,10,true,true,true));
  assert(!cp.paso(7.9f,10,true,true,true)); // no mas de0.5
  assert(cp.paso(7.8f,10,true,true,true));
  assert(!cp.paso(7.8f,10,true,true,true));
  assert(cp.paso(7.8f,10,true,true,true));
  assert(!cp.paso(9,10,true,true,true));
  assert(!cp.paso(7,10,true,false,true)); // hueco corta la secuencia
  cp.comenzar(true);
  for(int n=0;n<20;n++)assert(!cp.paso(10-n*.2f,10,true,true,true));
  cp.comenzar(false);
  for(int n=0;n<20;n++)assert(!cp.paso(10-n*.2f,10,true,true,false)); // predictor

  AlarmaPawBaja baja;CambioPawBaja cambio;
  baja.comenzar(100);
  for(unsigned n=0;n<49;n++)assert(!baja.muestra(n,6,true,cambio));
  assert(baja.muestra(49,6,true,cambio) && cambio.activa);
  assert(baja.falloAnterior()); // tambien si un cambio aborta este ciclo parcial
  assert(baja.terminar(299,20,false,true,cambio)==false && baja.falloAnterior());
  baja.comenzar(100);assert(!baja.terminar(599,20,false,true,cambio));
  baja.comenzar(100);assert(baja.terminar(899,20,false,true,cambio) && !cambio.activa);
  baja.reiniciar();
  for(unsigned c=0;c<5;c++) {
    baja.comenzar(100);
    bool cambioEsperado=c==2 || c==4;
    assert(baja.terminar(299+300*c,20,c<3,true,cambio)==cambioEsperado);
    if(cambioEsperado)assert(cambio.activa==(c==2));
  }
  baja.reiniciar();baja.comenzar(100);baja.terminar(1,20,false,true,cambio);
  baja.comenzar(200);assert(baja.referencia()==100);baja.terminar(2,20,false,true,cambio);
  baja.comenzar(200);assert(baja.referencia()==100);baja.terminar(3,20,false,true,cambio);
  baja.comenzar(200);assert(baja.referencia()==200);
  baja.reiniciar();baja.comenzar(100);assert(baja.terminar(1,12.9f,false,true,cambio));
  assert(baja.falloAnterior());

  // Una espiracion R6 invalida VTe aunque DP no sature; siguiente ciclo normal recupera.
  inicio();
  while(k<212)paso(20);
  bool previo=false;unsigned pulsos=0;
  while(k<222) {
    paso(6);assert(!(previo && a.vinsp));previo=a.vinsp;pulsos+=a.vinsp;
  }
  assert(pulsos>0);
  while(k<332)paso(10);
  ResumenRespiracion r;assert(extraerResumen(r));
  assert(r.compensada && r.espiracionCompensada && !r.vteValido);
  while(k<632)paso(k%300<100 ? 20 : 10);
  assert(extraerResumen(r) && !r.compensada && r.vteValido);

  // Pico insuficiente: la respiracion siguiente no intenta R6.
  inicio();while(k<332)paso(10);
  assert(extraerResumen(r) && r.presionFallida);
  while(k<512)paso(20);
  while(k<532){paso(6);assert(!a.vinsp);}
  while(k<632)paso(10);
  assert(extraerResumen(r) && r.compensacionInhibida && !r.compensada);
  // Compensacion limitada a pausa: meseta perturbada vacia; VTe espiratorio valido.
  inicio();while(k<42)paso(20);
  cerrarEntrega(k,FIN_OBJETIVO);
  while(k<47)paso(20);
  while(k<52)paso(6);
  while(k<332)paso(10);
  assert(extraerResumen(r) && r.compensada && !r.espiracionCompensada);
  assert(!r.mesetaValida && r.vteValido);
  // Contadores acotados: maximo ciclo permitido, sin desbordar en 1000ticks.
  inicio();assert(configurarParametros(100,60,10,50,350,21));
  const unsigned inicioLargo=k;
  while(k<inicioLargo+1000)paso(20);
  assert(extraerResumen(r) && std::fabs(r.frecuencia-6)<.001f);
  // Muestra omitida: cifras no disponibles; nueva sesion limpia alarma e inhibicion.
  inicio();k++;while(k<332)paso(20);
  assert(extraerResumen(r) && !r.vteValido && !r.mesetaValida);
  inicio();assert(!pawBajaActiva() && !compensacion.inhibida());
  std::cout<<"OK: R2 0/1/4/5/14/15/30ticks, meseta final; R6, predictor, 3/2 ciclos, referencia PEEP, inhibicion, VTe y reinicio\n";
}
