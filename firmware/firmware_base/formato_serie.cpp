#include "optimizacion_tamano.h"
#include "formato_serie.h"
#include <stdarg.h>
#include <stdint.h>

namespace {
char leerFormato(const char *p) {
#if defined(__AVR__)
  return (char)pgm_read_byte(p);
#else
  return *p;
#endif
}
char hexadecimal(uint8_t n) { return (char)(n<10 ? '0'+n : 'A'+n-10); }
struct Texto {
  char *destino;
  size_t capacidad,total;
  void poner(char c) {
    if(capacidad && total<capacidad-1)destino[total]=c;
    ++total;
  }
  void numero(uint32_t n,bool negativo,bool hex,uint8_t ancho) {
    char digitos[10];uint8_t usados=0;
    do {
      if(hex){digitos[usados++]=hexadecimal((uint8_t)(n&15));n>>=4;}
      else {digitos[usados++]=(char)('0'+n%10);n/=10;}
    } while(n);
    if(negativo){poner('-');if(ancho)--ancho;}
    while(ancho>usados){poner('0');--ancho;}
    while(usados)poner(digitos[--usados]);
  }
  void terminar() {
    if(capacidad)destino[total<capacidad ? total : capacidad-1]='\0';
  }
};
}

int formatearSerie(char *destino,size_t capacidad,const char *formato,...) {
  Texto t={destino,capacidad,0};va_list args;va_start(args,formato);
  char c;
  while((c=leerFormato(formato++))!=0) {
    if(c!='%'){t.poner(c);continue;}
    c=leerFormato(formato++);
    if(c=='%'){t.poner('%');continue;}
    uint8_t ancho=0;
    if(c=='0') {
      c=leerFormato(formato++);
      while(c>='0' && c<='9') {
        ancho=(uint8_t)(ancho*10+(c-'0'));c=leerFormato(formato++);
      }
    }
    const bool largo=c=='l';
    if(largo)c=leerFormato(formato++);
    if((c=='s' || c=='S') && !largo && !ancho) {
      const char *s=va_arg(args,const char*);
      if(s) {char x;while((x=c=='S' ? leerFormato(s++):*s++)!=0)t.poner(x);}
    } else if(c=='c' && !largo && !ancho)t.poner((char)va_arg(args,int));
    else if(c=='v') {
      const int32_t n=(int32_t)va_arg(args,long);
      if(n!=INT32_MIN)t.numero(n<0 ? 0u-(uint32_t)n : (uint32_t)n,n<0,false,0);
    } else if(c=='d') {
      const int32_t n=largo ? (int32_t)va_arg(args,long) : (int32_t)va_arg(args,int);
      // Resta unsigned: tambien representa INT32_MIN sin desbordar un signed.
      t.numero(n<0 ? 0u-(uint32_t)n : (uint32_t)n,n<0,false,ancho);
    } else if(c=='u' || c=='X') {
      const uint32_t n=largo ? (uint32_t)va_arg(args,unsigned long) : (uint32_t)va_arg(args,unsigned int);
      t.numero(n,false,c=='X',ancho);
    } else {
      // Un formato nuevo necesita ampliar esta rutina y sus pruebas.
      va_end(args);if(capacidad)destino[0]='\0';return -1;
    }
  }
  va_end(args);t.terminar();return (int)t.total;
}
