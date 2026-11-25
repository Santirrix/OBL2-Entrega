import sys,unittest
from pathlib import Path
from collections import deque
fw=Path(__file__).resolve().parents[1];sys.path.insert(0,str(fw/"simulacion"))
repo=Path(sys.argv.pop(1)).resolve() if len(sys.argv)>1 else Path.cwd();sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"))
from banco_lib.protocolo import armar,parsear,ErrorTrama
from ensayo_gases import Enlace
class Prueba(unittest.TestCase):
 def enlace(self,frames):
  q=deque(frames);return Enlace(lambda:q.popleft(),lambda b:None,parsear,bytearray(),[])
 def test_normal(self):
  e=self.enlace([armar("H",1,"grupo","0.9.11-com"),armar("D",0,"seq_fault=0"),armar("A",0,0,0,0,51,0)])
  e.hasta(lambda t,c:t=="A");self.assertTrue(e.normal)
 def test_hex_anterior(self):
  with self.assertRaises(RuntimeError):self.enlace([armar("H",1,"grupo","0.9.7.1-apnea")]).hasta(lambda t,c:t=="H")
 def test_inyeccion_rechazada(self):
  with self.assertRaises(RuntimeError):self.enlace([armar("D",0,"seq_fault=1 from=1000 to=1800")]).hasta(lambda t,c:t=="D")
 def test_identificacion_ausente(self):
  with self.assertRaises(RuntimeError):self.enlace([armar("A",0,0,0,0,51,0)]).hasta(lambda t,c:t=="A")
 def test_corrupcion_no_ocultada(self):
  with self.assertRaises(ErrorTrama):self.enlace([b"$A,973078791,44,37,108,37,0*75\n"]).hasta(lambda t,c:t=="A")
if __name__=="__main__":unittest.main()
