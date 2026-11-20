"""Regresiones del verificador: rechaza cero, ensayo ausente y falta de recuperacion."""
import json
from io import StringIO
import unittest
from unittest.mock import patch

from verificar_saturacion import verificar


class VerificadorTest(unittest.TestCase):
    def datos(self):
        return [
            {"tipo": "presentacion", "fw": "0.9-control-aj4"},
            {"tipo": "inyeccion_saturacion", "k": 15, "dp_inyectado": -30000,
             "fase_observada": "E", "tick_fase": 12},
            {"tipo": "tick", "k": 15, "s": [-30000, 0, 0, 0, 1]},
            *[{"tipo": "rx", "trama": "R", "campos": {
                "tick": k, "vti_ml": 400, "vte_ml": None if k == 20 else 399}}
              for k in (10, 20, 30, 40)],
            {"tipo": "fin", "motivo": "FIN", "ticks": 100,
             "plazos_vencidos": 0, "tramas_invalidas": 0, "reinicios": 0},
        ]

    def revisar(self, datos):
        contenido = "\n".join(json.dumps(d) for d in datos)
        with patch("pathlib.Path.open", return_value=StringIO(contenido)):
            return verificar("captura.jsonl")

    def test_acepta_vacio_y_recuperacion(self):
        self.assertTrue(self.revisar(self.datos())["ok"])

    def test_rechaza_cero_en_lugar_de_vacio(self):
        datos = self.datos()
        datos[4]["campos"]["vte_ml"] = 0
        self.assertFalse(self.revisar(datos)["ok"])

    def test_rechaza_ensayo_sin_inyeccion(self):
        datos = [d for d in self.datos() if d["tipo"] != "inyeccion_saturacion"]
        self.assertFalse(self.revisar(datos)["ok"])

    def test_rechaza_falta_de_recuperacion(self):
        datos = self.datos()
        datos[5]["campos"]["vte_ml"] = None
        self.assertFalse(self.revisar(datos)["ok"])

    def test_rechaza_s_sin_saturacion(self):
        datos = self.datos()
        datos[2]["s"][0] = -29999
        self.assertFalse(self.revisar(datos)["ok"])


if __name__ == "__main__":
    unittest.main()
