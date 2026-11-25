import json
from pathlib import Path
import tempfile
import unittest
from comparar_control_flash import comparar


class ComparacionTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name)
    def log(self,nombre,version,modificar=None):
        r=[dict(tipo='inicio',equipo={'grupo':'GRUPO-A-C-O'},juego_sensores='prueba02',escenario='sano',modo='prueba',duracion_s=.02),
           dict(tipo='presentacion',fw=version,grupo='GRUPO-A-C-O'),
           dict(tipo='rx',trama='P',campos={'tick':0,'vt_ml':400}),
           dict(tipo='rx',trama='D',campos={'tick':0,'texto':'ram=853'}),
           dict(tipo='tick',k=0,s=[0,200,200,10000,1],a=[0,0,0,0,0],a_recibida=True),
           dict(tipo='tick',k=1,s=[0,200,200,10000,1],a=[0,0,0,0,0],a_recibida=True),
           dict(tipo='rx',trama='T',campos={'tick':0,'paw_x10':0}),
           dict(tipo='fin',motivo='FIN',ticks=2,plazos_vencidos=0,tramas_invalidas=0,a_atrasadas=0,reinicios=0)]
        if modificar:modificar(r)
        p=self.base/nombre;p.write_text('\n'.join(json.dumps(x) for x in r),encoding='utf-8');return p
    def test_iguales_y_diagnosticos_distintos(self):
        a=self.log('a','0.10-adc-ctrl');b=self.log('b','0.10.1-flash',lambda r:r[3]['campos'].update(texto='ram=855'))
        v=comparar(a,b);self.assertTrue(v['ok']);self.assertFalse(v['tiempo_real_validado'])
    def test_cambios_de_salida_o_telemetria(self):
        a=self.log('a','0.10-adc-ctrl')
        for i,mod in enumerate((lambda r:r[5]['a'].__setitem__(2,1),lambda r:r[6]['campos'].update(paw_x10=1))):
            with self.assertRaises(ValueError):comparar(a,self.log(str(i),'0.10.1-flash',mod))
    def test_incompleta_o_con_errores(self):
        a=self.log('a','0.10-adc-ctrl')
        for i,mod in enumerate((lambda r:r[-1].update(motivo='SIN_RESPUESTA'),lambda r:r[-1].update(tramas_invalidas=1),lambda r:r[5].update(k=2))):
            with self.assertRaises(ValueError):comparar(a,self.log(str(i),'0.10.1-flash',mod))
    def test_version_o_grupo_incorrectos(self):
        a=self.log('a','0.10-adc-ctrl')
        with self.assertRaises(ValueError):comparar(a,self.log('b','0.10-adc-ctrl'))
        with self.assertRaises(ValueError):comparar(a,self.log('c','0.10.1-flash',lambda r:r[1].update(grupo='OTRO')))


if __name__=='__main__':unittest.main()
