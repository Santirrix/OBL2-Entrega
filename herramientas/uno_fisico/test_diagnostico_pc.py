"""Oráculos del observador: conserva datos/plazos y separa demora PC de causa MCU."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from diagnostico_pc_banco import Traza, clases_observadas, validar_perfil


class Reloj:
    def __init__(self):
        self.t = 0
    def __call__(self):
        return self.t


class TestObservador(unittest.TestCase):
    def setUp(self):
        self.clock = Reloj()
        self.trace = Traza(self.clock)
        clock = self.clock

        class Transporte:
            def __init__(self):
                self.escritos = []
                self.leidos = []
            def escribir(self, datos):
                self.escritos.append(datos)
                clock.t += .001
                return "escrito"
            def leer(self, espera):
                self.leidos.append(espera)
                clock.t += .002
                return b"$A,0,0,0"

        class Prueba:
            def __init__(self):
                self.k, self.a_tick, self.en_curso = 0, None, True
                self.res = SimpleNamespace(tramas_invalidas=0)
                self.argumentos = []
                self.lineas = []
                self.responder = True
                self.demora = .002
            def _leer_hasta(self, limite, parar_si=None):
                self.argumentos.append((limite, parar_si))
                if clock.t >= limite:
                    return "sin_margen"
                clock.t += self.demora
                if self.responder:
                    self._procesar("$A,0,0,0,0,0,0*00")
                return "esperado"
            def _procesar(self, linea):
                self.lineas.append(linea)
                if "MALA" in linea:
                    self.res.tramas_invalidas += 1
                elif linea.startswith("$A,0,") and self.k == 0:
                    self.a_tick = 0
                return "procesado"
            def ejecutar(self):
                return "resultado_original"

        P, T = clases_observadas(Prueba, Transporte, self.trace)
        self.transporte = T()
        self.prueba = P()

    def resumen(self, perdidos):
        self.trace.resultado = SimpleNamespace(motivo_fin="FIN", ticks=[{}],
            plazos_vencidos=perdidos, a_atrasadas=perdidos, tramas_invalidas=0, reinicios=0)
        return self.trace.resumir()

    def test_transporte_conserva_bytes_espera_y_retorno(self):
        raw = b"$S,0,1,2,3,4,1*00\n"
        self.assertEqual(self.transporte.escribir(raw), "escrito")
        self.assertIs(self.transporte.escritos[0], raw)
        self.assertEqual(self.transporte.leer(.007), b"$A,0,0,0")
        self.assertEqual(self.transporte.leidos, [.007])

    def test_no_inyecta_s_por_otras_tramas(self):
        self.transporte.escribir(b"$K,1,10,60*00\n")
        self.assertFalse(self.trace.envios)
        self.assertEqual(len(self.transporte.escritos), 1)

    def test_plazo_y_condicion_originales_intactos(self):
        self.transporte.escribir(b"$S,0,1,2,3,4,1*00\n")
        condicion = lambda: False
        self.assertEqual(self.prueba._leer_hasta(.010, condicion), "esperado")
        self.assertEqual(self.prueba.argumentos, [(.010, condicion)])
        self.assertEqual(self.prueba.lineas, ["$A,0,0,0,0,0,0*00"])
        self.assertEqual(self.trace.respuestas[0]["linea"], self.prueba.lineas[0])
        r, filas = self.resumen(0)
        self.assertTrue(r["conteos_coinciden"])
        self.assertAlmostEqual(filas[0]["a_hasta_procesar_ms"], 3)
        self.assertAlmostEqual(filas[0]["margen_tras_escribir_ms"], 9)

    def test_s_ya_fuera_de_plazo_identifica_falta_margen_pc(self):
        self.clock.t = .012
        self.transporte.escribir(b"$S,0,1,2,3,4,1*00\n")
        self.prueba._leer_hasta(.010, lambda: False)
        r, filas = self.resumen(1)
        self.assertTrue(r["conteos_coinciden"])
        self.assertEqual(r["s_solicitadas_con_plazo_ya_vencido"], 1)
        self.assertEqual(r["plazos_vencidos_sin_margen_al_esperar"], 1)
        self.assertLess(filas[0]["margen_al_esperar_ms"], 0)

    def test_s_puntual_sin_a_no_inventa_causa_pc_ni_mcu(self):
        self.transporte.escribir(b"$S,0,1,2,3,4,1*00\n")
        self.prueba.responder = False
        self.prueba._leer_hasta(.010, lambda: False)
        r, filas = self.resumen(1)
        self.assertEqual(r["plazos_vencidos_sin_margen_al_esperar"], 0)
        self.assertIsNone(filas[0]["a_hasta_procesar_ms"])
        self.assertNotIn("causa_mcu", r)

    def test_a_aceptada_tarde_no_cambia_resultado_oficial(self):
        self.transporte.escribir(b"$S,0,1,2,3,4,1*00\n")
        self.prueba.demora = .015
        self.prueba._leer_hasta(.010, lambda: False)
        r, filas = self.resumen(0)
        self.assertEqual(r["plazos_vencidos_observados"], 0)
        self.assertEqual(r["a_aceptadas_observadas_mas_1ms_tras_marca"], 1)
        self.assertTrue(r["conteos_coinciden"])
        self.assertGreater(filas[0]["a_despues_marca_ms"], 1)

    def test_a_invalida_no_se_cuenta_como_respuesta_valida(self):
        self.transporte.escribir(b"$S,0,1,2,3,4,1*00\n")
        self.prueba.responder = False
        self.prueba._leer_hasta(.010, lambda: False)
        self.prueba._procesar("$A,0,MALA*00")
        r, filas = self.resumen(1)
        self.assertEqual(self.prueba.res.tramas_invalidas, 1)
        self.assertEqual(filas[0]["a_observada_pc"], 0)

    def test_a_atrasada_se_asocia_a_s_original(self):
        self.transporte.escribir(b"$S,0,1,2,3,4,1*00\n")
        self.prueba.responder = False
        self.prueba._leer_hasta(.010, lambda: False)
        self.prueba.k = 1
        self.clock.t = .014
        self.prueba._procesar("$A,0,0,0,0,0,0*00")
        r, filas = self.resumen(1)
        self.assertEqual(filas[0]["a_aceptada"], 0)
        self.assertAlmostEqual(filas[0]["a_hasta_procesar_ms"], 14)

    def test_espera_post_tick_no_sobrescribe_observacion(self):
        self.transporte.escribir(b"$S,0,1,2,3,4,1*00\n")
        self.prueba._leer_hasta(.010, lambda: False)
        previo = dict(self.trace.esperas)
        self.prueba._leer_hasta(.010)
        self.assertEqual(self.trace.esperas, previo)


class TestPerfil(unittest.TestCase):
    def test_perfil_epoc_y_guardia_watchdog(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d); fw = repo/"firmware/firmware_base"; fw.mkdir(parents=True)
            h = '#define MODO_INGENIERIA 1\n#define ENSAYO_WOKWI_TX_USB 0\n#define ENSAYO_UART_SOFTWARE 1\n#define VERSION_CLINICA "0.12.4-vol"\nconst bool ENSAYO_BLOQUEO_WATCHDOG = false;\n'
            (fw/"configuracion.h").write_text(h)
            (fw/"configuracion.cpp").write_text('int vt_ml=400;\nint fr_x10=120;\nint ie_x10=30;\nint peep_x10=50;\nint plim_x10=350;\nint fio2_pct=40;\n')
            validar_perfil(repo, "epoc")
            with self.assertRaisesRegex(ValueError, "consignas"):
                validar_perfil(repo, "sdra")
            (fw/"configuracion.h").write_text(h.replace('= false;', '= true;'))
            with self.assertRaisesRegex(ValueError, "sin bloqueo"):
                validar_perfil(repo, "epoc")


if __name__ == "__main__":
    unittest.main(verbosity=2)
