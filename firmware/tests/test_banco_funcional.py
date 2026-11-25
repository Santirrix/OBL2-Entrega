"""La espera funcional registra >100ms y no avanza sin A; no cambia nucleo.py."""
from pathlib import Path
import sys,unittest
from unittest.mock import patch
repo=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(repo/'firmware/simulacion'))
from banco_funcional_wokwi import clase_prueba
Clase=clase_prueba(repo,2,lambda:100)
from banco_lib.nucleo import Prueba,ESPERA_RAPIDO
class Test(unittest.TestCase):
    def crear(self):
        p=object.__new__(Clase);p.en_curso=True;p.k=3;p.a_tick=None;p.latencias=[];p.sin_a=0;p._registrar=lambda *a,**k:None
        return p
    def test_a_tardia_funcional_conserva_latencia(self):
        p=self.crear()
        def leer(o,limite,parar_si):self.assertEqual(limite,102);o.a_tick=3;o.ultima_a=100.15
        with patch.object(Prueba,'_leer_hasta',leer):p._leer_hasta(100.1,lambda:True)
        self.assertAlmostEqual(p.latencias[0],.15);self.assertGreater(p.latencias[0],ESPERA_RAPIDO)
    def test_sin_a_aborta_sin_reutilizar(self):
        p=self.crear()
        with patch.object(Prueba,'_leer_hasta',lambda *a:None):
            with self.assertRaisesRegex(TimeoutError,'no se avanza'):p._leer_hasta(100.1,lambda:False)
        self.assertEqual(p.sin_a,1);self.assertEqual(p.latencias,[])
    def test_inicio_conserva_limite_original(self):
        p=self.crear();p.en_curso=False
        with patch.object(Prueba,'_leer_hasta',return_value=None) as leer:p._leer_hasta(100.1,lambda:False)
        self.assertEqual(leer.call_args.args[0],100.1)
    def test_no_modifica_espera_del_banco(self):self.assertEqual(ESPERA_RAPIDO,.1)
if __name__=='__main__':unittest.main()
