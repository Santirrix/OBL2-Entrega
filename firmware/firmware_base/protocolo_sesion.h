#pragma once
#include "sensores_actuadores.h"

extern bool conectado;
extern long dt_ms, escala_dp;
void iniciarSesion();
void atenderSesion();
void enviarActuadores(unsigned long tick, const Actuadores &actuadores);

#include "capa_sensores.h"
void iniciarSesionClinica();
void muestraClinica(uint32_t tick,const EntradasAdc &adc,long escala);
void eventoClinico(uint32_t tick,const char *texto,long valor);
