#include "optimizacion_tamano.h"
#include "compensacion_peep.h"
void CompensacionPeep::comenzar(bool inhibir) {
  habilitada=anterior=compensada=false;inhibicion=inhibir;
  indice=n=0;
}
bool CompensacionPeep::paso(float p,float peep,bool fueraEntrega,bool continuo,bool permitir) {
  if(!continuo){n=indice=0;habilitada=anterior=false;}
  const bool cae=n==5 && historial[indice]-p>.5f;
  historial[indice]=p;if(++indice==5)indice=0;if(n<5)++n;
  const bool esperar=anterior;anterior=false;
  if(!fueraEntrega || inhibicion || !continuo)return false;
  if(p<peep-2 && cae)habilitada=true;
  if(esperar || !habilitada || !permitir || p>=peep-1)return false;
  anterior=compensada=true;return true;
}
