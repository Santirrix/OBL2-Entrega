#pragma once
#include "capa_sensores.h"

// H se implementa con analogRead/SDP810 o con un doble de prueba.
// Llamar AL FINAL de cada tick de 10 ms. O2 ya tiene filtro analogico.
template<class H> class AdquisicionSensores {
 public:
  explicit AdquisicionSensores(H &h):hw(h){}
  bool iniciar(){hay=false;hw.referencia5V();return hw.iniciarDpPromedio();}
  bool leer(uint32_t tick,EntradasAdc &salida,long &escala) {
    if(hay && tick<=ultimo)return false;
    hay=true;ultimo=tick;
    EntradasAdc s{};
    s.o2=hw.adcO2();s.reservorio=hw.adcReservorio();s.din=hw.digitales();
    s.valida=hw.leerDp(s.dp,escala); // Una sola lectura: promedio desde la anterior.
    uint16_t suma=0;
    for(uint8_t i=0;i<4;i++)suma+=hw.adcPaw(); // Las ultimas cuatro conversiones.
    s.paw=(suma+2)/4;salida=s;return true;
  }
 private:
  H &hw;bool hay=false;uint32_t ultimo=0;
};

inline bool decodificarSdp810(const uint8_t *b,long &dp,long &escala) {
  for(uint8_t i=0;i<9;i+=3) {
    uint8_t crc=0xff;
    for(uint8_t j=i;j<i+2;j++) {
      crc^=b[j];
      for(uint8_t k=0;k<8;k++)crc=(uint8_t)((crc&0x80) ? (crc<<1)^0x31 : crc<<1);
    }
    if(crc!=b[i+2])return false;
  }
  escala=(uint16_t)((uint16_t)b[6]<<8 | b[7]);
  dp=(int16_t)((uint16_t)b[0]<<8 | b[1]);
  return escala>0;
}
