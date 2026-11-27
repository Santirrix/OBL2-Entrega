"""Banco docente y extension explicita de aspiracion constante; sketch real, sin control de referencia."""
from pathlib import Path
import json
import sys
import csv


def ensayar(repo,transporte,salida,caso='aspiracion',duracion=90,escenario='sano',parametros=None,paciente=None,exigir_vt=True,firmware_esperado='0.10.3-r26'):
    sys.path.insert(0,str(Path(repo)/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.nucleo import Prueba
    from banco_lib.simulacion import Simulador,Equipo,Paciente
    from banco_lib.escenarios import PUBLICADOS,Escenario
    from banco_lib.sensores import JuegoSensores
    from banco_lib import informe

    class SimuladorAspiracion(Simulador):
        aspira=False
        def _paso(self,act,h):
            # Succion de30L/min en la Y: q_fuga=P/R=0.0005m3/s.
            # Actualizar R en CADA subpaso, no aproximarla con una fuga resistiva fija.
            self.r_fuga=self.e.paw/.0005 if self.aspira and self.e.paw>0 else None
            super()._paso(act,h)

    class PruebaAspiracion(Prueba):
        def _procesar(self,linea):
            super()._procesar(linea)
            if self.presentacion and self.presentacion['fw']!=firmware_esperado:raise ValueError('HEX incorrecto: '+str(self.presentacion))
            if parametros and self.res.parametros:
                c=self.res.parametros[-1][1]
                actual=[c[k] for k in ('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')]
                if actual!=parametros:raise ValueError('Perfil incorrecto: '+str(actual)+'; esperado '+str(parametros))
        def _imponer_modo(self,t):
            super()._imponer_modo(t)
            if caso=='aspiracion':self.sim.aspira=60<=t<63

    eq=Equipo.desde_archivo(Path(repo)/'equipo.json')
    esc=PUBLICADOS[escenario]
    if paciente:esc=Escenario('adicional',Paciente('Adicional R/C','M',175,*paciente))
    if caso=='aspiracion':esc=Escenario('aspiracion_r6',Paciente('Aspiracion R6','M',175,5,10))
    prueba=PruebaAspiracion(transporte,eq,esc,JuegoSensores('prueba02',2),'prueba',duracion,[],Path(salida),
                           rapido=True,sin_procesamiento=True,
                           mostrar=print if 'Wokwi' in getattr(transporte,'descripcion','') else (lambda s:None))
    if caso=='aspiracion':
        # El banco publicado no incluye este evento. Conservar la extension identificada.
        prueba.sim=SimuladorAspiracion(eq,esc.paciente)
        prueba._registrar('ensayo_r26',caso=caso,q_lmin=30,inicio_s=60,fin_s=63,c_ml_cmh2o=10,
                         parametros=parametros,modelo='Banco docente + resistencia recalculada por subpaso')
    try:res=prueba.ejecutar()
    except BaseException:
        prueba.log.close();prueba.csv_archivo.close();transporte.cerrar();raise
    informe.generar(res,prueba.ruta_informe,prueba.ruta_ciclos)
    if res.motivo_fin!='FIN' or res.tramas_invalidas or res.reinicios:
        raise ValueError('Banco incompleto o comunicacion/reinicio; conservar evidencia')
    from verificar_r26 import verificar_banco
    r=verificar_banco(prueba.ruta_log,caso,parametros,firmware_esperado)
    if caso=='normal' and duracion>=120:
        with prueba.ruta_ciclos.open(encoding='utf-8-sig') as f:cs=list(csv.DictReader(f))[5:]
        if not cs:r['errores'].append('Sin ciclos suficientes para VT')
        else:
            r['error_vt_max_ml']=max(abs(float(c['vt_real_ml'])-parametros[0]) for c in cs)
            r['pico_max_cmh2o']=max(float(c['ppico']) for c in cs)
            r['vt_exigido']=exigir_vt
            if exigir_vt and r['error_vt_max_ml']>10:r['errores'].append('VT fuera de +/-10mL')
        r['ok']=not r['errores']
    Path(salida,'verificacion_r26.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    if not r['ok']:raise ValueError('R2/R6: '+str(r['errores']))
    print('OK:',caso,'ticks',len(res.ticks),'min aspiracion',r.get('paw_min_aspiracion_cmh2o'),flush=True)
    return r
