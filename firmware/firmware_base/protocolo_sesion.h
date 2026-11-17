#pragma once
#include "sensores_actuadores.h"

extern bool conectado;
extern long dt_ms, escala_dp;
void iniciarSesion();
void atenderSesion();
void enviarActuadores(unsigned long tick, const Actuadores &actuadores);
