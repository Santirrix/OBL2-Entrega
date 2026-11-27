"""El verificador debe rechazar perdida de L, buzzer incorrecto o reinicios."""
import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"simulacion"))
from verificar_alimentacion import analizar


def rows(watchdog=False):
    r=[{"tipo":"presentacion","fw":"0.9.11-com"}]
    if watchdog:r.append({"tipo":"rx","trama":"E","campos":{"tick":0,"codigo":"WATCHDOG"}})
    for k in range(300):
        r.append({"tipo":"muestra","k":k,"s":[0,865,3800,50000,2 if 50<=k<100 else 255],
                  "a":[0,0,0,51,int(watchdog or 60<=k<200)]})
    for k,estado,valor in ((60,1,0),(200,0,1)):
        r.append({"tipo":"rx","trama":"L","campos":{"tick":k,"codigo":"ALIM_FALLA","prioridad":"A","estado":estado,"valor":valor,"limite":1}})
    return r+[{"tipo":"fin","motivo":"FIN"}]


class Oraculo(unittest.TestCase):
    def test_correcto_y_bit0(self): self.assertTrue(analizar(rows())["ok"])
    def test_faltan_alarmas(self):
        self.assertFalse(analizar([r for r in rows() if r["tipo"]!="rx"])["ok"])
    def test_buzzer_no_se_activa_o_se_apaga_antes(self):
        for k,v in ((60,0),(199,0),(200,1)):
            r=rows();next(x for x in r if x.get("k")==k)["a"][4]=v
            self.assertFalse(analizar(r)["ok"])
    def test_prioridad_tick_valor_limite(self):
        for llave,valor in (("prioridad","M"),("tick",59),("valor",2),("limite",0)):
            r=rows();r[-3]["campos"][llave]=valor
            self.assertFalse(analizar(r)["ok"])
    def test_watchdog_no_se_borra_al_resolver_alim(self):
        self.assertTrue(analizar(rows(True),True)["ok"])
        self.assertFalse(analizar(rows(True))["ok"])
        r=rows(True);next(x for x in r if x.get("k")==200)["a"][4]=0
        self.assertFalse(analizar(r,True)["ok"])
    def test_captura_incompleta(self):
        self.assertFalse(analizar(rows()[:-1])["ok"])
        self.assertFalse(analizar([r for r in rows() if r.get("k")!=25])["ok"])


if __name__=="__main__":unittest.main()
