import json
from pathlib import Path
import tempfile
import unittest
from calibrar_fm_adc import leer,mezclador,curva
from preparar_fm_adc import preparar


class CapturasTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.b=Path(self.tmp.name)
        self.eq=dict(grupo='GRUPO-A-C-O',volumen_reservorio_l=1.0,alivio_reservorio_bar=.865,alivio_circuito_cmh2o=76)
    def filas(self,perfil='J'):
        n=7200 if perfil=='J' else 1500
        r=[dict(tipo='inicio',modo='jeringa' if perfil=='J' else 'prueba',juego_sensores='prueba02',equipo=self.eq,duracion_s=n/100,rapido=True),
           dict(tipo='presentacion',grupo=self.eq['grupo'],fw='0.10.2-flujo' if perfil=='J' else '0.10.2-mix')]
        for tick,texto in ((0,'sens=adc1 cal=0'),(0,'juego=prueba02'),(0,f'cal_fm=1 perfil={perfil} dt=10 esc=60 id=00000000'),(31,'adc0=4100/4100')):
            r.append(dict(tipo='rx',trama='D',campos=dict(tick=tick,texto=texto)))
        grupos=[('aire',201,233)];k=253
        for gas in ['aire']*3+['o2']*3:grupos.append((gas,k,k+5));k+=25
        pres=0
        for k in range(n):
            gas=next((g for g,a,b in grupos if a<=k<b),None) if perfil=='M' else None
            a=[int(gas=='o2'),int(gas=='aire'),0,0,0]
            r.append(dict(tipo='tick',k=k,s=[0,200,round(200+pres*4500),10000,1],a=a,a_recibida=True))
            pres+=.0127 if gas=='aire' else .01205 if gas=='o2' else 0
        if perfil=='M':r.append(dict(tipo='rx',trama='D',campos=dict(tick=1000,texto='mix=FIN pulsos=6')))
        r.append(dict(tipo='fin',motivo='FIN',ticks=n,plazos_vencidos=0,a_atrasadas=0,tramas_invalidas=0,reinicios=0));return r
    def guardar(self,r,n='x'):
        p=self.b/n;p.write_text('\n'.join(json.dumps(x) for x in r),encoding='utf-8');return p
    def test_lector_y_sin_respuesta(self):
        l=leer(self.guardar(self.filas()),'prueba02','J',self.eq)
        self.assertEqual(l['identificador'],0)
        with self.assertRaises(ValueError):curva(l)
    def test_mezclador_adc(self):
        m=mezclador(leer(self.guardar(self.filas('M')),'prueba02','M',self.eq),self.eq)
        self.assertEqual(len(m['pulsos']),6);self.assertLess(abs(m['aire']['caudal_lmin']-75),3)
    def test_atraso_optativo_antes_del_cero(self):
        r=self.filas();next(x for x in r if x['tipo']=='tick' and x['k']==76)['a_recibida']=False
        next(x for x in r if x.get('trama')=='D' and x['campos']['texto'].startswith('adc0='))['campos']['tick']=318
        r[-1].update(plazos_vencidos=1,a_atrasadas=1);p=self.guardar(r)
        with self.assertRaises(ValueError):leer(p,'prueba02','J',self.eq)
        self.assertEqual(leer(p,'prueba02','J',self.eq,True)['incidencia_arranque']['tick'],76)
    def test_no_admitir_perdidas_fuera_de_arranque(self):
        for n,malos,confirmados in (('a',[250],1),('b',[76,77],2),('c',[76],0)):
            r=self.filas()
            for t in r:
                if t['tipo']=='tick' and t['k'] in malos:t['a_recibida']=False
            r[-1].update(plazos_vencidos=len(malos),a_atrasadas=confirmados)
            with self.assertRaises(ValueError):leer(self.guardar(r,n),'prueba02','J',self.eq,True)
    def test_rechazos_equipo_juego_tecnicos_y_completa(self):
        for i,cambiar in enumerate((lambda r:r[0].update(juego_sensores='lote01'),
                                   lambda r:r[-1].update(motivo='SIN_RESPUESTA'),
                                   lambda r:r.insert(-1,dict(tipo='rx',trama='E',campos=dict(codigo='SENSOR_FALLA'))),
                                   lambda r:r[0].update(equipo={}),
                                   lambda r:r[8].update(k=99))):
            r=self.filas();cambiar(r)
            with self.assertRaises(ValueError):leer(self.guardar(r,str(i)),'prueba02','J',self.eq,True)
    def test_pulso_incompleto_o_sin_fin(self):
        for i in range(2):
            r=self.filas('M')
            if i==0:next(x for x in r if x['tipo']=='tick' and x['k']==253)['a']=[0]*5
            else:r=[x for x in r if not(x.get('trama')=='D' and x['campos']['texto']=='mix=FIN pulsos=6')]
            l=leer(self.guardar(r,str(i)),'prueba02','M',self.eq)
            with self.assertRaises(ValueError):mezclador(l,self.eq)
    def test_rechazar_apertura_antes_de_cero(self):
        r=self.filas('M');next(x for x in r if x.get('trama')=='D' and x['campos']['texto'].startswith('adc0='))['campos']['tick']=300
        with self.assertRaises(ValueError):mezclador(leer(self.guardar(r),'prueba02','M',self.eq),self.eq)


class PerfilesTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.repo=Path(self.tmp.name)
        self.fw=self.repo/'firmware/firmware_base';self.fw.mkdir(parents=True)
        cfg=''.join(f'#define {n} {v}\n' for n,v in (('MODO_CONTROL_VENTILACION',1),('ENSAYO_CALIBRACION_JERINGA',0),('ENSAYO_CALIBRACION_MEZCLADOR',0),('ENSAYO_O2_ADC_AIRE',0)))
        (self.fw/'configuracion.h').write_text(cfg,encoding='utf-8')
        self.ox='static const char O2_ADC_JUEGO[] = "prueba02";\nstatic const bool O2_ADC_CALIBRADA = true;\n'
        (self.fw/'calibracion_o2_adc.h').write_text(self.ox,encoding='utf-8')
        for juego in ('prueba02','lote01'):
            d=self.repo/f'calibracion/juegos/{juego}';d.mkdir(parents=True)
            campos=('DP_CERO_PA','FLUJO_A','FLUJO_B','PAW_CERO_MV','PRES_CERO_MV','O2_GANANCIA','O2_OFFSET','CAUDAL_AIRE_LMIN','CAUDAL_O2_LMIN','SUBIDA_AIRE_BAR_TICK','SUBIDA_O2_BAR_TICK')
            h=f'const char JUEGO_SENSORES[] = "{juego}";\n'+''.join(f'const float {c}=1.0f;\n' for c in campos)
            (d/'calibracion_sensores.h').write_text(h,encoding='utf-8')
        (self.fw/'calibracion_sensores.h').write_bytes((self.repo/'calibracion/juegos/prueba02/calibracion_sensores.h').read_bytes())
    def test_jeringa_otra_celda_no_reemplaza_o2(self):
        b,listo=preparar(self.repo,'lote01','jeringa')
        self.assertFalse(listo);self.assertTrue(b.is_dir())
        self.assertEqual((self.fw/'calibracion_o2_adc.h').read_text(),self.ox)
        self.assertIn('#define ENSAYO_CALIBRACION_JERINGA 1',(self.fw/'configuracion.h').read_text())
        self.assertIn('lote01',(self.fw/'calibracion_sensores.h').read_text())
    def test_control_otra_celda_bloqueado_sin_mutaciones(self):
        antes={p.name:p.read_bytes() for p in self.fw.iterdir()}
        with self.assertRaises(ValueError):preparar(self.repo,'lote01','control')
        self.assertEqual(antes,{p.name:p.read_bytes() for p in self.fw.iterdir()})
        _,listo=preparar(self.repo,'prueba02','control');self.assertTrue(listo)


if __name__=='__main__':unittest.main()
