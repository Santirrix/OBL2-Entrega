from io import StringIO
import json
from unittest.mock import patch
import unittest

from verificar_paw_alta import verificar


class PawVerificadorTest(unittest.TestCase):
    def datos(self):
        ds=[{"tipo":"presentacion","fw":"0.9.11-com"},
            {"tipo":"rx","trama":"P","campos":{"tick":0,"vt_ml":400,"fr_x10":200,
             "ie_x10":20,"peep_x10":150,"plim_x10":350,"fio2_pct":100}}]
        for tick,corte in ((300,1),(600,1),(900,0),(1200,0)):
            ds += [{"tipo":"rx","trama":"R","campos":{"tick":tick,"ppico_x10":340}},
                   {"tipo":"rx","trama":"D","campos":{"tick":tick,"texto":
                    f"prev=1 corte={corte} fin={4 if corte else 1} pulso=1 autopeep=0 cont=1"}}]
        ds += [{"tipo":"rx","trama":"L","campos":{"tick":tick,"codigo":"PAW_ALTA",
                "prioridad":"A","estado":estado,"valor":340,"limite":350}}
               for tick,estado in ((600,1),(1200,0))]
        ds.append({"tipo":"fin","motivo":"FIN","tramas_invalidas":0,"reinicios":0})
        return ds

    def revisar(self,datos):
        with patch("pathlib.Path.open",return_value=StringIO("\n".join(map(json.dumps,datos)))):
            return verificar("captura.jsonl","recuperacion")

    def test_dos_y_dos(self):self.assertTrue(self.revisar(self.datos())["ok"])

    def test_activacion_anticipada_rechazada(self):
        d=self.datos();d[-3]["campos"]["tick"]=300
        self.assertFalse(self.revisar(d)["ok"])

    def test_resolucion_anticipada_rechazada(self):
        d=self.datos();d[-2]["campos"]["tick"]=900
        self.assertFalse(self.revisar(d)["ok"])

    def test_sin_l_rechazado(self):
        self.assertFalse(self.revisar([x for x in self.datos() if x.get("trama")!="L"])["ok"])

    def test_activacion_repetida_rechazada(self):
        d=self.datos();d.insert(-1,d[-3].copy())
        self.assertFalse(self.revisar(d)["ok"])

    def test_prioridad_incorrecta_rechazada(self):
        d=self.datos();d[-3]["campos"]["prioridad"]="M"
        self.assertFalse(self.revisar(d)["ok"])

    def test_ciclo_invalido_no_debe_completar_dos(self):
        d=self.datos();d[5]["campos"]["texto"]=d[5]["campos"]["texto"].replace("cont=1","cont=0")
        self.assertFalse(self.revisar(d)["ok"])


if __name__=="__main__":unittest.main()
