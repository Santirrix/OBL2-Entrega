#pragma once
// Nominales de simulacion. Sustituir por los2 puntos medidos en el E/P fisico.
const unsigned PWM_PILOTO_0=0;
const unsigned PWM_PILOTO_75=255;
static_assert(PWM_PILOTO_0<PWM_PILOTO_75 && PWM_PILOTO_75<=255,"Calibracion piloto invalida");
inline unsigned char corregirPiloto(unsigned char nominal){
  return (unsigned char)(PWM_PILOTO_0+((unsigned)nominal*(PWM_PILOTO_75-PWM_PILOTO_0)+127)/255);
}
