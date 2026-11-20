"""Regresiones de umbrales, datos ausentes, asociacion R y referencia temporal."""
import unittest

from verificar_mediciones import (asociar_resumen, comparar, comparar_vte,
                                  inicios_ciclo, referencias_meseta)


class MedicionesTest(unittest.TestCase):
    def test_limite_vte_inclusivo(self):
        self.assertEqual(comparar_vte(464, 400)["estado"], "OK")
        self.assertEqual(comparar_vte(464.01, 400)["estado"], "FALLA")

    def test_limite_presion_inclusivo(self):
        self.assertEqual(comparar(12.4, [10], 2, .04)["estado"], "OK")
        self.assertEqual(comparar(12.41, [10], 2, .04)["estado"], "FALLA")

    def test_ausencia_no_se_ignora(self):
        self.assertEqual(comparar_vte(None, 400)["estado"], "FALTA_DATO")
        self.assertEqual(comparar_vte(0, 400)["estado"], "FALLA")

    def test_volumen_bajo_no_se_declara_aprobado(self):
        self.assertEqual(comparar_vte(50, 50)["estado"], "NO_EVALUABLE_VT_LE_50")

    def test_meseta_no_elige_solo_la_muestra_favorable(self):
        self.assertEqual(comparar(10, [7, 10], 2, .04)["estado"], "INDETERMINADO")

    def test_asociacion_por_tick_de_contenido(self):
        r = {"tick": 199, "recepcion_tick": 205}
        self.assertIs(asociar_resumen([r, {"tick": 299}], 100, 199), r)

    def test_resumen_ausente_o_duplicado_rechazado(self):
        for rs in ([], [{"tick": 199}, {"tick": 199}]):
            with self.assertRaises(ValueError):
                asociar_resumen(rs, 100, 199)

    def test_pulsos_no_son_respiraciones_separadas(self):
        valores = [1, 0, 1] + [0]*30 + [1]
        datos = [{"a": [0, 0, v, 0, 0]} for v in valores]
        self.assertEqual(inicios_ciclo(datos), [0, 33])

    def test_meseta_usa_verdad_previa_a_s(self):
        muestras, cortas = referencias_meseta(
            {"tick": 299}, {"fr_x10": 200, "ie_x10": 20},
            [{"tick": 40, "fase": "I"}, {"tick": 44, "fase": "P"}],
            {k: {"verdad": {"paw": float(k)}} for k in range(300)})
        self.assertEqual(cortas, 0)
        self.assertEqual(muestras, [(56, 55.0), (57, 56.0), (58, 57.0), (59, 58.0)])

    def test_meseta_rechaza_referencia_poco_acotada(self):
        with self.assertRaises(ValueError):
            referencias_meseta(
                {"tick": 299}, {"fr_x10": 200, "ie_x10": 20},
                [{"tick": 40, "fase": "I"}, {"tick": 48, "fase": "P"}], {})


if __name__ == "__main__":
    unittest.main()
