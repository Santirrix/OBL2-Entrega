#pragma once
// DP digital; presion ADC con cero por sesion. O2_ADC vive en su propio header.
#define CAL_FM_ID 0xA4333658UL
const char JUEGO_SENSORES[] = "lote01";
// PAW/PRES_CERO_MV y O2_GANANCIA/OFFSET conservados solo por compatibilidad.
const float DP_CERO_PA = -2.52750000000e-01f;
const float FLUJO_A = 1.52100098125e+00f;
const float FLUJO_B = 1.86856120204e-02f;
const float PAW_CERO_MV = 2.16765000000e+02f;
const float PRES_CERO_MV = 1.75725000000e+02f;
const float O2_GANANCIA = 2.27191385940e-03f;
const float O2_OFFSET = -5.21811623250e-04f;
const float CAUDAL_AIRE_LMIN = 7.55494209169e+01f;
const float CAUDAL_O2_LMIN = 7.15189750791e+01f;
const float SUBIDA_AIRE_BAR_TICK = 1.27584084573e-02f;
const float SUBIDA_O2_BAR_TICK = 1.20777669165e-02f;
