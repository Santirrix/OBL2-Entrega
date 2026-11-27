import json,unittest
from unittest.mock import patch
from pathlib import Path
from verificar_paw_baja import verificar
class Prueba(unittest.TestCase):
 def rows(self):
  return [{"tipo":"presentacion","fw":"0.9.11-com"},
   {"tipo":"rx","trama":"L","campos":{"tick":6030,"codigo":"PAW_BAJA","prioridad":"A","estado":1}},
   {"tipo":"rx","trama":"L","campos":{"tick":9500,"codigo":"PAW_BAJA","prioridad":"A","estado":0}},
   {"tipo":"fin","motivo":"FIN","tramas_invalidas":0,"a_atrasadas":0,"reinicios":0}]
 def v(self,rows,start=60):
  with patch.object(Path,"read_text",return_value="\n".join(json.dumps(r) for r in rows)):
   return verificar(Path("banco.jsonl"),start)
 def test_correcta(self):self.assertTrue(self.v(self.rows())["ok"])
 def test_tarde(self):
  r=self.rows();r[1]["campos"]["tick"]=6301;self.assertFalse(self.v(r)["ok"])
 def test_sin_resolucion(self):self.assertFalse(self.v(self.rows()[:2]+self.rows()[3:])["ok"])
 def test_falso_positivo(self):self.assertFalse(self.v(self.rows(),None)["ok"])
 def test_interrumpida(self):self.assertFalse(self.v(self.rows()[:-1])["ok"])
 def test_reinicio(self):
  r=self.rows();r[-1]["reinicios"]=1;self.assertFalse(self.v(r)["ok"])
if __name__=="__main__":unittest.main()
