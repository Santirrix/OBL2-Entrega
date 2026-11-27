"""Rechazos del generador ADC sin depender del puerto, compilador o capturas externas."""
import json
from pathlib import Path
import tempfile
import unittest
from recalibrar_o2_adc import ajustar, verificar


class CalibracionAdcTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.eq=self.base/"equipo.json"
        self.equipo={"alivio_reservorio_bar":.865,"alivio_circuito_cmh2o":76}
        self.eq.write_text(json.dumps(self.equipo),encoding="utf-8")
    def log(self,nombre,cal=0,aire=140,fw="0.10-adc-cal",fin=True,falla=False,atrasos=(),confirmados=None,rapido=True):
        filas=[dict(tipo="inicio",modo="calibracion_o2",juego_sensores="prueba02",equipo=self.equipo,rapido=rapido),
               dict(tipo="presentacion",fw=fw),
               dict(tipo="rx",trama="D",campos=dict(tick=0,texto=f"sens=adc1 cal={cal}")),
               dict(tipo="rx",trama="D",campos=dict(tick=0,texto="juego=prueba02")),
               dict(tipo="rx",trama="D",campos=dict(tick=31,texto="adc0=4100/4000"))]
        for k in range(21000):
            filas.append(dict(tipo="tick",k=k,a_recibida=k not in atrasos,a=[0,0,0,0,0]))
            if k%100==0:
                o2=100 if 6000<=k<15000 else 20.95
                adc=668 if o2==100 else aire
                filas.append(dict(tipo="rx",trama="D",campos=dict(tick=k,texto=f"adc_o2={adc} o2_x100={round(o2*100)} pf_x100=0")))
        if falla:
            filas.append(dict(tipo="rx",trama="E",campos=dict(codigo="SENSOR_FALLA")))
        if fin:
            filas.append(dict(tipo="fin",motivo="FIN",plazos_vencidos=len(atrasos),tramas_invalidas=0,
                              a_atrasadas=len(atrasos) if confirmados is None else confirmados,reinicios=0))
        p=self.base/nombre;p.write_text("\n".join(json.dumps(r) for r in filas),encoding="utf-8");return p
    def test_ajuste_y_validacion_independiente(self):
        log=self.log("cal.jsonl");salida=self.base/"coef"
        r=ajustar(log,self.eq,"prueba02",salida);self.assertEqual(r["adc_aire"],140)
        v=self.log("val.jsonl",cal=1)
        self.assertTrue(verificar(v,self.eq,"prueba02",salida/"coeficientes_o2_adc.json")["ok"])
        with self.assertRaises(ValueError):verificar(log,self.eq,"prueba02",salida/"coeficientes_o2_adc.json")
    def test_aire_invalido(self):
        for n in (103,184):
            with self.assertRaisesRegex(ValueError,"SENSOR_FALLA"):
                ajustar(self.log(str(n),aire=n),self.eq,"prueba02",self.base/str(n+1))
    def test_version_incompleta_falla(self):
        for i,opts in enumerate((dict(fw="0.9.11-com"),dict(fin=False),dict(falla=True))):
            with self.assertRaises(ValueError):ajustar(self.log(str(i),**opts),self.eq,"prueba02",self.base/f"out{i}")
    def test_juego_y_equipo_incompatibles(self):
        log=self.log("cal")
        with self.assertRaises(ValueError):ajustar(log,self.eq,"lote01",self.base/"out")
        self.eq.write_text('{}',encoding="utf-8")
        with self.assertRaises(ValueError):ajustar(log,self.eq,"prueba02",self.base/"out")
    def test_no_sobrescribir_evidencias(self):
        log=self.log("cal");salida=self.base/"coef";ajustar(log,self.eq,"prueba02",salida)
        with self.assertRaises(ValueError):ajustar(log,self.eq,"prueba02",salida)
    def test_atraso_rechazado_por_defecto(self):
        with self.assertRaises(ValueError):
            ajustar(self.log("cal",atrasos=(70,)),self.eq,"prueba02",self.base/"out")
    def test_excepcion_documentada_y_validacion(self):
        log=self.log("cal",atrasos=(70,));out=self.base/"out"
        r=ajustar(log,self.eq,"prueba02",out,True)
        self.assertEqual(r["incidencia_arranque"]["tick"],70)
        self.assertFalse(r["incidencia_arranque"]["tiempo_real_validado"])
        v=self.log("val",cal=1)
        ver=verificar(v,self.eq,"prueba02",out/"coeficientes_o2_adc.json")
        self.assertEqual(ver["incidencia_ajuste"]["tick"],70)
    def test_excepcion_no_admite_otras_perdidas(self):
        casos=[dict(atrasos=(5000,)),dict(atrasos=(199,200)),dict(atrasos=(10,)),
               dict(atrasos=(70,),confirmados=0),dict(atrasos=(70,),falla=True),
               dict(atrasos=(70,),rapido=False),dict(atrasos=(200,))]
        for i,opts in enumerate(casos):
            with self.subTest(opts=opts),self.assertRaises(ValueError):
                ajustar(self.log(str(i),**opts),self.eq,"prueba02",self.base/f"out{i}",True)


if __name__=="__main__":unittest.main()
