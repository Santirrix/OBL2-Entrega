#pragma once
// DP digital; presion ADC con cero por sesion. O2_ADC vive en su propio header.
#define CAL_FM_ID 0x0F636F62UL
const char JUEGO_SENSORES[] = "prueba02";
// PAW/PRES_CERO_MV y O2_GANANCIA/OFFSET conservados solo por compatibilidad.
const float DP_CERO_PA = -2.62500000000e-01f;
const float FLUJO_A = 1.43575727000e+00f;
const float FLUJO_B = 1.97675995605e-02f;
const float PAW_CERO_MV = 2.03240000000e+02f;
const float PRES_CERO_MV = 1.93190000000e+02f;
const float O2_GANANCIA = 2.01397766740e-03f;
const float O2_OFFSET = -1.04616649540e-04f;
const float CAUDAL_AIRE_LMIN = 7.52064042498e+01f;
const float CAUDAL_O2_LMIN = 7.14332209123e+01f;
const float SUBIDA_AIRE_BAR_TICK = 1.27004815177e-02f;
const float SUBIDA_O2_BAR_TICK = 1.20632851816e-02f;
