#include <assert.h>
#include <cmath>
#include <stdio.h>
#define ENSAYO_FALLO_SECUENCIADOR 1
#define ENSAYO_APNEA_DESDE 100UL
#define ENSAYO_APNEA_HASTA 1200UL
#include "../firmware_base/control.cpp"
int main() {
  assert(configurarParametros(400,200,20,100,350,21));
  reiniciarControl(10);reiniciarMedicionFlujo();Actuadores a{};unsigned fallos=0;
  for(unsigned k=0;k<1500;k++) {
    const EntradasAdc adc={136,static_cast<uint16_t>(k<32 ? 41:222),
      static_cast<uint16_t>(k<32 ? 39:785),0,1,true};
    capaSensores.desdeAdc(k,adc);actualizarMedicionFlujo(k,0,60,10,20.95f);
    const Sensores s={0,200,200,10000,1};controlar(k,s,a);
    if(extraerFalloSecuenciador()) {
      assert(k==(fallos ? 932u:482u) && !a.vinsp);++fallos;
      assert(!extraerFalloSecuenciador());
    }
  }
  assert(fallos==2 && hayCiclo && inicioCiclo==1200);
  reiniciarControl(10);assert(!extraerFalloSecuenciador());
  puts("OK: supervision tecnica a1.5Tc, cierre/reintento, recuperacion y nueva sesion; independiente de APNEA");
}
