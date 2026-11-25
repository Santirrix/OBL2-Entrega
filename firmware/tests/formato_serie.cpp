#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "../firmware_base/formato_serie.h"

template<class... Args> void comparar(size_t capacidad,const char *fmt,Args... args) {
  char real[192],esperado[192];
  memset(real,0xa5,sizeof real);memset(esperado,0xa5,sizeof esperado);
  const int a=formatearSerie(real,capacidad,fmt,args...);
  const int b=snprintf(esperado,capacidad,fmt,args...);
  assert(a==b && memcmp(real,esperado,sizeof real)==0);
}
int main() {
  for(size_t cap=0;cap<=80;cap++) {
    comparar(cap,"%ld/%ld",-2147483647L-1,2147483647L);
    comparar(cap,"%lu/%u",4294967295UL,(unsigned)65535);
    comparar(cap,"D,%lu,U=%08lX N=%04X V=%04X E=%04X X=%04X P=%u",
      2147483647UL,4294967295UL,0u,15u,256u,65535u,255u);
    comparar(cap,"R,%lu,%ld,%s,%ld,%s,%s,%ld,%ld",42UL,-12L,"",50L,"400","",200L,100L);
    comparar(cap,"L,%lu,FIO2_BAJA,A,%u,%s,%d",42UL,1u,"",95);
    comparar(cap,"H,%d,%s,%s",1,"GRUPO-A-C-O","0.10.1-flash");
    comparar(cap,"%c%%,%02X,%03d,%s",'E',10u,-5,"");
  }
  uint32_t r=123456789;
  for(unsigned i=0;i<20000;i++) {
    r=r*1664525u+1013904223u;
    const long n=(long)(int32_t)r;
    comparar(i%70,"D,%lu,n=%ld x=%08lX c=%c",(unsigned long)r,n,(unsigned long)r,'I');
  }
  char opcionales[60];
  assert(formatearSerie(opcionales,sizeof opcionales,"R,%v,%v,%v",(long)INT32_MIN,0L,-20L)==8);
  assert(strcmp(opcionales,"R,,0,-20")==0);
  char c[4]="xxx";
  char texto[32];
  assert(FORMATEAR_SERIE(texto,sizeof texto,"%S/%s",TEXTO_SERIE("PAW_ALTA"),"")==9);
  assert(strcmp(texto,"PAW_ALTA/")==0);
  assert(FORMATEAR_SERIE(c,sizeof c,"%S",TEXTO_SERIE("APAGADO"))==7 && strcmp(c,"APA")==0);
  assert(formatearSerie(c,sizeof c,"%f")==-1 && c[0]=='\0');
  assert(formatearSerie(nullptr,0,"%ld",-2147483647L-1)==11);
  puts("OK: formato identico a snprintf, limites32bits, vacios, HEX, truncacion y 20000 combinaciones");
}
