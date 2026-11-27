import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"simulacion"))
from verificar_gases import verificar
FW=Path(__file__).resolve().parents[1]
class Prueba(unittest.TestCase):
 def rows(self):
  r=[{"tipo":"presentacion","fw":"0.9.11-com"}]
  for k,p,a in [(0,1000,[1,0,0,51,0]),(1,1054,[1,0,0,51,0]),(2,1108,[0,1,0,51,0]),(3,1165,[0,1,0,51,0]),(4,1222,[1,0,0,51,0]),(5,1222,[1,0,0,51,0]),(6,1222,[0,1,0,51,0]),(7,1279,[0,1,0,51,0]),(8,1336,[0,1,0,51,0]),(3005,1400,[1,0,0,51,0]),(3006,1454,[1,0,0,51,0]),(3007,1508,[1,0,0,51,0])]:r.append({"tipo":"muestra","k":k,"s":[0,865,p,10000,1],"a":a})
  for k,e in [(6,1),(3007,0)]:r.append({"tipo":"rx","trama":"L","campos":{"tick":k,"codigo":"GAS_FALLA","prioridad":"A","estado":e,"valor":2,"limite":None}})
  r.append({"tipo":"fin","motivo":"FIN"});return r
 def v(self,rows):
  orig=Path.read_text
  def leer(p,*a,**kw):return "\n".join(json.dumps(r) for r in rows) if p.name=="captura.jsonl" else orig(p,*a,**kw)
  with patch.object(Path,"read_text",leer):return verificar(Path("captura.jsonl"),FW)
 def test_correcto(self):self.assertTrue(self.v(self.rows())["ok"])
 def test_no_resolver_antes(self):
  r=self.rows();r[-2]["campos"]["tick"]=8;self.assertFalse(self.v(r)["ok"])
 def test_bloqueada_fuera_sondeo(self):
  r=self.rows();next(x for x in r if x.get("k")==6)["a"]=[1,0,1,255,0];self.assertFalse(self.v(r)["ok"])
 def test_sin_fin(self):self.assertFalse(self.v(self.rows()[:-1])["ok"])
 def test_linea_erronea(self):
  r=self.rows();r[-3]["campos"]["valor"]=1;self.assertFalse(self.v(r)["ok"])
 def test_dos_lineas(self):
  r=self.rows();r[1]["a"]=[1,1,0,51,0];self.assertFalse(self.v(r)["ok"])
if __name__=="__main__":unittest.main()
