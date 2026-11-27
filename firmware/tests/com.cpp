#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "../firmware_base/enlace_procesamiento.h"
int main() {
  assert(crcProcesamiento((const uint8_t*)"123456789",9)==0x29b1);
  EnlaceProcesamiento a;
  EstadoProcesamiento e{7,0,{400,200,20,150,350,100},0};
  uint8_t s[28],h[11];bool activa;uint32_t demora;
  auto enviar=[&](uint32_t t){assert(a.iniciarEnvio(t,e));uint8_t n=0,b;while(a.siguienteByte(b))s[n++]=b;assert(n==28 && validarEstado(s));a.finalizarEnvio(t+14);codificarHeartbeat(h,s);};
  auto recibir=[&](uint32_t t){for(uint8_t b:h)a.recibir(b,t,e);};
  a.iniciar(0);a.actualizar(1499);assert(!a.activa());a.actualizar(1500);
  assert(a.activa() && a.extraerCambio(activa,demora) && activa && demora==1500);
  assert(!a.extraerCambio(activa,demora));
  enviar(1500);recibir(1520);assert(a.activa() && a.consecutivos()==1);
  enviar(2000);recibir(2020);assert(a.activa() && a.consecutivos()==2);
  enviar(2500);recibir(2520);assert(!a.activa() && a.consecutivos()==3 && a.sincronizado());
  assert(a.extraerCambio(activa,demora) && !activa && demora==0);
  recibir(2600);assert(a.ultimoHeartbeat()==2520); // replay no renueva plazo
  enviar(3000);h[10]^=1;recibir(3020);assert(a.ultimoHeartbeat()==2520);
  a.actualizar(4020);assert(a.activa());
  enviar(4500);h[7]^=1;uint16_t crc=crcProcesamiento(h,9);h[9]=(uint8_t)crc;h[10]=(uint8_t)(crc>>8);recibir(4520);
  assert(a.ultimoHeartbeat()==2520); // CRC valida, confirmacion de snapshot falsa
  enviar(5000);e.parametros[5]=50;recibir(5020);assert(a.ultimoHeartbeat()==5020 && !a.sincronizado() && a.consecutivos()==0 && a.activa());
  enviar(5500);recibir(5520);assert(a.consecutivos()==1);
  enviar(6500);recibir(6520);assert(a.consecutivos()==1); // separacion>750ms reinicia
  enviar(7000);recibir(7020);enviar(7500);recibir(7520);assert(!a.activa());
  a.iniciar(0xffffff00u);a.actualizar((uint32_t)(0xffffff00u+1499));assert(!a.activa());
  a.actualizar((uint32_t)(0xffffff00u+1500));assert(a.activa());
  a.iniciar(0);e.parametros[5]=100;enviar(0);
  for(uint8_t i=0;i<5;i++)a.recibir(h[i],20,e);
  for(uint8_t i=5;i<11;i++)a.recibir(h[i],41,e);
  assert(a.ultimoHeartbeat()==0); // incompleta expira a20ms
  a.iniciar(0);enviar(0);recibir(74);assert(a.ultimoHeartbeat()==0); // ventana RX60ms desde finTX14
  codificarEstado(s,1,e);assert(validarEstado(s));s[13]=0;s[14]=0;crc=crcProcesamiento(s,26);s[26]=(uint8_t)crc;s[27]=(uint8_t)(crc>>8);assert(!validarEstado(s));
  puts("OK: COM 1500ms/3HB, CRC, replay, resincronizacion, huecos, parciales, ventana RX y rollover");
}
