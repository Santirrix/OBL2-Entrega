import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulacion"))
from comunicacion_gases import evaluar


class Prueba(unittest.TestCase):
    def fin(self, perdidos=3, tardias=None):
        return {"ticks": 30000, "plazos_vencidos": perdidos,
                "a_atrasadas": perdidos if tardias is None else tardias,
                "tramas_invalidas": 0, "reinicios": 0}

    def test_cero_ambos_perfiles(self):
        for p in ("estricto", "banco"):
            self.assertFalse(evaluar(self.fin(0), p)[1])

    def test_tres_atrasos_explicitos(self):
        c, errores, avisos = evaluar(self.fin(), "banco")
        self.assertFalse(errores)
        self.assertEqual(c["porcentaje_plazos_vencidos"], .01)
        self.assertTrue(avisos)
        self.assertTrue(evaluar(self.fin(), "estricto")[1])

    def test_limite_inclusivo(self):
        self.assertFalse(evaluar(self.fin(1500), "banco")[1])
        self.assertTrue(evaluar(self.fin(1501), "banco")[1])

    def test_invalida_y_reinicio_siempre_fatales(self):
        for k in ("tramas_invalidas", "reinicios"):
            f = self.fin(0)
            f[k] = 1
            for p in ("estricto", "banco"):
                self.assertTrue(evaluar(f, p)[1])

    def test_contadores_incoherentes(self):
        for f in (self.fin(0, 1), self.fin(-1), self.fin(30001)):
            self.assertTrue(evaluar(f, "banco")[1])

    def test_no_fabricar_contadores_banco(self):
        self.assertTrue(evaluar({}, "banco", 30000)[1])


if __name__ == "__main__":
    unittest.main()
