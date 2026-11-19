#include <assert.h>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
#include "../firmware_base/medicion_o2.h"
#include "../firmware_base/medicion_flujo.h"

static std::vector<std::string> separar(const std::string &linea) {
  std::stringstream archivo(linea);
  std::vector<std::string> campos;
  std::string campo;
  while (std::getline(archivo,campo,',')) campos.push_back(campo);
  return campos;
}

static std::vector<long> reproducir(const char *ruta, bool jeringa) {
  std::ifstream archivo(ruta);
  assert(archivo);
  std::string linea;
  std::getline(archivo,linea);
  const auto cabecera = separar(linea);
  auto columna = [&](const std::string &nombre) {
    const auto posicion = std::find(cabecera.begin(),cabecera.end(),nombre);
    assert(posicion != cabecera.end());
    return static_cast<size_t>(posicion-cabecera.begin());
  };
  const auto dp = columna("dp");
  const auto paw = columna("paw_mv");
  const auto uv = columna("o2_uv");
  std::vector<long> volumenes;
  reiniciarMedicionFlujo();
  unsigned tick = 0;
  float errorMaxO2 = 0;
  while (std::getline(archivo,linea)) {
    const auto c = separar(linea);
    assert(std::stoul(c[0]) == tick);
    const float presion = presionViaAereaCmH2O(std::stol(c[paw]));
    const float o2 = oxigenoCompensadoPct(std::stol(c[uv]),presion);
    if (jeringa) {
      actualizarMedicionFlujo(tick,std::stol(c[dp]),60,10,o2);
      if (tick%4==0) volumenes.push_back(std::lround(volumenIntegradoMl()));
    } else if ((tick>=4000 && tick<6000) || (tick>=13000 && tick<15000) ||
               (tick>=19000 && tick<21000)) {
      const float referencia = tick>=13000 && tick<15000 ? 100.0f : 20.95f;
      errorMaxO2 = std::max(errorMaxO2,std::fabs(o2-referencia));
    }
    ++tick;
  }
  assert(tick == (jeringa ? 7200u : 21000u));
  if (!jeringa) {
    assert(errorMaxO2 <= 3);
    std::cout << "O2 compensado: error maximo " << errorMaxO2 << " pp\n";
  }
  return volumenes;
}

int main(int argc,char **argv) {
  if (argc!=3) {
    std::cerr << "Uso: replay.exe jeringa.csv o2.csv\n";
    return 1;
  }
  const auto volumenes = reproducir(argv[1],true);
  double inicio = 2;
  double maximo = 0;
  for (double dur : {3.0,1.5,1.0}) {
    for (int rep=0;rep<3;++rep) {
      for (int sentido : {1,-1}) {
        const size_t antes=(std::lround(inicio*100)-1)/4;
        const size_t despues=std::lround((inicio+dur+.5)*100)/4;
        const double error=std::abs(sentido*(volumenes[despues]-volumenes[antes])-1000)/10.0;
        maximo=std::max(maximo,error);
        assert(error<=3);
        inicio+=dur+2;
      }
    }
  }
  std::cout << "Jeringa compensada: error maximo " << maximo << "%\n";
  reproducir(argv[2],false);
}
