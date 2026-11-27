#include <assert.h>
#include <cmath>
#include <iostream>
#include "../firmware_base/control.cpp"

static void resumenConCaida(uint8_t ciclos,float actual=399.5f,float anterior=402.5f) {
  reiniciarControl(10);
  ciclosArranque=ciclos;
  pulsado=true;hayVtiAnterior=true;vtiAnterior=anterior;
  vti=actual;neto=0;ticksAbiertos=26;continua=true;satInsp=false;
  entregaLimitada=false;correccionVol=0;muestrasO2=0;inicioCiclo=700;
  terminar(999,peep_x10*.1f,0);
}

int main() {
  assert(configurarParametros(400,200,20,150,350,100));
  reiniciarControl(10);
  hayVtiAnterior=true;pulsado=true;
  correccionVol=-1.654f;volumenTick=15.318f;
  comenzar(224,0,15);
  assert(presupuestoPulsos==26); // Division apenas superior a26: no agregar27.
  correccionVol=0;volumenTick=400/26.6f;
  comenzar(524,0,15);
  assert(presupuestoPulsos==27); // Con mas de medio pulso de deficit, si agregarlo.
  resumenConCaida(4);
  assert(correccionVol>0 && ciclosArranque==5);
  resumenConCaida(5);
  assert(correccionVol==0 && ciclosArranque==5); // No extrapolar ruido tardio.
  resumenConCaida(5,410.5f,410.4f);
  assert(correccionVol<0); // Corregir antes del borde superior de cuantizacion.
  resumenConCaida(5,411.5f,398);
  assert(correccionVol==0); // Confirmar el salto aislado sin oscilar otro pulso.
  reiniciarControl(10);assert(ciclosArranque==0 && !hayVtiAnterior);
  ciclosArranque=5;
  assert(configurarParametros(400,120,30,50,350,80));
  const EntradasAdc adc={136,static_cast<uint16_t>(41+std::lround(5*44.129925f*1023/5000)),
    static_cast<uint16_t>(39+std::lround(.81f*4500*1023/5000)),0,1,true};
  for(unsigned n=0;n<35;n++) {
    capaSensores.desdeAdc(n,adc);
    actualizarMedicionFlujo(n,0,60,10,20.95f);
    Actuadores a{};const Sensores s={0,200,200,10000,1};controlar(n,s,a);
  }
  assert(ciclosArranque==0); // El cambio atomico reinicia la ventana inicial.
  std::cout<<"OK: cuota sin pulso extra, redondeo, adaptacion inicial, ruido tardio y reinicio\n";
}
