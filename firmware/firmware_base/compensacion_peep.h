#pragma once
#include <stdint.h>
// R6: cinco intervalos reales; no rellenar huecos con presiones falsas.
class CompensacionPeep {
 public:
  void reiniciar() { comenzar(false); }
  void comenzar(bool inhibir);
  bool paso(float p,float peep,bool fueraEntrega,bool continuo,bool permitir);
  bool usada() const { return compensada; }
  bool inhibida() const { return inhibicion; }
 private:
  float historial[5]{};
  uint8_t indice=0, n=0;
  bool habilitada=false, anterior=false, compensada=false, inhibicion=false;
};
