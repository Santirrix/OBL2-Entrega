import sys,unittest
from pathlib import Path
repo=Path(sys.argv.pop(1)).resolve() if len(sys.argv)>1 else Path.cwd()
sys.path.insert(0,str(repo/"banco_pruebas_estudiantes/banco_pruebas"))
from banco_lib.protocolo import parsear,ErrorTrama
class Prueba(unittest.TestCase):
 def test_no_ocultar_corrupcion(self):
  with self.assertRaises(ErrorTrama):parsear("$A,973078791,44,37,108,37,0*75\n")
if __name__=="__main__":unittest.main()
