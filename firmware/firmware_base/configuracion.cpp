#include "optimizacion_tamano.h"
#include "configuracion.h"

// Valores por defecto del diseno (Cuadro de parametros del informe, RMVS001 Apendice B):
// 400 mL, 20 rpm, 1:2, PEEP 15, Plim 35, FiO2 100. Para otro perfil de ensayo, cambiarlos aca
// y volver a estos al terminar.
int vt_ml    = 400;    // volumen corriente (mL)

int fr_x10   = 200;    // frecuencia (rpm x 10)

int ie_x10   = 20;     // relación I:E, parte espiratoria x 10 (20 = 1:2,0)

int peep_x10 = 150;    // PEEP (cmH2O x 10)

int plim_x10 = 350;    // límite de presión (cmH2O x 10)

int fio2_pct = 100;    // FiO2 (%)


static uint32_t revision = 0;

bool configurarParametros(int vt, int fr, int ie, int peep, int plim, int fio2) {
  if (vt < 100 || vt > 600 || (uint16_t)vt % 10 ||
      fr < 60 || fr > 300 || (uint16_t)fr % 10 ||
      ie < 10 || ie > 30 || (uint16_t)ie % 5 ||
      peep < 50 || peep > 200 || (uint16_t)peep % 10 ||
      plim < 150 || plim > 700 || (uint16_t)plim % 10 ||
      fio2 < 21 || fio2 > 100) return false;
  if (vt == vt_ml && fr == fr_x10 && ie == ie_x10 &&
      peep == peep_x10 && plim == plim_x10 && fio2 == fio2_pct) return true;
  vt_ml = vt;
  fr_x10 = fr;
  ie_x10 = ie;
  peep_x10 = peep;
  plim_x10 = plim;
  fio2_pct = fio2;
  ++revision;
  return true;
}

uint32_t revisionParametros() { return revision; }
