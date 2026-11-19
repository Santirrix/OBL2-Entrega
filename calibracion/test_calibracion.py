"""Prueba generación y trazabilidad con datos sintéticos de parámetros conocidos."""
import json
import math
from pathlib import Path
import tempfile
import unittest
from calibrar import generar
from validar_juego import validar
from ajustar_flujo import plan_jeringa

class CalibracionTest(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.carpeta = Path(self.temporal.name)
        self.equipo = self.carpeta / "equipo.json"
        self.equipo.write_text('{"volumen_reservorio_l":1.0}')
        self.rutas = {}
        for tipo, modo, cantidad in (("flujo","jeringa",7200),
                                     ("o2","calibracion_o2",21000),
                                     ("mezclador","prueba",1500)):
            ruta = self.carpeta / (tipo + ".jsonl")
            self.rutas[tipo] = ruta
            registros = [{"tipo":"inicio","modo":modo,"juego_sensores":"sintetico",
                          "equipo":{"volumen_reservorio_l":1.0}}]
            registros += [
                {"tipo":"presentacion","fw":"0.8-medicion"},
                {"tipo":"rx","trama":"D","campos":{"tick":0,"texto":"juego=sintetico"}}
            ]
            presion = 0.0
            volumen = 0.0
            flujo_previo = 0.0
            for tick in range(cantidad):
                t = tick * .01
                dp, uv = round(-.12*60), 11000
                actuadores = [0,0,0,0,0]
                if tipo == "flujo":
                    q = 0.0
                    for inicio, duracion, _, sentido in plan_jeringa():
                        if inicio <= t < inicio+duracion:
                            q = sentido*math.pi/(2*duracion)*60*math.sin(math.pi*(t-inicio)/duracion)
                            break
                    dp = round((1.7*q+.023*q*abs(q)-.12)*60)
                if tipo == "flujo":
                    volumen += (flujo_previo+q)*.5*.01*1000/60
                    flujo_previo = q
                    if tick % 4 == 0:
                        registros.append({"tipo":"rx","trama":"T",
                                          "campos":{"tick":tick,"vol_ml":round(volumen)}})
                if tipo == "o2":
                    if tick % 100 == 0:
                        pct = 100 if 60<=t<150 else 20.95
                        registros.append({"tipo":"rx","trama":"D","campos":{
                            "tick":tick,"texto":f"o2_x100={round(pct*100)}"}})
                    uv = round(11000/20.95*100) if 60<=t<150 else 11000
                if tipo == "mezclador":
                    if 200<=tick<232:
                        actuadores[1] = 1
                    for n, inicio in enumerate((252,277,302,327,352,377)):
                        if inicio<=tick<inicio+5:
                            actuadores[1 if n<3 else 0] = 1
                pres_mv = round(183+presion*4500)
                registros.append({"tipo":"tick","k":tick,
                                  "s":[dp,222,pres_mv,uv,1],"a":actuadores})
                presion += actuadores[1]*.012665625+actuadores[0]*.012057675
            registros.append({"tipo":"fin","motivo":"FIN"})
            ruta.write_text("\n".join(json.dumps(r) for r in registros)+"\n")

    def tearDown(self):
        self.temporal.cleanup()

    def generar(self, juego="sintetico"):
        return generar(juego,self.rutas["flujo"],self.rutas["o2"],
                       self.rutas["mezclador"],self.equipo,self.carpeta/"salida")

    def test_parametros_conocidos_y_reproducibilidad(self):
        resultado = self.generar()
        c = resultado["constantes"]
        self.assertAlmostEqual(c["FLUJO_A"],1.7,delta=.01)
        self.assertAlmostEqual(c["FLUJO_B"],.023,delta=.001)
        self.assertEqual(c["PAW_CERO_MV"],222)
        self.assertEqual(c["PRES_CERO_MV"],183)
        self.assertAlmostEqual(c["CAUDAL_AIRE_LMIN"],75,delta=.3)
        self.assertAlmostEqual(c["CAUDAL_O2_LMIN"],71.4,delta=.3)
        cabecera = (self.carpeta/"salida/calibracion_sensores.h").read_bytes()
        self.generar()
        self.assertEqual(cabecera,(self.carpeta/"salida/calibracion_sensores.h").read_bytes())
        self.assertEqual(len(resultado["fuentes"]["flujo"]["sha256"]),64)

    def test_verificacion_y_deteccion_de_constantes_equivocadas(self):
        r = validar("sintetico",self.rutas["flujo"],self.rutas["o2"],3,3)
        self.assertEqual(len(r["emboladas"]),18)
        texto = self.rutas["o2"].read_text().replace("juego=sintetico","juego=otro")
        self.rutas["o2"].write_text(texto)
        with self.assertRaises(ValueError):
            validar("sintetico",self.rutas["flujo"],self.rutas["o2"],3,3)

    def test_juego_equivocado(self):
        with self.assertRaises(ValueError):
            self.generar("otro")

    def test_equipo_equivocado(self):
        self.equipo.write_text('{"volumen_reservorio_l":2.0}')
        with self.assertRaises(ValueError):
            self.generar()

    def test_identificador_invalido(self):
        with self.assertRaises(ValueError):
            self.generar('juego"incorrecto')

if __name__=="__main__":
    unittest.main()
