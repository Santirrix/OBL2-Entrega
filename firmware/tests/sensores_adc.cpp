#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string>
#include "../firmware_base/capa_sensores.h"
#include "../firmware_base/adquisicion_sensores.h"
#include "../firmware_base/gestion_gases.h"
static void cerca(float a,float b,float eps=.001f){assert(fabsf(a-b)<eps);}
struct Hardware {
  std::string orden;
  void referencia5V(){orden+='V';}
  bool iniciarDpPromedio(){orden+='I';return true;}
  uint16_t adcO2(){orden+='O';return 137;}
  uint16_t adcReservorio(){orden+='R';return 40;}
  uint8_t digitales(){orden+='D';return 1;}
  bool leerDp(long &dp,long &escala){orden+='S';dp=-123;escala=60;return true;}
  uint16_t adcPaw(){orden+='P';return 41;}
};
int main() {
  CapaSensores c;Sensores s={-123,200,200,10000,1};
  assert(c.desdeBanco(0,s));assert(c.medidas().adc.o2==130);
  s.o2_uv=20000;assert(c.desdeBanco(1,s));
  assert(c.medidas().adc.o2==154); // 10 mV + .184*(20-10) mV.
  assert(!c.desdeBanco(1,s));assert(c.medidas().adc.o2==154);
  assert(!c.desdeBanco(0,s));
  c.reiniciar();s.o2_uv=10000;
  for(uint32_t k=0;k<31;k++){c.desdeBanco(k,s);assert(!c.medidas().ceroListo);}
  c.desdeBanco(31,s);assert(c.medidas().ceroListo && c.medidas().valida);
  cerca(c.medidas().paw,0);cerca(c.medidas().reservorioBar,0);
  assert(c.medidas().adc.dp==-123 && c.medidas().adc.din==1);
  s.paw_mv=1000;s.pres_mv=2000;s.o2_uv=20000;c.desdeBanco(32,s);
  const auto m=c.medidas();
  cerca(m.paw,(205-41)*5000.0f/1023/44.129925f);
  cerca(m.pawFiltradaHpa,.184f*m.paw*.980665f);
  const float vf=10000*1e-6f+.184f*(20000*1e-6f-10000*1e-6f);
  assert(m.adc.o2==CapaSensores::cuentas(1023*63.76f*vf/5));
  assert(c.desdeBanco(33,s));assert(c.medidas().pawFiltradaHpa>m.pawFiltradaHpa);
  // El camino fisico recibe un ADC ya filtrado, sin aplicar otro RC a O2.
  CapaSensores fis;EntradasAdc adc={130,41,40,87,1,true};
  for(unsigned k=0;k<32;k++)fis.desdeAdc(k,adc);
  adc.o2=260;fis.desdeAdc(32,adc);assert(fis.medidas().adc.o2==260);
  assert(CapaSensores::cuentas(-1)==0 && CapaSensores::cuentas(5000)==1023);
  adc.o2=1023;fis.desdeAdc(33,adc);assert(!fis.medidas().valida);
  adc.o2=260;fis.desdeAdc(34,adc);assert(fis.medidas().valida);
  // Un escalon de presion parcial debe compensarse con Paw al MISMO atraso.
  CapaSensores escalon;s={0,200,200,50000,1};
  for(unsigned k=0;k<32;k++)escalon.desdeBanco(k,s);
  const float basal=escalon.medidas().o2Pct;
  for(unsigned k=32;k<80;k++) {
    s.paw_mv=3289;s.o2_uv=53387;escalon.desdeBanco(k,s);
    assert(fabsf(escalon.medidas().o2Pct-basal)<.4f);
  }
  assert(c.comprobarAire(104) && c.comprobarAire(183));
  assert(!c.comprobarAire(103.99f) && !c.comprobarAire(130));
  c.reiniciar();assert(c.comprobarAire(130));assert(!c.comprobarAire(183.01f));
  c.reiniciar();s.paw_mv=200;s.pres_mv=200;
  for(unsigned k=0;k<20;k++)c.desdeBanco(k,s);
  s.pres_mv=-1;c.desdeBanco(20,s);s.pres_mv=200;
  for(unsigned k=21;k<52;k++)c.desdeBanco(k,s);
  assert(!c.medidas().ceroListo);c.desdeBanco(52,s);assert(c.medidas().ceroListo);
  Hardware hw;AdquisicionSensores<Hardware> adquisicion(hw);long escala=0;
  assert(adquisicion.iniciar() && adquisicion.leer(0,adc,escala));
  assert(hw.orden=="VIORDSPPPP" && escala==60 && adc.dp==-123 && adc.paw==41);
  assert(!adquisicion.leer(0,adc,escala));assert(hw.orden=="VIORDSPPPP");
  uint8_t b[9]={0xff,0x85,0,0,0,0,0,60,0};
  for(unsigned i=0;i<9;i+=3){uint8_t crc=255;for(unsigned j=i;j<i+2;j++){crc^=b[j];for(unsigned k=0;k<8;k++)crc=(uint8_t)((crc&128)?(crc<<1)^0x31:crc<<1);}b[i+2]=crc;}
  long dp=0;assert(decodificarSdp810(b,dp,escala) && dp==-123 && escala==60);
  b[5]^=1;assert(!decodificarSdp810(b,dp,escala));
  // Pendiente cuantizada alternante: no confundir fluctuacion ADC con gas fallado.
  GestionGases g;g.reiniciar(10);Actuadores a{};long p=500;
  for(unsigned k=0;k<30;k++) {
    a=Actuadores{};a.vaire=1;
    g.paso(k,p,a);p+=(k%2 ? 54 : 59);assert(!g.activa());
  }
  assert(g.estado(1)==GAS_NORMAL);
  for(unsigned k=30;k<39;k++){
    a=Actuadores{};a.vaire=1;g.paso(k,p,a);
    if(g.estado(1)==GAS_BLOQUEADA)break;
  }
  assert(g.activa() && g.estado(1)==GAS_BLOQUEADA && a.vo2 && !a.vaire);
  // Un hueco invalida la pendiente anterior, no la alarma enclavada.
  a=Actuadores{};g.paso(4000,p,a);assert(g.activa());
  puts("OK: ADC, RC una vez/tick, cero, compensacion Paw, rangos, adquisicion, SDP CRC y pendiente GAS");
}
