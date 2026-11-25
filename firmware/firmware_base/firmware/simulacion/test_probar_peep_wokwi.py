import sys,unittest
from collections import deque
from pathlib import Path
from probar_peep_wokwi import ejecutar_serie
repo=Path(sys.argv.pop(1)).resolve() if len(sys.argv)>1 else Path.cwd()
sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"))
from banco_lib.protocolo import armar,parsear
class Puerto:
 def __init__(self,fw="0.9.4-peep",vt=400):
  self.cola=deque([armar("H",1,"grupo",fw)]);self.vt=vt
 def readline(self):return self.cola.popleft() if self.cola else b""
 def write(self,b):
  t,c=parsear(b.decode())
  if t=="K":self.cola.append(armar("P",0,self.vt,200,20,150,350,100))
  if t=="S":
   self.cola.append(armar("A",c["tick"],0,0,0,0,0))
   self.cola.append(armar("L",c["tick"],"PEEP_BAJA","M",1,110,120))
  if t=="X":self.cola.append(armar("H",1,"grupo","0.9.4-peep"))
class Prueba(unittest.TestCase):
 def entrada(self):return armar("K",1,10,60)+armar("S",0,0,865,3838,10000,1)+armar("X",0,"FIN")
 def test_recoge_l_despues_ultima_a(self):
  registro=bytearray();datos=ejecutar_serie(Puerto(),self.entrada(),parsear,registro)
  self.assertIn(b"PEEP_BAJA",datos)
 def test_fw_incorrecto(self):
  with self.assertRaises(RuntimeError):ejecutar_serie(Puerto(fw="viejo"),self.entrada(),parsear,bytearray())
 def test_parametros_incorrectos(self):
  with self.assertRaises(RuntimeError):ejecutar_serie(Puerto(vt=300),self.entrada(),parsear,bytearray())
if __name__=="__main__":unittest.main()
