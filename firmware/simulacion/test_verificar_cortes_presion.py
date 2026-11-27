"""Regresiones del clasificador de diagnosticos; no prueba una alarma L aun."""
from io import StringIO
import json
from unittest.mock import patch
import unittest

from verificar_cortes_presion import analizar_cortes


class CortesTest(unittest.TestCase):
    def revisar(self, textos, esperar=False):
        datos = [{"tipo": "presentacion", "fw": "0.9.1-presion"}]
        for i, texto in enumerate(textos, 1):
            datos += [
                {"tipo": "rx", "trama": "R", "campos": {"tick": i*300}},
                {"tipo": "rx", "trama": "D", "campos": {"tick": i*300, "texto": texto}}]
        datos.append({"tipo": "fin", "motivo": "FIN", "tramas_invalidas": 0, "reinicios": 0})
        with patch("pathlib.Path.open", return_value=StringIO("\n".join(map(json.dumps, datos)))):
            return analizar_cortes("captura.jsonl", esperar, descartar=0)

    def test_bloqueo_no_equivale_a_corte(self):
        r = self.revisar(["prev=1 corte=0 fin=1 pulso=1 autopeep=0"]*2)
        self.assertTrue(r["ok"])
        self.assertEqual(r["bloqueos_preventivos"], 2)
        self.assertEqual(r["cortes_efectivos"], 0)

    def test_dos_cortes_reales(self):
        r = self.revisar(["prev=1 corte=1 fin=4 pulso=1 autopeep=0"]*2, True)
        self.assertTrue(r["ok"])
        self.assertEqual(r["consecutivos_max"], 2)

    def test_corte_en_normal_rechazado(self):
        self.assertFalse(self.revisar(["prev=1 corte=1 fin=4 pulso=1 autopeep=0"])["ok"])

    def test_motivo_incompatible_rechazado(self):
        self.assertFalse(self.revisar(["prev=1 corte=0 fin=6 pulso=1 autopeep=0"])["ok"])

    def test_diagnostico_legacy_no_se_acepta(self):
        self.assertFalse(self.revisar(["lim=1 pulso=1 autopeep=0"])["ok"])

    def test_no_inferir_dos_cortes_de_uno_solo(self):
        self.assertFalse(self.revisar(["prev=1 corte=1 fin=4 pulso=1 autopeep=0"], True)["ok"])

    def test_diagnostico_cabe_en_trama(self):
        cuerpo = "D,4294967295,prev=1 corte=1 fin=6 pulso=1 autopeep=1 cont=1"
        self.assertLessEqual(len(cuerpo)+5, 64)  # $, *, dos digitos XOR y LF.


if __name__ == "__main__":
    unittest.main()
