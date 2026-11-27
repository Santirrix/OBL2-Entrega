"""Oraculos negativos: nunca aprobar por alarma previa, resolucion ajena o ZIP distinto."""
from pathlib import Path
import sys
import tempfile
import json
from types import SimpleNamespace as NS
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).parent))
from bateria_banco import validar_eventos, justificar_vt_bajo_resistencia
from bateria_final import plan, comprimir_caso, fuentes, conservar_intentos_incompletos


def eventos(nombre='desconexion'):
    return [(6000,NS(nombre=nombre,texto=nombre+'@60'),''),
            (9000,NS(nombre='fin_evento',texto='fin_evento@90'),'')]


def alarma(tick, estado, codigo='PAW_BAJA'):
    return dict(tick=tick,estado=estado,codigo=codigo)


class BateriaTest(unittest.TestCase):
    def prueba_vt_resistencia(self):
        evento=dict(nombre='aumento_r',evento='aumento_r:5@60',inicio_s=60,fin_s=100)
        a=[alarma(6523,1,'VT_BAJO'),alarma(10423,0,'VT_BAJO')]
        tramas=[(0,'R',dict(tick=t,vte_ml=v,fr_x10=200))
                for t,v in ((6223,302),(6523,304),(10123,394),(10423,426))]
        tramas.append((0,'D',dict(tick=6523,texto='prev=1 corte=1 fin=6 cont=1')))
        return a,[evento],tramas

    def test_vt_bajo_por_resistencia_exige_causa_y_recuperacion(self):
        a,e,t=self.prueba_vt_resistencia()
        prueba=justificar_vt_bajo_resistencia(a[0],e,t,a,400)
        self.assertEqual(prueba['ticks_bajos'],[6223,6523])
        self.assertEqual(prueba['cortes_efectivos'],[6523])
        self.assertEqual(prueba['resolucion'],10423)

    def test_vt_bajo_no_acepta_solo_predictor_o_ciclo_omitido(self):
        a,e,t=self.prueba_vt_resistencia()
        t[-1][2]['texto']='prev=1 corte=0 fin=1 cont=1'
        self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a,400))
        t[-1][2]['texto']='prev=1 corte=1 fin=6 cont=1'
        t[0][2]['tick']=5923
        self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a,400))

    def test_vt_bajo_no_acepta_resumen_vacio_umbral_o_ciclo_bueno(self):
        for valor in (None,float('nan'),320,350):
            a,e,t=self.prueba_vt_resistencia();t[0][2]['vte_ml']=valor
            self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a,400))

    def test_vt_bajo_no_acepta_evento_ajeno_o_alarma_previa(self):
        a,e,t=self.prueba_vt_resistencia();e[0]['nombre']='caida_o2'
        self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a,400))
        e[0]['nombre']='aumento_r';e[0]['inicio_s']=66
        self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a,400))

    def test_vt_bajo_exige_dos_ciclos_buenos_y_resolucion_en_plazo(self):
        a,e,t=self.prueba_vt_resistencia();t[2][2]['vte_ml']=359
        self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a,400))
        a,e,t=self.prueba_vt_resistencia();a[1]['tick']=16001
        self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a,400))
        a,e,t=self.prueba_vt_resistencia()
        self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a[:1],400))

    def test_vt_bajo_secundaria_no_reemplaza_deteccion_paw_alta(self):
        a,_,_=self.prueba_vt_resistencia()
        self.assertTrue(validar_eventos(eventos('aumento_r'),a)[1])

    def test_avr_sin_d_exige_confirmacion_paw_alta_cercana(self):
        a,e,t=self.prueba_vt_resistencia();t=t[:-1]
        self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a,400,True))
        a.insert(1,alarma(6823,1,'PAW_ALTA'))
        prueba=justificar_vt_bajo_resistencia(a[0],e,t,a,400,True)
        self.assertEqual(prueba['evidencia_corte'],'L PAW_ALTA (dos cortes)')
        self.assertEqual(prueba['cortes_efectivos'],[])
        self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a,400))
        a[1]['tick']=6824
        self.assertIsNone(justificar_vt_bajo_resistencia(a[0],e,t,a,400,True))

    def test_desconexion_3s(self):
        _,errores=validar_eventos(eventos(),[alarma(6300,1),alarma(9050,0)])
        self.assertEqual(errores,[])
        self.assertTrue(validar_eventos(eventos(),[alarma(6301,1),alarma(9050,0)])[1])

    def test_alarma_previa_no_es_deteccion(self):
        self.assertTrue(validar_eventos(eventos(),[alarma(5900,1),alarma(9050,0)])[1])

    def test_activacion_despues_de_fin_no_cuenta(self):
        self.assertTrue(validar_eventos(eventos(),[alarma(9010,1),alarma(9050,0)])[1])

    def test_resolucion_tarde_o_de_otro_codigo(self):
        self.assertTrue(validar_eventos(eventos(),[alarma(6100,1),alarma(15001,0)])[1])
        self.assertTrue(validar_eventos(eventos(),[alarma(6100,1),alarma(9050,0,'GAS_FALLA')])[1])

    def test_no_aceptar_recuperacion_parcial(self):
        a=[alarma(6100,1,'GAS_FALLA'),alarma(6200,1,'FIO2_BAJA'),alarma(9100,0,'GAS_FALLA')]
        self.assertTrue(validar_eventos(eventos('caida_o2'),a)[1])

    def test_fin_lifo_y_evento_sin_cierre(self):
        e=eventos('aumento_r')
        e.insert(1,(6500,NS(nombre='caida_o2',texto='caida_o2@65'),''))
        e.append((10000,NS(nombre='fin_evento',texto='fin_evento@100'),''))
        a=[alarma(6100,1,'PAW_ALTA'),alarma(6600,1,'GAS_FALLA'),
           alarma(9100,0,'GAS_FALLA'),alarma(10100,0,'PAW_ALTA')]
        d,err=validar_eventos(e,a)
        self.assertEqual(err,[])
        self.assertEqual([x['fin_s'] for x in d],[90,100])
        self.assertTrue(validar_eventos(e[:-1],a)[1])

    def test_plan_completo_y_sin_ids_repetidos(self):
        casos=plan()
        self.assertEqual(len(casos),34)
        self.assertEqual(len({c['id'] for c in casos}),34)
        self.assertEqual(sum(bool(c.get('eventos')) for c in casos),27)
        self.assertEqual(sum('rc' in c for c in casos),3)

    def test_zip_conserva_contenido_y_no_borra_ajenos(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz=Path(tmp);carpeta=raiz/'creada';carpeta.mkdir()
            (raiz/'ajeno.txt').write_bytes(b'conservar')
            (carpeta/'banco.jsonl').write_bytes(b'{"tick":1}\n')
            (carpeta/'informe.txt').write_bytes(b'FIN')
            r=comprimir_caso(carpeta,raiz/'evidencias.zip')
            self.assertFalse(carpeta.exists())
            self.assertEqual((raiz/'ajeno.txt').read_bytes(),b'conservar')
            with zipfile.ZipFile(raiz/'evidencias.zip') as z:
                self.assertEqual(z.read('banco.jsonl'),b'{"tick":1}\n')
            self.assertEqual(len(r['miembros']),2)

    def test_identidad_cambia_con_fuente_y_no_con_binario(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz=Path(tmp);src=raiz/'firmware/firmware_base';src.mkdir(parents=True)
            (raiz/'equipo.json').write_text('{}')
            f=src/'control.cpp';f.write_text('a')
            antes=fuentes(raiz)
            (src/'control.exe').write_bytes(b'EXE')
            self.assertEqual(fuentes(raiz),antes)
            f.write_text('b')
            self.assertNotEqual(fuentes(raiz),antes)

    def test_continuacion_conserva_binario_y_evidencia_fallida(self):
        with tempfile.TemporaryDirectory() as tmp:
            salida=Path(tmp)/'resultado';salida.mkdir()
            compilacion=salida/'compilar_host';compilacion.mkdir()
            (compilacion/'prueba.exe').write_bytes(b'mismo binario')
            fallido=salida/'regresion_normal';fallido.mkdir()
            (fallido/'entrada.txt').write_bytes(b'evidencia incompleta')
            diario=salida/'diario.json'
            diario.write_text(json.dumps({'pasos':{'compilar_host':{}}}))
            conservar_intentos_incompletos(salida,diario)
            self.assertEqual((compilacion/'prueba.exe').read_bytes(),b'mismo binario')
            self.assertFalse(fallido.exists())
            copias=list((salida.parent/'intentos_anteriores').rglob('entrada.txt'))
            self.assertEqual(len(copias),1)
            self.assertEqual(copias[0].read_bytes(),b'evidencia incompleta')


if __name__=='__main__':
    unittest.main()
