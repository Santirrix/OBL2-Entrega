import unittest
from probar_apnea_wokwi import ValidarPerfil
class Prueba(unittest.TestCase):
 def test_correcto(self):
  v=ValidarPerfil("en_marcha");v("D",{"texto":"seq_fault=1 from=1000 to=1800"});v("A",{"tick":0});self.assertTrue(v.visto)
 def test_firmware_normal_rechazado(self):
  with self.assertRaises(RuntimeError):ValidarPerfil("en_marcha")("D",{"texto":"seq_fault=0"})
 def test_otra_ventana_rechazada(self):
  with self.assertRaises(RuntimeError):ValidarPerfil("en_marcha")("D",{"texto":"seq_fault=1 from=0 to=800"})
 def test_falta_identificacion(self):
  with self.assertRaises(RuntimeError):ValidarPerfil("en_marcha")("A",{"tick":0})
 def test_llenado_normal(self):
  v=ValidarPerfil("llenado");v("D",{"texto":"seq_fault=0"});v("A",{"tick":0});self.assertTrue(v.visto)
if __name__=="__main__":unittest.main()
