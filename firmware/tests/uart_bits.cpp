#include <assert.h>
#include <stdio.h>
#include "../firmware_base/uart_bits.h"
int main(){
  for(unsigned dato=0;dato<256;dato++) {
    RxUartBits rx;TxUartBits tx;tx.iniciar((uint8_t)dato);rx.iniciar();
    assert(rx.ocupada() && rx.muestra(false)==-1);
    for(unsigned i=0;i<8;i++){int b=tx.siguiente();assert(b==(int)((dato>>i)&1));assert(rx.muestra(b!=0)==-1);}
    assert(tx.siguiente()==1);assert(rx.muestra(true)==(int)dato);assert(!rx.ocupada() && tx.siguiente()==-1);
    rx.iniciar();assert(rx.muestra(true)==-1 && !rx.ocupada()); // pulso de inicio falso
    rx.iniciar();rx.muestra(false);for(unsigned i=0;i<8;i++)rx.muestra((dato>>i)&1);
    assert(rx.muestra(false)==-1 && !rx.ocupada()); // stop invalido
  }
  puts("OK: UART8N1, 256 bytes, TX/RX, start falso y stop invalido");
}
