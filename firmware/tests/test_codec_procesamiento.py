import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'simulacion'))
from protocolo_procesamiento import armar,parsear,Decodificador,Cliente,crc16,PARAMETROS
class Codec(unittest.TestCase):
    def test_crc(self):self.assertEqual(crc16(b'123456789'),0x29b1)
    def test_vacio(self):
        c=parsear(armar('D','R,499,250,,150,400,,200,21')).campos
        self.assertIsNone(c['meseta_x10']);self.assertIsNone(c['vte_ml']);self.assertEqual(c['vti_ml'],400)
    def test_fragmentos(self):
        s=armar('S',4,0,400,200,20,150,350,100,0,0);d=Decodificador();r=[]
        for b in s:r+=d.recibir(bytes([b]))
        self.assertEqual(len(r),1);self.assertEqual(r[0].campos['id'],4)
    def test_corrupcion_recuperacion(self):
        s=armar('S',4,0,400,200,20,150,350,100,0,0);bad=bytearray(s);bad[7]^=1;d=Decodificador()
        r=d.recibir(bytes(bad)+s);self.assertEqual(len(r),1);self.assertGreater(d.invalidas,0)
    def test_11_alarmas(self):
        from protocolo_procesamiento import ALARMAS
        for c in ALARMAS:self.assertEqual(parsear(armar('D',f'L,100,{c},A,1,,')).campos['codigo'],c)
    def test_cliente(self):
        reloj=[0.];c=Cliente(lambda:reloj[0]);s=armar('S',4,0,400,200,20,150,350,100,3,0)
        self.assertEqual(parsear(c.observar(s)).tipo,'B');self.assertTrue(c.alarmas['PAW_ALTA'])
        req=c.cambiar([410,200,20,150,350,100]);self.assertEqual(c.reintentar(),req)
        c.observar(armar('K',4,1,410,200,20,150,350,100,3,0));self.assertIsNone(c.pendiente);self.assertEqual(c.parametros['vt_ml'],410)
        reloj[0]=1
        with self.assertRaises(ValueError):c.cambiar([400,200,20,150,350,100])
    def test_perdida_no_es_rechazo(self):
        reloj=[0.];c=Cliente(lambda:reloj[0]);c.observar(armar('S',4,0,400,200,20,150,350,100,0,0));c.cambiar([410,200,20,150,350,100]);reloj[0]=3
        with self.assertRaises(TimeoutError):c.reintentar()
        self.assertIsNotNone(c.pendiente)
    def test_apagado(self):
        c=Cliente();c.observar(armar('S',4,0,400,200,20,150,350,100,0,8));self.assertEqual(parsear(c.apagado('Q')).tipo,'Q')
        with self.assertRaises(ValueError):c.apagado('F')
        c.observar(armar('S',5,0,400,200,20,150,350,100,0,24));self.assertEqual(parsear(c.apagado('F')).tipo,'F')
    def test_confirmacion_presion(self):
        c=Cliente();c.observar(armar('S',4,0,400,200,20,150,350,100,0,0))
        with self.assertRaises(ValueError):c.cambiar([400,200,20,150,400,100])
        self.assertEqual(parsear(c.cambiar([400,200,20,150,400,100],confirmar_presion_alta=True)).tipo,'C')
        with self.assertRaises(ValueError):c.observar(armar('K',4,1,400,200,20,150,350,100,0,0))
if __name__=='__main__':unittest.main()
