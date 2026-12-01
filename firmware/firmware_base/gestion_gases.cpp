#include "optimizacion_tamano.h"
#include "gestion_gases.h"
#include "calibracion_sensores.h"
#include <math.h>
void GestionGases::reiniciar(long dt) {
 pasoMs=dt;anteriorTick=0;anteriorPres=0;anterior=Actuadores{};
 hayAnterior=encendida=hayCambio=false;desencadenante=0;cambio.tick=0;
#if GASES_DIAGNOSTICO
 hayDiagnostico=false;sondeo=demora=0;
#endif
 for(uint8_t i=0;i<2;i++){estados[i]=GAS_SIN_VERIFICAR;candidatos[i]=cuentas[i]=0;usados[i]=0;
#if GASES_DIAGNOSTICO
 ratios[i]=-1;
#endif
hayPendiente[i]=false;pendienteFiltrada[i]=0;}
}
bool GestionGases::extraerCambio(CambioGas &c){if(!hayCambio)return false;c=cambio;hayCambio=false;return true;}
bool GestionGases::extraerDiagnostico(DiagnosticoGas &d){
#if GASES_DIAGNOSTICO
 if(!hayDiagnostico)return false;
 d=diagnostico;hayDiagnostico=false;return true;
#else
 (void)d;return false;
#endif
}
void __attribute__((noinline)) GestionGases::paso(uint32_t tick,long pres,Actuadores &a) {
 if(pasoMs<=0 || (hayAnterior && tick<=anteriorTick))return;

#if GASES_DIAGNOSTICO
 bool informar=false;
#define INFORMAR_GAS() informar=true
#else
#define INFORMAR_GAS() ((void)0)
#endif
 const bool valida=pres>0 && pres<4900;
 const bool continua=hayAnterior && tick-anteriorTick==1;
 if(hayAnterior && (!continua || !valida || anteriorPres<=0 || anteriorPres>=4900)) {
  cuentas[0]=cuentas[1]=0;hayPendiente[0]=hayPendiente[1]=false;
 }
 // Una pendiente negativa NO se descarta: con el regulador caido el gas vuelve del reservorio a la
 // linea y la presion baja (caida_aire:0 del banco). Es la evidencia de la falla.
 if(continua && valida && anteriorPres>0 && anteriorPres<4900 && !anterior.vinsp &&
    (bool(anterior.vaire)!=bool(anterior.vo2))) {
  const uint8_t i=anterior.vo2 ? 1 : 0;
  const float p0=(anteriorPres-PRES_CERO_MV)/4500.0f;
  const float p1=(pres-PRES_CERO_MV)/4500.0f;
  const float ref=(i ? SUBIDA_O2_BAR_TICK : SUBIDA_AIRE_BAR_TICK)*pasoMs/10.0f;
  // Excluir alivio y una apertura fuera del margen admitido de relleno.
  if(p0<.8f && p1<.85f && isfinite(ref) && ref>0) {
   const float medida=(pres-anteriorPres)/4500.0f/ref;
   // Filtrar la pendiente POR LINEA, no la presion absoluta. No mezclar
   // descarga inspiratoria ni aperturas de la otra linea en el estimador.
   if(!hayPendiente[i]){pendienteFiltrada[i]=medida;hayPendiente[i]=true;cuentas[i]=0;}
   else pendienteFiltrada[i]+=.5f*(medida-pendienteFiltrada[i]);
   const float ratio=pendienteFiltrada[i];
#if GASES_DIAGNOSTICO
   ratios[i]=(int)lroundf(fmaxf(-1.0f,fminf(2.0f,ratio))*1000);
#endif
   // Falla solo si tambien la medida cruda de ESTE tick es baja. Si una A llega tarde el banco mantiene
   // la anterior (VINSP abierta un tick mas): el reservorio baja y esa unica muestra hunde el filtro, que
   // la siguiente muestra normal no alcanza a levantar (GAS_FALLA espuria en placa, 27/11). Una linea
   // degradada o bloqueada da muestras crudas bajas seguidas, asi que su deteccion no cambia.
   const float cruda=fmaxf(ratio,medida);
   uint8_t destino=0;
   if(cruda<.30f)destino=GAS_BLOQUEADA;
   else if(cruda<.70f)destino=GAS_DEGRADADA;
   else if(ratio>=.90f)destino=GAS_NORMAL;
   if(!destino || destino==estados[i])cuentas[i]=0;
   else {
    if(cuentas[i] && candidatos[i]==destino)++cuentas[i];
    else {candidatos[i]=destino;cuentas[i]=1;}
    if(cuentas[i]>=2) {
     estados[i]=(EstadoGas)destino;cuentas[i]=0;INFORMAR_GAS();
     if(!encendida && (destino==GAS_DEGRADADA || destino==GAS_BLOQUEADA)) {
      encendida=true;desencadenante=i+1;cambio={tick,true,desencadenante};hayCambio=true;
     }
    }
   }
  } else cuentas[i]=0;
 }
 if(encendida && estados[0]==GAS_NORMAL && estados[1]==GAS_NORMAL) {
  encendida=false;cambio={tick,false,desencadenante};hayCambio=true;INFORMAR_GAS();
 }
 const float p=(pres-PRES_CERO_MV)/4500.0f;
 const bool permitido=valida && p<.8f && !a.vinsp;
 const uint32_t espera=(30000UL+(uint32_t)pasoMs-1)/(uint32_t)pasoMs;
 uint8_t pendientes=0;
 for(uint8_t i=0;i<2;i++)if(cuentas[i] || tick-usados[i]>=espera ||
     (encendida && estados[i]==GAS_SIN_VERIFICAR))pendientes|=(1u<<i);

#if GASES_DIAGNOSTICO
 uint8_t nuevoSondeo=0;
#endif
 if(permitido && pendientes) {
  uint8_t i;
  // Confirmar el primer indicio antes de empezar otro sondeo.
  if(cuentas[0])i=0;else if(cuentas[1])i=1;
  else if((pendientes&3)==3)i=(tick-usados[0]>=tick-usados[1]) ? 0 : 1;
  else i=(pendientes&1) ? 0 : 1;
  // Un sondeo nuevo no debe heredar la pendiente de la falla de hace30s.
  // La primera medida fresca arma la confirmacion; siguen siendo necesarias2.
  // 0.12.8: tambien con la linea NORMAL. Con FiO2 100 % el aire solo se usa en sondeos de un tick y la
  // pendiente vieja (~1,0) diluia la nueva: a 1,2 bar la medida cruda era 0,60 y la filtrada 0,79.
  if(tick-usados[i]>=espera)hayPendiente[i]=false;
  a.vaire=i==0;a.vo2=i==1;
#if GASES_DIAGNOSTICO
 nuevoSondeo=1u<<i;
#endif
 } else {
  // Una bloqueada solo se abre por el camino de sondeo.
  if(a.vo2 && estados[1]==GAS_BLOQUEADA) {a.vo2=0;a.vaire=estados[0]!=GAS_BLOQUEADA;}
  if(a.vaire && estados[0]==GAS_BLOQUEADA) {a.vaire=0;a.vo2=estados[1]!=GAS_BLOQUEADA;}
 }
 if(!valida || p>=.8f)a.vo2=a.vaire=0;
 if(a.vo2 && a.vaire)a.vo2=a.vaire=0;
#if GASES_DIAGNOSTICO
 const uint8_t nuevaDemora=permitido ? 0 : pendientes;
 if(nuevoSondeo!=sondeo || nuevaDemora!=demora)INFORMAR_GAS();
 sondeo=nuevoSondeo;demora=nuevaDemora;
#endif
 if(a.vaire)usados[0]=tick;
 if(a.vo2)usados[1]=tick;
#if GASES_DIAGNOSTICO
 if(informar) {
  diagnostico={tick,(uint8_t)estados[0],(uint8_t)estados[1],sondeo,demora,ratios[0],ratios[1]};hayDiagnostico=true;
 }
#endif
 anterior=a;anteriorPres=pres;anteriorTick=tick;hayAnterior=true;
}
