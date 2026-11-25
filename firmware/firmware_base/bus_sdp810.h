#pragma once
#include <stdint.h>
// Maestro TWI dedicado. Interrupciones globales habilitadas durante las esperas.
// Un solo plazo de1500us para la transaccion COMPLETA, incluido STOP.
template<class H> class BusSdp810 {
 public:
  explicit BusSdp810(H &h):hw(h){}
  void iniciar(){hw.iniciar();}
  uint16_t ultimoError()const{return error;}
  bool comando(){
    error=0;inicio=hw.micros();bool ok=direccion(0x4a,0x18);
    if(ok){hw.dato(0x36);ok=paso(0,0x28);}
    if(ok){hw.dato(0x15);ok=paso(0,0x28);}
    return terminar(ok);
  }
  bool leer(uint8_t *b){
    error=0;inicio=hw.micros();bool ok=direccion(0x4b,0x40);
    for(uint8_t i=0;ok && i<9;i++){
      const bool ack=i<8;ok=paso(ack ? 0x40:0,ack ? 0x50:0x58);
      if(ok)b[i]=hw.dato();
    }
    return terminar(ok);
  }
 private:
  H &hw;uint32_t inicio=0;uint16_t error=0;
  bool vencido(){return (uint32_t)(hw.micros()-inicio)>=1500;}
  bool paso(uint8_t bits,uint8_t esperado){
    hw.control(0x84|bits); // TWINT|TWEN, sin TWIE.
    while(!(hw.control()&0x80))if(vencido()){error=((uint16_t)esperado<<8)|0xff;return false;}
    const uint8_t actual=hw.estado();
    if(vencido()){error=((uint16_t)esperado<<8)|0xfe;return false;}
    // Tanto START como START repetido permiten enviar SLA+R/W.
    if(actual==esperado || (esperado==0x08 && actual==0x10))return true;
    error=((uint16_t)esperado<<8)|actual;return false;
  }
  bool direccion(uint8_t sla,uint8_t ack){
    if(!paso(0x20,0x08))return false;
    hw.dato(sla);return paso(0,ack);
  }
  bool terminar(bool ok){
    hw.control(0x94); // STOP en todos los caminos, incluso NACK/estado inesperado.
    while(hw.control()&0x10){if(vencido()){if(!error)error=0xe0ff;ok=false;break;}}
    if(!ok)hw.iniciar(); // Reset de TWI; sin reutilizar bytes de una lectura parcial.
    return ok;
  }
};

#if defined(__AVR__)
#include <Arduino.h>
#include <avr/io.h>
struct RegistrosTwiUno {
  void iniciar(){TWCR=0;TWSR&=(uint8_t)~(_BV(TWPS0)|_BV(TWPS1));TWBR=(F_CPU/400000UL-16)/2;TWCR=_BV(TWEN);}
  uint32_t micros(){return ::micros();}
  void control(uint8_t x){TWCR=x;}
  uint8_t control(){return TWCR;}
  uint8_t estado(){return TWSR&0xf8;}
  void dato(uint8_t x){TWDR=x;}
  uint8_t dato(){return TWDR;}
};
#endif
