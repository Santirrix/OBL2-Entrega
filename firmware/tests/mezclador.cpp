#include <assert.h>
#include <cstring>
#include <iostream>
#include "../firmware_base/calibracion_mezclador.h"

int main(int argc, char **) {
  reiniciarCalibracionMezclador();
  if (argc > 1) {
    unsigned long tick;
    long pres;
    while (std::cin >> tick >> pres) {
      Actuadores a;
      pasoCalibracionMezclador(tick, pres, a);
      std::cout << unsigned(a.vo2) << " " << unsigned(a.vaire) << " "
                << unsigned(a.vinsp) << " " << estadoCalibracionMezclador() << std::endl;
    }
    return 0;
  }
  float presBar = 0;
  unsigned aberturas = 0;
  bool abierto = false;
  for (unsigned long tick = 0; tick < 1500; ++tick) {
    Actuadores a;
    pasoCalibracionMezclador(tick, 175 + long(presBar * 4500), a);
    assert(!(a.vo2 && a.vaire));
    assert(a.vinsp == 0 && a.piloto == 0);
    const bool nueva = a.vo2 || a.vaire;
    if (nueva && !abierto) ++aberturas;
    abierto = nueva;
    presBar += a.vaire * .012665625f + a.vo2 * .012057675f;
  }
  assert(aberturas == 7); // Llenado inicial y seis pulsos.
  assert(pulsosCalibracionMezclador() == 6);
  assert(std::strcmp(estadoCalibracionMezclador(), "FIN") == 0);
  assert(presBar < .8f);
  reiniciarCalibracionMezclador();
  Actuadores a;
  pasoCalibracionMezclador(0, 175, a);
  pasoCalibracionMezclador(2, 175, a);
  assert(std::strcmp(estadoCalibracionMezclador(), "ERROR") == 0);
  assert(a.vo2 == 0 && a.vaire == 0);
  reiniciarCalibracionMezclador();
  for (unsigned long tick = 0; tick < 200; ++tick) pasoCalibracionMezclador(tick, 175, a);
  pasoCalibracionMezclador(200, 4900, a);
  assert(std::strcmp(estadoCalibracionMezclador(), "ERROR") == 0);
  assert(a.vo2 == 0 && a.vaire == 0);
  std::cout << "OK: seis pulsos separados, fin cerrado, salto de tick y limite de presion\n";
}
