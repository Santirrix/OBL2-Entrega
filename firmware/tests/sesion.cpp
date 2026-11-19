#include "Arduino.h"

#include <assert.h>
#include "SoftwareSerial.h"
#include "../firmware_base/configuracion.h"

#include "../firmware_base/firmware_base.ino"

PuertoSimulado Serial;
std::vector<uint8_t> bytesSoftware;
unsigned long baudiosSoftware = 0;
bool recepcionSoftware = false;

bool watchdogCausa = false;

unsigned alimentaciones = 0;

bool supervisionIniciada = false;

void iniciarSupervision() { supervisionIniciada = true; }

void alimentarWatchdog() { ++alimentaciones; }

bool reinicioPorWatchdog() { return watchdogCausa; }

unsigned long reloj = 0;

unsigned long millis() { return reloj; }

unsigned long micros() { return 123; }

// Produce tramas de prueba aunque falten campos, con checksum vÃ¡lido.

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

int main(int argc, char **) {

  setup();

  assert(Serial.baudios == 250000);

  assert(supervisionIniciada);
  assert(baudiosSoftware == (ENSAYO_UART_SOFTWARE ? 38400 : 0));
  assert(!recepcionSoftware);

  if (argc > 1) {

    watchdogCausa = true;

    assert(recibir(trama("K,1,10,60")) == trama("P,0,400,200,20,150,350,100"));

    assert(recibir(trama("S,1,0,100,200,300,1")) ==

           trama("A,1,0,0,0,0,1") + trama("E,1,WATCHDOG,reinicio watchdog"));

    assert(recibir(trama("S,2,0,100,200,300,1")) == trama("A,2,0,0,0,0,1"));

    assert(alimentaciones == 3);

    puts("OK: evento watchdog y buzzer persistente (causa simulada)");

    return 0;

  }

  assert(recibir(trama("S,0,-25,100,200,300,1")).empty());

  reloj = 500;

  assert(recibir("") == trama(std::string("H,1,GRUPO-A-C-O,") + FIRMWARE));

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

         trama("A,4,0,0,0,0,0") + trama("T,4,0,0,0,E") +

         trama("E,4,REINICIO,inicio firmware"));

  assert(recibir(trama("X,4") + trama("S,5,0,100,200,300,1")) ==

         trama("A,5,0,0,0,0,0") + trama("E,5,TRAMA_INVALIDA,cantidad=8"));

  assert(recibir(trama("X,5,FIN") + s).empty());

  assert(!conectado && dt_ms == 0 && escala_dp == 0);

  reloj = 1000;

  assert(recibir("") == trama(std::string("H,1,GRUPO-A-C-O,") + FIRMWARE));

  assert(recibir(trama("K,1,20,42")) == trama("P,0,400,200,20,150,350,100"));

  assert(dt_ms == 20 && escala_dp == 42);

  // CRLF y recepciÃ³n fragmentada funcionan tambiÃ©n al enlazar mÃ³dulos separados.

  auto crlf = trama("S,8,0,100,200,300,1");

  crlf.insert(crlf.size() - 1, "\r");

  assert(recibir(crlf.substr(0, 10)).empty());

  assert(recibir(crlf.substr(10)) ==

         trama("A,8,0,0,0,0,0") + trama("T,8,0,0,0,E"));

  assert(recibir(trama("S,100,0,100,200,300,1")) ==

         trama("A,100,0,0,0,0,0") + trama("T,100,0,0,0,E") +

         trama("D,100,ram=-1 control_us=0"));

  for (unsigned long tick = 1; tick < 30000; ++tick) {

    const auto numero = std::to_string(tick);

    std::string esperada = trama("A," + numero + ",0,0,0,0,0");

    if (tick % 4 == 0) esperada += trama("T," + numero + ",0,0,0,E");

    if (tick % 100 == 0) esperada += trama("D," + numero + ",ram=-1 control_us=0");

    const size_t bytesAntes = bytesSoftware.size();
    const auto salida = recibir(trama("S," + numero + ",0,100,200,300,1"));

    assert(salida == esperada);
    if (ENSAYO_UART_SOFTWARE) {
      assert(bytesSoftware.size() == bytesAntes + 4);
      assert(bytesSoftware[bytesAntes] == 0xa5);
      assert(bytesSoftware[bytesAntes + 1] == (tick & 255));
      assert(bytesSoftware[bytesAntes + 2] == ((tick >> 8) & 255));
      assert(bytesSoftware[bytesAntes + 3] == (0xa5 ^ (tick & 255) ^ ((tick >> 8) & 255)));
    } else {
      assert(bytesSoftware.empty());
    }

    assert(salida.size() <= 250);

    size_t inicio = 0;

    while (inicio < salida.size()) {

      const size_t fin = salida.find('\n', inicio);

      assert(fin != std::string::npos && fin - inicio <= 64);

      inicio = fin + 1;

    }

  }

  puts("OK: parser, sesion y 30000 ticks; carga UART verificada");

}
