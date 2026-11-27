#include <assert.h>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
#include "../firmware_base/medicion_flujo.h"

static std::vector<std::string> separar(const std::string &linea) {
  std::vector<std::string> campos;
  std::stringstream entrada(linea);
  std::string campo;
  while (std::getline(entrada, campo, ',')) campos.push_back(campo);
  return campos;
}

int main(int argc, char **argv) {
  if (argc != 2) {
    std::cerr << "Uso: prueba_flujo.exe muestras_jeringa.csv\n";
    return 1;
  }
  std::ifstream entrada(argv[1]);
  assert(entrada);
  std::string linea;
  std::getline(entrada, linea);
  const auto cabecera = separar(linea);
  const auto posicion = std::find(cabecera.begin(), cabecera.end(), "dp");
  assert(posicion != cabecera.end());
  const size_t columna = posicion - cabecera.begin();
  std::vector<float> volumen;
  reiniciarMedicionFlujo();
  while (std::getline(entrada, linea)) {
    const auto campos = separar(linea);
    assert(campos.size() > columna);
    const auto tick = std::stoul(campos[0]);
    assert(tick == volumen.size());
    actualizarMedicionFlujo(tick, std::stol(campos[columna]), 60, 10);
    volumen.push_back(volumenIntegradoMl());
  }
  assert(volumen.size() == 7200);
  double inicio = 2;
  double maximoError = 0;
  for (double duracion : {3.0, 1.5, 1.0}) {
    for (int rep = 0; rep < 3; ++rep) {
      for (int sentido : {1, -1}) {
        const size_t antes = std::lround(inicio * 100) - 1;
        const size_t despues = std::lround((inicio + duracion + 0.5) * 100);
        const double ml = volumen[despues] - volumen[antes];
        const double error = std::abs(sentido * ml - 1000) / 10;
        maximoError = std::max(maximoError, error);
        assert(error <= 3);
        inicio += duracion + 2;
      }
    }
  }
  reiniciarMedicionFlujo();
  assert(volumenIntegradoMl() == 0);
  actualizarMedicionFlujo(0, 6000, 60, 10);
  assert(flujoLmin() > 0 && volumenIntegradoMl() == 0);
  actualizarMedicionFlujo(1, -6000, 60, 10);
  assert(flujoLmin() < 0);
  const float anterior = volumenIntegradoMl();
  actualizarMedicionFlujo(1, -6000, 60, 10);
  assert(volumenIntegradoMl() == anterior);
  std::cout << "OK: 7200 lecturas; 18 emboladas dentro de +/-3%; error maximo "
            << maximoError << "%\n";
}
