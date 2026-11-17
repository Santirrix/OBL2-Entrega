#pragma once
const int  VERSION_PROTOCOLO = 1;
const char GRUPO[] = "GRUPO-A-C-O";
const char FIRMWARE[] = "0.1";

// ----------------------------------------------------------- Modo ingeniería
// En modo ingeniería los parámetros se cargan acá y la base de tiempo es el tick del banco.
const bool MODO_INGENIERIA = true;

extern int vt_ml, fr_x10, ie_x10, peep_x10, plim_x10, fio2_pct;
