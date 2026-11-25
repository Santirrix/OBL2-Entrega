#include <assert.h>
#include <limits.h>
#include <string.h>
#include "../firmware_base/diagnostico_usb.h"

int main() {
  DiagnosticoUsb d;
  const char *vector="123456789\n";
  for(const char *p=vector;*p;p++)d.recibir((uint8_t)*p);
  assert(d.bytes==10 && d.lineas==1 && d.ultimoCrc==0x29b1 && d.parcial==0);
  d.recibir('$');d.recibir('S');
  assert(d.bytes==12 && d.lineas==1 && d.parcial==2);
  d.rechazar();assert(d.rechazadas==1 && d.validas==0);
  d.aceptar();assert(d.validas==1);
  for(unsigned i=0;i<300;i++)d.recibir('x');
  assert(d.parcial==127);
  d.lineas=d.validas=d.rechazadas=UINT16_MAX;
  d.recibir('\n');d.aceptar();d.rechazar();
  assert(d.lineas==UINT16_MAX && d.validas==UINT16_MAX && d.rechazadas==UINT16_MAX);
  d.bytes=UINT32_MAX;d.recibir('x');assert(d.bytes==0);
  return 0;
}
