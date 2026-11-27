#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "../firmware_base/tiempos_mcu.h"
#include "../firmware_base/formato_serie.h"
int main(){
  assert(deltaMcu(0xfffffff0UL,0x10)==32);
  VentanaTiemposMcu v;
  for(unsigned i=0;i<100;i++)assert(v.agregar(i==82 ? 13000:100,i==82 ? 14000:200,15000)==(i==99));
  assert(v.n==100 && v.maximos[0]==13000 && v.maximos[1]==14000 && v.maximos[2]==15000);
  v.reiniciar();assert(v.n==0 && !v.maximos[0] && !v.maximos[1] && !v.maximos[2]);
  for(unsigned i=0;i<100;i++)v.agregar(UINT32_MAX,UINT32_MAX,UINT32_MAX);
  char s[64];const int n=FORMATEAR_SERIE(s,sizeof s,"D,%lu,m=%08lX/%08lX/%08lX/%08lX/64",
     2147483647UL,(unsigned long)v.maximos[0],(unsigned long)v.maximos[1],(unsigned long)v.maximos[2],4294967295UL);
  assert(n>=0 && n+5<=64);
  puts("OK:100muestras, maximo fuera del tick de reporte, reinicio de ventana, wrap32bits y trama<=64bytes");
}
