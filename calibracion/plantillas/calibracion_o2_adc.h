#pragma once
// Provisional: permite adquirir el ensayo con todas las valvulas cerradas.
// Reemplazar SOLO con recalibrar_o2_adc.py. Unidades: % por cuenta ADC.
static const char O2_ADC_JUEGO[] = "SIN_CALIBRAR";
static const bool O2_ADC_CALIBRADA = false;
static const float O2_ADC_GANANCIA = 100.0f / (1023.0f * 63.76f * .05f / 5.0f);
static const float O2_ADC_OFFSET = 0.0f;
