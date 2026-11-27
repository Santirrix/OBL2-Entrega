"""Pruebas negativas del oraculo, con sensores fabricados desde el contrato."""
import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulacion"))
from verificar_fio2 import analizar

CS = {"PAW_CERO_MV": 0., "O2_GANANCIA": .01, "O2_OFFSET": 0.}


def alarma(k, alta, estado, valor, limite):
    return {"tick": k, "codigo": "FIO2_ALTA" if alta else "FIO2_BAJA", "prioridad": "M" if alta else "A",
            "estado": estado, "valor": valor, "limite": limite}


def rx(t, c): return {"tipo": "rx", "trama": t, "campos": c}


def captura(n=2401, valor=lambda k: 60 if 500 <= k < 2000 else 50, alarmas=None, gas=None, contextos=()):
    rows = [{"tipo": "presentacion", "fw": "0.9.11-com"}, rx("P", {"tick": 0, "fio2_pct": 50})]
    for k in range(n):
        v = valor(k)
        rows.append({"tipo": "muestra", "k": k, "s": [0, 0, 4000, -5000 if v is None else round(v * 100), 1], "a": [0, 0, 0, 0, 0]})
    rows.extend(rx("L", c) for c in (alarmas or []))
    rows.extend(rx("L", {"tick": k, "codigo": "GAS_FALLA", "estado": int(e)}) for k, e in (gas or []))
    rows.extend(rx("D", {"tick": k, "texto": "fio2_sup=GAS_FALLA"}) for k in contextos)
    return rows + [{"tipo": "fin", "motivo": "FIN"}]


class Oraculo(unittest.TestCase):
    def test_alta_y_baja(self):
        for alta in (True, False):
            eventos = [alarma(1500, alta, 1, 60 if alta else 40, 55 if alta else 45),
                       alarma(2200, alta, 0, 50, 53 if alta else 47)]
            r = analizar(captura(valor=lambda k: (60 if alta else 40) if 500 <= k < 2000 else 50, alarmas=eventos), CS)
            self.assertTrue(r["ok"], r)

    def test_faltante_duplicado_tick_y_prioridad(self):
        eventos = [alarma(1500, True, 1, 60, 55), alarma(2200, True, 0, 50, 53)]
        for lista in (eventos[:1], eventos + eventos[:1], [dict(eventos[0], tick=1499), eventos[1]],
                      [dict(eventos[0], prioridad="A"), eventos[1]]):
            self.assertFalse(analizar(captura(alarmas=lista), CS)["ok"])

    def test_no_usa_valor_redondeado_para_activar(self):
        rows = captura(n=1601, valor=lambda k: 55.01 if k >= 500 else 50)
        r = analizar(rows, CS)
        self.assertEqual(r["esperadas"], [alarma(1500, True, 1, 55, 55)])
        self.assertFalse(r["ok"])  # firmware silencioso seria incorrecto

    def test_arranque_no_inhibe_indefinidamente(self):
        r = analizar(captura(n=7100, valor=lambda k: 40), CS)
        self.assertEqual(r["habilitaciones"], [6000])
        self.assertEqual(r["esperadas"], [alarma(7000, False, 1, 40, 45)])

    def test_dato_invalido_interrumpe_persistencia(self):
        r = analizar(captura(n=2400, valor=lambda k: None if 1200 <= k < 1250 else (60 if k >= 500 else 50)), CS)
        self.assertEqual(r["esperadas"], [alarma(2250, True, 1, 60, 55)])

    def test_supresion_exige_contexto_y_reinicia_persistencia(self):
        eventos = [alarma(1500, True, 1, 60, 55), alarma(1600, True, 0, None, 55),
                   alarma(3000, True, 1, 60, 55)]
        rows = captura(n=3100, valor=lambda k: None if k == 1600 else (60 if k >= 500 else 50),
                       alarmas=eventos, gas=[(1600, True), (2000, False)], contextos=[1600])
        r = analizar(rows, CS)
        self.assertTrue(r["ok"], r)
        sin_contexto = [x for x in rows if not (x["tipo"] == "rx" and x["trama"] == "D")]
        self.assertFalse(analizar(sin_contexto, CS)["ok"])

    def test_sin_muestras_o_captura_incompleta(self):
        rows = captura()
        self.assertFalse(analizar([x for x in rows if x["tipo"] != "muestra"], CS)["ok"])
        self.assertFalse(analizar(rows[:-1], CS)["ok"])

    def test_cambio_consigna_rearma_plazo_y_no_resuelve_activa_al_instante(self):
        rows = captura(n=2101, valor=lambda k: 60 if k >= 500 else 50)
        rows += [rx("P", {"tick": 1800, "fio2_pct": 70})]
        r = analizar(rows, CS)
        self.assertEqual(r["esperadas"], [alarma(1500, True, 1, 60, 55), alarma(2000, True, 0, 60, 73)])


if __name__ == "__main__": unittest.main()
