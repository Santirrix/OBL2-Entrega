#include "optimizacion_tamano.h"
#include "ensayo_uart.h"
#include "enlace_procesamiento.h"
// La carga pasiva A5 se reemplaza por el enlace real con RX habilitado.
void iniciarEnsayoUart(){iniciarProcesamiento();}
void transmitirCargaUart(unsigned long tick){(void)tick;}
