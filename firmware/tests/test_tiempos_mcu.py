import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'simulacion'))
from probar_tiempos_mcu_wokwi import analizar,VERSION
class Prueba(unittest.TestCase):
    def datos(self,wrap=False):
        f=dict(firmware=VERSION,ok_funcional=True,ticks=3000,respuestas_a=3000,latencia_pc_ms=dict(mediana=90,p95=125,max=190),respuestas_sobre100ms=812)
        xs=[]
        for i in range(30):
            reloj=((0xfff00000 if wrap else 0)+i*1000000)&0xffffffff
            texto=f'm=000003E8/00000640/00000FA0/{reloj:08X}/64'
            xs.append(dict(tipo='rx',trama='D',campos=dict(tick=i*100+99,texto=texto),pc_monotonic_s=100+i*10))
        return xs,f
    def test_completo_distingue_relojes_sin_aprobar_tiempos(self):
        xs,f=self.datos();r=analizar(xs,f);self.assertTrue(r['ok_medicion']);self.assertEqual(r['reloj_avr_s_por_s_pc'],.1)
        self.assertEqual(r['maximos_mcu_us']['servicio_s_us'],4000);self.assertEqual(r['respuestas_sobre100ms'],812);self.assertFalse(r['validacion_temporal_oficial'])
    def test_wrap_micros(self):
        xs,f=self.datos(True);r=analizar(xs,f);self.assertTrue(r['ok_medicion']);self.assertEqual(r['reloj_avr_s_por_s_pc'],.1)
    def test_falta_ventana(self):
        xs,f=self.datos();del xs[10];self.assertFalse(analizar(xs,f)['ok_medicion'])
    def test_duplicado(self):
        xs,f=self.datos();xs.insert(3,copy.deepcopy(xs[2]));self.assertFalse(analizar(xs,f)['ok_medicion'])
    def test_intervalos_incoherentes(self):
        xs,f=self.datos();xs[0]['campos']['texto']=xs[0]['campos']['texto'].replace('000003E8','0000FFFF');self.assertFalse(analizar(xs,f)['ok_medicion'])
    def test_falta_reloj_pc(self):
        xs,f=self.datos();del xs[4]['pc_monotonic_s'];self.assertFalse(analizar(xs,f)['ok_medicion'])
    def test_reloj_pc_retrocede(self):
        xs,f=self.datos();xs[3]['pc_monotonic_s']=1;self.assertFalse(analizar(xs,f)['ok_medicion'])
    def test_hex_equivocado(self):
        xs,f=self.datos();f['firmware']='0.10.5-eq2';self.assertFalse(analizar(xs,f)['ok_medicion'])
    def test_formato_corrupto(self):
        xs,f=self.datos();xs[3]['campos']['texto']='m=????';self.assertFalse(analizar(xs,f)['ok_medicion'])
    def test_funcional_fallido_no_se_oculta(self):
        xs,f=self.datos();f['ok_funcional']=False;r=analizar(xs,f);self.assertFalse(r['ok_funcional'])
    def test_superar10ms_no_se_convierte_en_aprobacion_temporal(self):
        xs,f=self.datos();xs[2]['campos']['texto']=xs[2]['campos']['texto'].replace('00000FA0','00003A98')
        r=analizar(xs,f);self.assertTrue(r['ok_medicion']);self.assertFalse(r['intervalos_mcu_menores10ms']['servicio_s_us']);self.assertFalse(r['validacion_temporal_oficial'])
if __name__=='__main__':unittest.main()
