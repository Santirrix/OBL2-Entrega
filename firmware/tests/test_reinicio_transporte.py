"""Reproduce C0+$H de la captura real; tolerancia limitada a H tras reset esperado."""
from pathlib import Path
import sys,unittest
fw=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(fw.parent/'banco_pruebas_estudiantes/banco_pruebas'))
from banco_lib.protocolo import armar,parsear,ErrorTrama
from transporte_r26_wokwi import SerieR26
V='0.10.5-eq2'
class Serie:
    def __init__(self,b):self.d=bytearray(b);self.t=0
    def read(self,n):self.t+=.02;b=self.d[:3];del self.d[:3];return bytes(b)
def tr(b):
    s=Serie(b);return SerieR26(s,parsear,V,lambda:s.t,lambda dt:None)

class Prueba(unittest.TestCase):
    def test_prefijo_c0_en_h_y_registro_crudo(self):
        b=b'\xc0'+armar('H',1,'GRUPO-A-C-O',V);t=tr(b);t.fase='reinicio esperado'
        tipo,c=t.esperar(lambda tipo,c:tipo=='H',ruido_reinicio=True)
        self.assertEqual((tipo,c['fw']),('H',V));self.assertEqual(bytes(t.raw),b)
        self.assertEqual(t.ruido_reinicio,[dict(fase='reinicio esperado',hex='C0',offset_rx=0,trama='H')])
        self.assertEqual(t.tramas,[(tipo,c)])
    def test_h_limpia_sin_ruido(self):
        t=tr(armar('H',1,'GRUPO-A-C-O',V));t.esperar(lambda tipo,c:tipo=='H',ruido_reinicio=True)
        self.assertEqual(t.ruido_reinicio,[])
    def test_sin_ventana_de_reinicio_falla(self):
        with self.assertRaises(UnicodeDecodeError):tr(b'\xc0'+armar('H',1,'GRUPO-A-C-O',V)).esperar(lambda *x:True)
    def test_checksum_h_invalido_falla(self):
        t=tr(b'\xc0'+armar('H',1,'GRUPO-A-C-O',V).replace(b'*65',b'*00'))
        with self.assertRaisesRegex(ErrorTrama,'checksum'):t.esperar(lambda *x:True,ruido_reinicio=True)
        self.assertEqual(t.tramas,[]);self.assertEqual(t.ruido_reinicio,[])
    def test_binario_dentro_h_falla(self):
        b=armar('H',1,'GRUPO-A-C-O',V);t=tr(b[:5]+b'\xc0'+b[5:])
        with self.assertRaises(UnicodeDecodeError):t.esperar(lambda *x:True,ruido_reinicio=True)
    def test_prefijo_ascii_no_se_descarta(self):
        t=tr(b'X'+armar('H',1,'GRUPO-A-C-O',V))
        with self.assertRaisesRegex(ErrorTrama,'falta'):t.esperar(lambda *x:True,ruido_reinicio=True)
    def test_h_de_otro_firmware_falla(self):
        t=tr(b'\xc0'+armar('H',1,'GRUPO-A-C-O','anterior'))
        with self.assertRaisesRegex(ValueError,'HEX equivocado'):t.esperar(lambda *x:True,ruido_reinicio=True)
    def test_no_se_aplica_a_una_a(self):
        t=tr(b'\xc0'+armar('A',0,0,0,0,0,1))
        with self.assertRaisesRegex(ValueError,'solo puede preceder'):t.esperar(lambda *x:True,ruido_reinicio=True)
        self.assertEqual(t.tramas,[])

if __name__=='__main__':unittest.main()
