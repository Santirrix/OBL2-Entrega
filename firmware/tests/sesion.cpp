#include "Arduino.h"
#include <assert.h>
#include "../firmware_base/firmware_base.ino"

PuertoSimulado Serial;
unsigned long reloj = 0;
unsigned long millis() { return reloj; }

// Produce tramas de prueba aunque falten campos, con checksum válido.
std::string trama(const std::string &cuerpo) {
  unsigned xorBytes = 0;
  for (unsigned char c : cuerpo) xorBytes ^= c;
  char sufijo[5];
  snprintf(sufijo, sizeof sufijo, "*%02X\n", xorBytes);
  return "$" + cuerpo + sufijo;
}

std::string recibir(const std::string &bytes) {
  Serial.entrada = bytes;
  Serial.posicion = 0;
  Serial.salida.clear();
  loop();
  return Serial.salida;
}

int main() {
  setup();
  assert(Serial.baudios == 250000);
  assert(recibir(trama("S,0,-25,100,200,300,1")).empty());
  reloj = 500;
  assert(recibir("") == trama("H,1,GRUPO-A-C-O,0.1"));
  assert(recibir(trama("K,1,10") + trama("K,2,10,60")).empty());
  assert(!conectado && dt_ms == 0 && escala_dp == 0);

  const auto k = trama("K,1,10,60");
  assert(recibir(k.substr(0, 5)).empty());
  assert(recibir(k.substr(5)) == trama("P,0,400,200,20,150,350,100"));
  assert(conectado && dt_ms == 10 && escala_dp == 60);
  assert(recibir(trama("K,1,20,70")).empty());
  assert(dt_ms == 10 && escala_dp == 60);

  assert(recibir(trama("S,4,-25,100,200,300")).empty());
  assert(recibir(trama("S,4,-25,,200,300,1")).empty());
  assert(recibir(trama("S,4,-25,100,200,300,1,0")).empty());
  assert(recibir(trama("S,4,-2147483649,100,200,300,1")).empty());
  assert(recibir("$S,4,-25,100,200,300,1*GG\n").empty());
  const auto s = trama("S,4,-25,100,200,300,1");
  assert(recibir(std::string(65, 'a') + s + s) ==
         trama("A,4,0,0,0,0,0") + trama("T,4,0,0,0,E"));
  assert(recibir(trama("X,4") + trama("S,5,0,100,200,300,1")) ==
         trama("A,5,0,0,0,0,0"));
  assert(recibir(trama("X,5,FIN") + s).empty());
  assert(!conectado && dt_ms == 0 && escala_dp == 0);
  reloj = 1000;
  assert(recibir("") == trama("H,1,GRUPO-A-C-O,0.1"));
  assert(recibir(trama("K,1,20,42")) == trama("P,0,400,200,20,150,350,100"));
  assert(dt_ms == 20 && escala_dp == 42);
}
