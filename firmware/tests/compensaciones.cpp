#include <assert.h>
#include <cmath>
#include <iostream>
#include "../firmware_base/calibracion_sensores.h"
#include "../firmware_base/medicion_o2.h"
#include "../firmware_base/medicion_flujo.h"

int main() {
  for (float presion : {0.0f, 30.0f, 60.0f}) {
    const long mv = std::lround(PAW_CERO_MV + presion * 44.129925f);
    const float medida = presionViaAereaCmH2O(mv);
    assert(std::fabs(medida-presion) < .012f);
    const float factor = 1 + presion * 98.0665f / 101325;
    for (float referencia : {20.95f, 60.0f, 100.0f}) {
      const long uv = std::lround((referencia * factor - O2_OFFSET) / O2_GANANCIA);
      assert(std::fabs(oxigenoCompensadoPct(uv, medida) - referencia) < .01f);
    }
  }
  assert(std::isnan(oxigenoCompensadoPct(9222, -2000)));
  assert(std::fabs(densidadRelativaMezcla(20.95f)-1) < .000001f);
  assert(std::fabs(densidadRelativaMezcla(100)-(.031999f/.028965f)) < .000001f);

  for (float oxigeno : {20.95f, 60.0f, 100.0f}) {
    for (float objetivo : {-50.0f, 50.0f}) {
      const float dp = FLUJO_A * objetivo +
          FLUJO_B * densidadRelativaMezcla(oxigeno) * objetivo * std::fabs(objetivo);
      const long cuentas = std::lround((dp + DP_CERO_PA) * 60);
      reiniciarMedicionFlujo();
      for (unsigned tick = 0; tick <= 100; ++tick) {
        actualizarMedicionFlujo(tick, cuentas, 60, 10, oxigeno);
      }
      assert(std::fabs(flujoLmin()-objetivo) < .02f);
      assert(std::fabs(volumenIntegradoMl() - objetivo*1000/60) < .4f);
    }
  }
  std::cout << "OK: presion O2 a 0/30/60 cmH2O y flujo bidireccional con 20.95/60/100% O2\n";
}
