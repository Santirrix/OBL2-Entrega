#pragma once
#include <stdint.h>
struct CambioPawBaja { uint32_t tick; bool activa; long valor, limite; };
class AlarmaPawBaja {
 public:
  void reiniciar();
  void comenzar(int peep);
  bool muestra(uint32_t tick,float p,bool cerrada,CambioPawBaja &c,bool continua=true);
  bool terminar(uint32_t tick,float pico,bool compensada,bool valido,CambioPawBaja &c);
  bool activa() const { return encendida; }
  bool falloAnterior() const { return falloPrevio || fallo; }
  int referencia() const { return ref; }
 private:
  bool cambiar(uint32_t tick,bool estado,float valor,CambioPawBaja &c);
  bool encendida=false, fallo=false, falloPrevio=false;
  uint8_t bajas=0, bajasContinuas=0, buenas=0, compensadas=0, transicion=0;
  int anterior=0, ref=0;
};
