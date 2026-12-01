#include "optimizacion_tamano.h"
#include "capa_sensores.h"
#include "calibracion_sensores.h"
#include "calibracion_o2_adc.h"
#include <math.h>
#include <string.h>

CapaSensores capaSensores;
void CapaSensores::reiniciar() { *this=CapaSensores{}; }
bool CapaSensores::calibrada() const {
  return O2_ADC_CALIBRADA && strcmp(O2_ADC_JUEGO,JUEGO_SENSORES)==0 &&
    isfinite(O2_ADC_GANANCIA) && O2_ADC_GANANCIA>0 && isfinite(O2_ADC_OFFSET);
}
uint16_t CapaSensores::cuentas(float x) {
  if(!isfinite(x) || x<=0)return 0;
  if(x>=1023)return 1023;
  return (uint16_t)lroundf(x);
}
bool CapaSensores::comprobarAire(float x) {
  if(!isfinite(x) || x<104 || x>183){fallo=true;m.valida=false;}
  return !fallo;
}
bool CapaSensores::desdeBanco(uint32_t tick,const Sensores &s) {
  if(!nueva(tick))return false; // Nunca filtrar dos veces el mismo S.
  const bool valida=s.o2_uv>=0 && s.paw_mv>=0 && s.paw_mv<=5000 &&
                    s.pres_mv>=0 && s.pres_mv<=5000;
  const float v=s.o2_uv*1e-6f;
  if(valida) {
    if(!filtroInicial){vf=v;filtroInicial=true;}
    else vf+=.184f*(v-vf);
  }
  const EntradasAdc adc={cuentas(1023.0f*63.76f*vf/5.0f),
    cuentas(1023.0f*s.paw_mv/5000.0f),cuentas(1023.0f*s.pres_mv/5000.0f),
    s.dp,(uint8_t)s.din,valida};
  return procesar(tick,adc);
}
bool CapaSensores::desdeAdc(uint32_t tick,const EntradasAdc &s) {
  if(!nueva(tick))return false;
  return procesar(tick,s);
}
bool __attribute__((noinline)) CapaSensores::procesar(uint32_t tick,const EntradasAdc &s) {
  const bool continua=!hayTick || tick-ultimoTick==1;
  ultimoTick=tick;hayTick=true;m.adc=s;m.valida=false;
  if(!s.valida || s.paw>1023 || s.reservorio>1023 || s.o2>1023) {
    if(!m.ceroListo){nCero=0;ceroP=ceroR=0;}
    return true;
  }
  // Cero con circuito y reservorio DESPRESURIZADOS. Nunca seguir el cero
  // durante la ventilacion. 32 lecturas consecutivas estables, ~320 ms.
  if(!m.ceroListo) {
    if(!continua || !nCero || s.paw+2<minP || s.paw>maxP+2 ||
        s.reservorio+2<minR || s.reservorio>maxR+2) {
      nCero=0;ceroP=ceroR=0;minP=maxP=s.paw;minR=maxR=s.reservorio;
    }
    if(s.paw<minP)minP=s.paw;
    if(s.paw>maxP)maxP=s.paw;
    if(s.reservorio<minR)minR=s.reservorio;
    if(s.reservorio>maxR)maxR=s.reservorio;
    if(maxP-minP>2 || maxR-minR>2){nCero=0;ceroP=ceroR=0;return true;}
    ceroP+=s.paw;ceroR+=s.reservorio;
    if(++nCero<32)return true;
    ceroP/=32;ceroR/=32;m.ceroListo=true;
  }
  m.paw=(s.paw-ceroP)*(5000.0f/1023.0f)/44.129925f;
  m.reservorioBar=(s.reservorio-ceroR)*(5000.0f/1023.0f)/4500.0f;
  const float ph=m.paw*.980665f;
  if(!pawInicial){m.pawFiltradaHpa=ph;pawInicial=true;}
  else m.pawFiltradaHpa+=.184f*(ph-m.pawFiltradaHpa);
  m.o2Pct=(O2_ADC_GANANCIA*s.o2+O2_ADC_OFFSET)*1013.25f/(1013.25f+m.pawFiltradaHpa);
  m.valida=isfinite(m.o2Pct) && s.o2>0 && s.o2<1023 && !fallo;
  return true;
}
