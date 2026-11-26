"""Ensayo funcional sincronizado S/A. No califica los plazos del banco original."""
import argparse,csv,json,math,statistics,sys,time
from pathlib import Path
RAIZ=Path(__file__).resolve().parents[2]
VERSION='0.10.5-eq2';PARAMETROS=[400,200,20,150,350,100]

def clase_prueba(repo,espera_a,reloj=time.perf_counter,firmware_esperado=VERSION,espera_cierre=.2,parametros=None):
    esperados=PARAMETROS if parametros is None else parametros
    sys.path.insert(0,str(Path(repo)/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.nucleo import Prueba,ESPERA_RAPIDO
    from banco_lib.protocolo import parsear
    class Funcional(Prueba):
        def __init__(self,*args,**kwargs):
            self.latencias=[];self.sin_a=0
            super().__init__(*args,**kwargs)
        def _registrar(self,tipo,**datos):
            datos['perfil']='FUNCIONAL_SIN_CALIFICACION_TEMPORAL'
            if tipo=='rx' and datos.get('trama')=='D':datos['pc_monotonic_s']=reloj()
            if tipo=='inicio':datos.update(ventana_funcional_s=espera_a,limite_original_s=ESPERA_RAPIDO)
            if tipo=='fin':
                datos['sin_a_ventana_funcional']=datos.pop('plazos_vencidos',0)
                datos['respuestas_sobre100ms']=sum(x>ESPERA_RAPIDO for x in self.latencias)
                datos['validacion_temporal_oficial']=False
            super()._registrar(tipo,**datos)
        def _procesar(self,linea):
            try:t,c=parsear(linea)
            except Exception as e:
                self._error(str(e),linea);raise
            if t=='H' and c['fw']!=firmware_esperado:raise ValueError('HEX incorrecto: '+str(c))
            if t=='H' and self.en_curso:raise ValueError('Reinicio durante ensayo funcional')
            if t=='P' and [c[k] for k in ('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')]!=esperados:
                raise ValueError('Preparar parametros '+str(esperados))
            if t=='A' and (c['tick']!=self.k or self.a_tick==self.k):
                if c['tick']<self.k:self.res.a_atrasadas+=1
                else:self._error('A desordenada/duplicada',linea)
                raise ValueError('A ausente/desordenada/duplicada: '+str(c))
            if t=='E' and c['codigo'] in ('TRAMA_INVALIDA','SENSOR_FALLA'):raise ValueError('Evento de error: '+str(c))
            super()._procesar(linea)
        def _leer_hasta(self,limite,parar_si=None):
            if not getattr(self,'en_curso',False) or parar_si is None:
                if not getattr(self,'en_curso',False) and parar_si is None:limite=max(limite,reloj()+espera_cierre)
                return super()._leer_hasta(limite,parar_si)
            inicio=reloj()
            super()._leer_hasta(inicio+espera_a,parar_si)
            if self.a_tick!=self.k:
                self.sin_a+=1
                raise TimeoutError('Sin A'+str(self.k)+' en ventana funcional de'+str(espera_a)+'s; no se avanza el modelo')
            d=max(0,self.ultima_a-inicio);self.latencias.append(d)
            self._registrar('latencia_funcional',k=self.k,espera_a_ms=round(1000*d,3),sobre100ms=d>ESPERA_RAPIDO)
    return Funcional

def ensayar(repo,transporte,salida,duracion=30,espera_a=2,firmware_esperado=VERSION,espera_cierre=.2):
    repo=Path(repo).resolve();salida=Path(salida).resolve()
    if salida.exists() and any(salida.iterdir()):raise ValueError('Usar salida nueva')
    salida.mkdir(parents=True,exist_ok=True)
    Clase=clase_prueba(repo,espera_a,firmware_esperado=firmware_esperado,espera_cierre=espera_cierre)
    from banco_lib.simulacion import Equipo
    from banco_lib.escenarios import PUBLICADOS
    from banco_lib.sensores import JuegoSensores
    from banco_lib.nucleo import ESPERA_RAPIDO
    from banco_lib import informe
    p=Clase(transporte,Equipo.desde_archivo(repo/'equipo.json'),PUBLICADOS['sano'],JuegoSensores('prueba02',2),
        'prueba',duracion,[],salida,rapido=True,mostrar=print)
    errores=[];inicio=time.perf_counter()
    try:
        res=p.ejecutar()
    except Exception as e:
        errores.append(str(e));res=p.res;res.motivo_fin='ERROR_FUNCIONAL'
        if not p.log.closed:
            p._registrar('error_funcional',k=p.k,detalle=str(e));p._cerrar()
    cs=informe.ciclos(res);evaluados=cs[5:]
    if cs:
        with (salida/'ciclos_funcionales.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(cs[0]));w.writeheader();w.writerows(cs)
    if res.motivo_fin!='FIN' or len(res.ticks)!=round(duracion/.01):errores.append('Prueba incompleta: '+res.motivo_fin)
    if res.tramas_invalidas or res.a_atrasadas or res.reinicios:errores.append('Errores de comunicacion/reinicio')
    if any(not t['a_recibida'] for t in res.ticks):errores.append('Modelo avanzado sin A')
    if len(p.latencias)!=len(res.ticks):errores.append('No coincide cantidad S/A con ticks simulados')
    if not evaluados:errores.append('Sin ciclos suficientes tras descartar5iniciales')
    alarmas=[c for _,t,c in res.tramas if t=='L'];estado_alarmas={}
    for c in alarmas:estado_alarmas[c['codigo']]=c['estado']
    activas=[c for c,v in estado_alarmas.items() if v]
    if activas:errores.append('Alarmas activas al terminar: '+str(activas))
    vt_error=max((abs(c['vt_real_ml']-400) for c in evaluados),default=None)
    pico=max((t['paw'] for t in res.ticks),default=None)
    if vt_error is not None and vt_error>10:errores.append('VT fuera de +/-10mL')
    if pico is not None and pico>35:errores.append('Presion supera35cmH2O')
    lat=sorted(1000*x for x in p.latencias)
    r=dict(ok_funcional=not errores,firmware=firmware_esperado,tipo='FUNCIONAL_SIN_CALIFICACION_TEMPORAL',validacion_temporal_oficial=False,
        segundos_simulados=len(res.ticks)*.01,segundos_pc=round(time.perf_counter()-inicio,2),ticks=len(res.ticks),
        respuestas_a=len(p.latencias),sin_a=p.sin_a,tramas_invalidas=res.tramas_invalidas,a_atrasadas=res.a_atrasadas,reinicios=res.reinicios,
        ventana_funcional_ms=espera_a*1000,limite_original_ms=1000*ESPERA_RAPIDO,respuestas_sobre100ms=sum(x>100 for x in lat),
        latencia_pc_ms=dict(mediana=round(statistics.median(lat),2) if lat else None,p95=round(lat[max(0,math.ceil(.95*len(lat))-1)],2) if lat else None,max=round(max(lat),2) if lat else None),
        ciclos=len(cs),ciclos_evaluados=len(evaluados),vt_error_max_ml=vt_error,pico_max_cmh2o=pico,errores=errores)
    r.update(alarmas=alarmas,alarmas_activas_final=activas,validacion_de_alarmas=False)
    (salida/'verificacion_funcional.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    texto=(f"ESTADO FUNCIONAL: {'APROBADO' if r['ok_funcional'] else 'INCOMPLETO/FALLIDO'}\nFirmware: {firmware_esperado}\n"
        f"Simulado: {r['segundos_simulados']}/{duracion}s; S/A: {r['respuestas_a']}/{r['ticks']}\n"
        f"VT error maximo: {vt_error}mL; pico: {pico}cmH2O\n"
        f"Respuestas sobre100ms de PC: {r['respuestas_sobre100ms']}\n"
        f"Latencia PC(ms): {r['latencia_pc_ms']}\n"
        f"Tiempo PC: {r['segundos_pc']}s\nErrores funcionales: {errores}\n"
        f"Alarmas registradas: {alarmas}\nVALIDACION DE REGLAS DE ALARMAS: no cubierta por esta corrida.\n"
        "VALIDACION TEMPORAL OFICIAL: PENDIENTE; esta corrida usa espera ampliada.\n"
        "Conservar el informe original fallido. Este resultado no lo reemplaza.\n")
    (salida/'LEER_RESULTADO_FUNCIONAL.txt').write_text(texto,encoding='utf-8');print(texto,flush=True);return r

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--repo',type=Path,default=RAIZ);a.add_argument('--puerto',default='rfc2217://localhost:4000')
    a.add_argument('--salida',type=Path,required=True);a.add_argument('--duracion',type=float,default=30)
    a.add_argument('--espera-a',type=float,default=2);args=a.parse_args()
    if args.duracion<30 or args.espera_a<=.1 or args.espera_a>10:a.error('duracion>=30; espera-a mayor que0.1 y hasta10s')
    from banco_wokwi import TransporteWokwi
    transporte=None
    try:
        transporte=TransporteWokwi(args.puerto);r=ensayar(args.repo,transporte,args.salida,args.duracion,args.espera_a)
    except Exception as e:
        if transporte:transporte.cerrar()
        print('INCOMPLETA:',e,flush=True);return 1
    return 0 if r['ok_funcional'] else 1

if __name__=='__main__':raise SystemExit(main())
