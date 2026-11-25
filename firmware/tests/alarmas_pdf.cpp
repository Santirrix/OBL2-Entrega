#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <initializer_list>
#include "../firmware_base/alarma_peep_baja.h"
#include "../firmware_base/alarma_apnea.h"
#include "../firmware_base/alarma_vt_alto.h"
#include "../firmware_base/alarmas_fio2.h"

static ResumenRespiracion ciclo(unsigned tick,float p=15,float vti=400,float vte=400) {
  ResumenRespiracion r{};r.tick=tick;r.peep=p;r.vti=vti;r.vte=vte;
  r.cicloContinuo=r.vtiValido=r.vteValido=true;return r;
}
int main() {
  AlarmaPeepBaja peep;CambioPeepBaja cp{};
  assert(!peep.actualizar(ciclo(299,2),50,false,cp)); // igualdad no es baja
  assert(!peep.actualizar(ciclo(599,1.9f),50,false,cp));
  assert(peep.actualizar(ciclo(899,1.9f),50,false,cp) && cp.activa && cp.limite==20);
  assert(!peep.actualizar(ciclo(1199,2),50,true,cp));
  assert(peep.actualizar(ciclo(1499,2),50,true,cp) && !cp.activa); // activa resuelve aun inhibida
  peep.reiniciar();
  assert(!peep.actualizar(ciclo(299,11),150,true,cp));
  assert(!peep.actualizar(ciclo(599,11),150,false,cp));
  peep.inhibirActivacion();
  assert(!peep.actualizar(ciclo(899,11),150,false,cp));
  assert(!peep.actualizar(ciclo(899,11),150,false,cp));
  auto invalido=ciclo(1199,11);invalido.cicloContinuo=false;
  assert(!peep.actualizar(invalido,150,false,cp));
  assert(!peep.actualizar(ciclo(1499,11),150,false,cp));
  assert(peep.actualizar(ciclo(1799,11),150,false,cp));
  // Un cambio de consigna no inventa resolucion: dos ciclos sin condicion.
  assert(!peep.actualizar(ciclo(2099,15),100,false,cp));
  assert(peep.actualizar(ciclo(2399,15),100,false,cp) && !cp.activa);

  AlarmaApnea apnea;CambioApnea ca{};
  assert(!apnea.actualizar(ciclo(299,15,50),false,ca));
  assert(!apnea.actualizar(ciclo(599,15,49),false,ca));
  assert(apnea.actualizar(ciclo(899,15,0),false,ca) && ca.activa && ca.limite==50);
  assert(!apnea.actualizar(ciclo(1199,15,0),true,ca) && apnea.activa());
  assert(!apnea.actualizar(ciclo(1499,15,50),true,ca));
  assert(apnea.actualizar(ciclo(1799,15,50),true,ca) && !ca.activa);
  apnea.reiniciar();
  for(unsigned k=299;k<1500;k+=300)assert(!apnea.actualizar(ciclo(k,15,0),true,ca));
  assert(!apnea.actualizar(ciclo(1799,15,0),false,ca));
  auto mal=ciclo(2099,15,0);mal.vtiValido=false;
  assert(!apnea.actualizar(mal,false,ca));
  assert(!apnea.actualizar(ciclo(2399,15,0),false,ca));
  assert(!apnea.actualizar(ciclo(2399,15,0),false,ca));
  assert(apnea.actualizar(ciclo(2699,15,0),false,ca));
  assert(!apnea.actualizar(ciclo(2999,15,NAN),false,ca) && apnea.activa());
  apnea.reiniciar();
  assert(!apnea.actualizar(ciclo(3299,15,-.5f),false,ca));
  assert(apnea.actualizar(ciclo(3599,15,-.5f),false,ca)); // deriva de cero no oculta falta de entrega

  AlarmaVtAlto vt;CambioVtAlto cv{};
  for(unsigned k=299;k<1500;k+=300)assert(!vt.actualizar(ciclo(k),400,cv));
  assert(!vt.actualizar(ciclo(1799,15,400,600),400,cv,true));
  assert(!vt.actualizar(ciclo(2099,15,400,600),400,cv));
  vt.inhibirActivacion();
  assert(!vt.actualizar(ciclo(2399,15,400,600),400,cv));
  assert(vt.actualizar(ciclo(2699,15,400,600),400,cv) && cv.activa);
  assert(!vt.actualizar(ciclo(2999,15,400,600),400,cv,true) && vt.activa());
  assert(!vt.actualizar(ciclo(3299),400,cv,true));
  assert(vt.actualizar(ciclo(3599),400,cv,true) && !cv.activa);

  for(bool alta: {true,false}) {
    AlarmasFio2 fio;ResultadoFio2 r{};
    for(unsigned k=0;k<=300;k++)fio.actualizar(k,50,true,50,false,10,r);
    const float desvio=alta ? 60:40;
    for(unsigned k=301;k<1301;k++){fio.actualizar(k,desvio,true,50,false,10,r);assert(!r.cantidad);}
    fio.actualizar(1301,desvio,true,50,false,10,r);assert(r.cantidad==1 && r.cambios[0].activa);
    for(unsigned k=1302;k<1600;k++){fio.actualizar(k,desvio,true,50,true,10,r);assert(!r.cantidad);}
    fio.actualizar(1600,NAN,false,50,true,10,r);assert(!r.cantidad);
    assert(alta ? fio.altaActiva():fio.bajaActiva());
    for(unsigned k=1601;k<1801;k++){fio.actualizar(k,50,true,50,true,10,r);assert(!r.cantidad);}
    fio.actualizar(1801,50,true,50,true,10,r);assert(r.cantidad==1 && !r.cambios[0].activa && !r.suprimioActiva);
    fio.reiniciar();for(unsigned k=0;k<=300;k++)fio.actualizar(k,50,true,50,false,10,r);
    for(unsigned k=301;k<2000;k++){fio.actualizar(k,desvio,true,50,true,10,r);assert(!r.cantidad);}
    for(unsigned k=2000;k<3000;k++){fio.actualizar(k,desvio,true,50,false,10,r);assert(!r.cantidad);}
    fio.actualizar(3000,desvio,true,50,false,10,r);assert(r.cantidad==1 && r.cambios[0].activa);
  }
  puts("OK: PEEP-3 2/2, APNEA VTi<50 2/2, inhibiciones y conservacion de activas, FiO2 bajo GAS, invalidos, cambios y duplicados");
}
