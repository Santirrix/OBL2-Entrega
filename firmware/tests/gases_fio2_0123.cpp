#include "../firmware_base/gestion_gases.h"
#include "../firmware_base/alarmas_fio2.h"
#include "../firmware_base/calibracion_sensores.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>

// Deposito simple: la pendiente esperada se aplica solo a la linea ordenada
// en el tick anterior. Una descarga con vinsp abierta no es medida de gas.
struct Deposito {
  GestionGases gas;
  float p=.30f;
  unsigned tick=0,activa=0,resuelta=0,ultimaResolucion=0;
  Actuadores anterior{};
  Deposito(){gas.reiniciar(10);}
  void paso(float aire,float o2) {
    if(anterior.vinsp)p=.30f;
    else p+=(anterior.vaire ? SUBIDA_AIRE_BAR_TICK*aire : 0)+
            (anterior.vo2 ? SUBIDA_O2_BAR_TICK*o2 : 0);
    Actuadores a{};
    if(p>.75f)a.vinsp=1;
    else {a.vo2=1;}
    gas.paso(tick,std::lround(PRES_CERO_MV+p*4500),a);
    assert(!(a.vo2&&a.vaire));
    CambioGas c;
    if(gas.extraerCambio(c)) {
      if(c.activa)++activa;
      else {++resuelta;ultimaResolucion=tick;}
    }
    anterior=a;++tick;
  }
};

static void sondeo_recupera() {
  Deposito d;
  // La primera falla obliga a verificar tambien la linea inicialmente sin usar.
  while(d.tick<100)d.paso(1,1);
  while(d.tick<1000)d.paso(1,0);
  assert(d.gas.activa() && d.gas.estado(2)==GAS_BLOQUEADA && d.activa==1);
  const unsigned retorno=d.tick;
  while(d.tick<retorno+6000)d.paso(1,1);
  assert(!d.gas.activa() && d.gas.estado(1)==GAS_NORMAL && d.gas.estado(2)==GAS_NORMAL);
  assert(d.resuelta==1 && d.ultimaResolucion>=retorno+2 && d.ultimaResolucion-retorno<=6000);
  // Ambas bloqueadas: recuperar una no permite resolver la alarma global.
  Deposito b;
  while(b.tick<100)b.paso(1,1);
  while(b.tick<4000)b.paso(0,0);
  assert(b.gas.activa() && b.gas.estado(1)==GAS_BLOQUEADA && b.gas.estado(2)==GAS_BLOQUEADA);
  while(b.tick<10000)b.paso(1,0);
  assert(b.gas.activa() && b.resuelta==0);
  while(b.tick<16000)b.paso(1,1);
  assert(!b.gas.activa() && b.resuelta==1);
  b.gas.reiniciar(10);assert(!b.gas.activa() && b.gas.ultimoCambioTick()==0);
}

static void confirmacion_fresca() {
  Deposito d;
  while(d.tick<100)d.paso(1,1);
  while(d.tick<1000)d.paso(1,0);
  assert(d.gas.estado(2)==GAS_BLOQUEADA);
  while(!d.anterior.vo2)d.paso(1,0); // Primer sondeo periodico.
  d.p=.79f;d.paso(1,1); // Una medida buena, luego no hay margen para confirmar.
  assert(d.gas.estado(2)==GAS_BLOQUEADA);
  auto forzar=[&](float pres){
    Actuadores a{};d.gas.paso(d.tick++,std::lround(PRES_CERO_MV+pres*4500),a);return a;
  };
  for(unsigned n=0;n<3001;n++)forzar(.81f);
  assert(d.gas.estado(2)==GAS_BLOQUEADA);
  auto a=forzar(.70f);assert(a.vo2 && !a.vaire);
  a=forzar(.70f+SUBIDA_O2_BAR_TICK);
  assert(d.gas.estado(2)==GAS_BLOQUEADA); // No sumar la confirmacion de hace30s.
  forzar(.70f+2*SUBIDA_O2_BAR_TICK);assert(d.gas.estado(2)==GAS_NORMAL);
}

// 0.12.6: banco que mantiene la A anterior en CADA tick de cierre de VINSP (A atrasada por USB, como en
// placa el 27/11). Ese tick el reservorio sigue descargando hacia el paciente mientras el firmware cree
// haber abierto el relleno: la medida es negativa. No debe producir GAS_FALLA; una linea O2 realmente
// bloqueada si, antes de 60 s.
static unsigned ciclos_con_a_atrasada(unsigned ticks,unsigned bloqueoO2Desde,unsigned &tickActiva,
                                      unsigned bloqueoO2Hasta=~0u,unsigned *tickResuelta=nullptr) {
  GestionGases gas;gas.reiniciar(10);
  float p=.75f;Actuadores enviado{},aplicado{};unsigned activas=0,fase=0;tickActiva=0;
  for(unsigned tick=0;tick<ticks;tick++) {
    const float o2=tick>=bloqueoO2Desde && tick<bloqueoO2Hasta ? 0.0f : 1.0f;
    if(aplicado.vinsp)p-=.0045f; // ~20 mV por tick, como en los registros del banco
    p+=(aplicado.vaire ? SUBIDA_AIRE_BAR_TICK : 0)+(aplicado.vo2 ? SUBIDA_O2_BAR_TICK*o2 : 0);
    Actuadores a{};
    if(fase<20)a.vinsp=1;              // inspiracion de 200 ms
    else if(p<.75f)(fase&1 ? a.vaire : a.vo2)=1;  // relleno alternando lineas, como el mezclador
    fase=(fase+1)%300;
    gas.paso(tick,std::lround(PRES_CERO_MV+p*4500),a);
    const bool cierre=enviado.vinsp && !a.vinsp;
    enviado=a;
    if(!cierre)aplicado=a;             // en el cierre el banco aplica otra vez la A anterior
    CambioGas c;
    if(gas.extraerCambio(c)) {
      if(c.activa){if(!activas)tickActiva=tick;++activas;}
      else if(tickResuelta)*tickResuelta=tick;
    }
  }
  return activas;
}

static void a_atrasada_en_cierre() {
  unsigned t;
  assert(ciclos_con_a_atrasada(30000,~0u,t)==0);
  const unsigned bloqueo=10000;
  assert(ciclos_con_a_atrasada(16000,bloqueo,t)==1 && t>bloqueo && t-bloqueo<6000);
  // Restituida la linea, resuelve antes de 60 s aunque cada cierre siga con la A atrasada.
  unsigned resuelta=0;
  assert(ciclos_con_a_atrasada(30000,bloqueo,t,16000,&resuelta)==1 && resuelta>16000 && resuelta-16000<6000);
}

static void fio2_rearme() {
  AlarmasFio2 f;ResultadoFio2 r{};
  // Desvio genuino tras GAS: la ventana de estabilizacion tiene limite60s,
  // luego sigue la persistencia normal10s. No inhibir indefinidamente.
  for(unsigned k=0;k<8000;k++) {
    f.actualizar(k,40,true,50,k<500,10,r);
    if(k<7499)assert(!f.bajaActiva());
    if(k==7499)assert(f.bajaActiva() && r.cantidad==1);
  }
  for(unsigned k=8000;k<=8200;k++)f.actualizar(k,50,true,50,false,10,r);
  assert(!f.bajaActiva());
  // Tres segundos estables permiten rearmar antes del plazo maximo.
  f.reiniciar();
  for(unsigned k=0;k<1801;k++) {
    f.actualizar(k,k<=800 ? 50:60,true,50,k<500,10,r);
    assert(!f.altaActiva());
  }
  f.actualizar(1801,60,true,50,false,10,r);assert(f.altaActiva());
  // Una ya activa no se cancela por GAS; puede resolver bajo GAS con2s buenos.
  for(unsigned k=1802;k<1900;k++){f.actualizar(k,60,true,50,true,10,r);assert(f.altaActiva());}
  for(unsigned k=1900;k<2100;k++){f.actualizar(k,50,true,50,true,10,r);assert(f.altaActiva());}
  f.actualizar(2100,50,true,50,true,10,r);assert(!f.altaActiva());
  // Invalidos y duplicados no acreditan estabilidad.
  f.reiniciar();f.actualizar(0,50,true,50,true,10,r);
  for(unsigned k=1;k<300;k++)f.actualizar(k,50,true,50,false,10,r);
  f.actualizar(300,NAN,false,50,false,10,r);
  for(unsigned k=301;k<601;k++)f.actualizar(k,50,true,50,false,10,r);
  assert(!f.habilitada());
  f.actualizar(601,50,true,50,false,10,r);assert(f.habilitada());
  // El cambio de comparacion conserva NaN, infinitos y los limites estrictos.
  for(float invalido: {NAN,INFINITY,-INFINITY,2147483520.0f,-2147483520.0f}) {
    f.reiniciar();
    for(unsigned k=0;k<=300;k++)f.actualizar(k,50,true,50,false,10,r);
    for(unsigned k=301;k<1500;k++) {
      f.actualizar(k,invalido,true,50,false,10,r);
      assert(!f.altaActiva() && !f.bajaActiva() && !r.cantidad);
    }
  }
  // La rutina compacta conserva ceil(ms/dt), aun cuando dt no divide1000.
  f.reiniciar();
  for(unsigned k=0;k<177;k++){f.actualizar(k,50,true,50,false,17,r);assert(!f.habilitada());}
  f.actualizar(177,50,true,50,false,17,r);assert(f.habilitada());
  for(unsigned k=178;k<767;k++){f.actualizar(k,60,true,50,false,17,r);assert(!f.altaActiva());}
  f.actualizar(767,60,true,50,false,17,r);assert(f.altaActiva());
}

int main(){sondeo_recupera();confirmacion_fresca();a_atrasada_en_cierre();fio2_rearme();puts("OK: GAS sondeo fresco/2medidas/ambas lineas, A atrasada en cierre VINSP sin falsa alarma; FiO2 rearme3s/60s, alarma real10s, activas y recuperacion2s");}
