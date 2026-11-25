"""Regresion del transporte: K pausada, parciales y fallos estrictos, sin Wokwi."""
from pathlib import Path
import sys,unittest
fw=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(fw.parents[0]/'banco_pruebas_estudiantes/banco_pruebas'))
from banco_lib.protocolo import armar,parsear
from transporte_r26_wokwi import SerieR26

V='0.10.5-eq2';P=[400,200,20,150,350,100]
class Serie:
    def __init__(self,modo='normal'):
        self.t=0;self.modo=modo;self.d=bytearray(armar('H',1,'GRUPO-A-C-O',V));self.parcial=bytearray();self.writes=[]
    def pausa(self,dt):self.t+=dt
    def read(self,n):
        self.t+=.02;b=self.d[:3];del self.d[:3];return bytes(b)
    def write(self,b):
        self.writes.append((self.t,b))
        if self.modo=='corta':return 0
        self.parcial.extend(b)
        if b'\n' not in self.parcial:return len(b)
        t,c=parsear(self.parcial.decode('ascii'));self.parcial.clear()
        if t=='K':
            self.d.extend(armar('H',1,'GRUPO-A-C-O',V) if self.modo=='sin_p' else armar('P',0,*(P if self.modo!='perfil' else [400,200,20,150,350,50])))
            if self.modo=='invalida':self.d.extend(armar('E',0,'TRAMA_INVALIDA','cantidad=1'))
        if t=='S' and self.modo!='sin_a':self.d.extend(armar('A',c['tick']-(self.modo=='orden'),0,0,0,0,0))
        if t=='X':self.d.extend(armar('H',1,'GRUPO-A-C-O',V))
        return len(b)
def entrada():return armar('K',1,10,60)+armar('S',4,0,200,200,10000,1)+armar('X',4,'FIN')
def transporte(s):return SerieR26(s,parsear,V,lambda:s.t,s.pausa)

class Prueba(unittest.TestCase):
    def test_k_pausada_parciales_y_registro(self):
        s=Serie();tr=transporte(s);raw=tr.ejecutar(entrada(),P)
        self.assertEqual(bytes(tr.enviados),entrada());self.assertIn(armar('A',4,0,0,0,0,0),raw)
        nk=len(armar('K',1,10,60));ks=s.writes[:nk]
        self.assertTrue(all(len(b)==1 for _,b in ks));self.assertTrue(all(b[0]-a[0]>=.0019 for a,b in zip(ks,ks[1:])))
        self.assertTrue(all(len(b)>1 for _,b in s.writes[nk:]))
    def test_k_sin_p_no_aprueba_ni_envia_s(self):
        s=Serie('sin_p');tr=transporte(s)
        with self.assertRaisesRegex(TimeoutError,'K enviada; esperando P'):tr.ejecutar(entrada(),P)
        self.assertEqual(bytes(tr.enviados),armar('K',1,10,60))
    def test_a_ausente_no_se_reintenta(self):
        s=Serie('sin_a');tr=transporte(s)
        with self.assertRaisesRegex(TimeoutError,'S tick=4'):tr.ejecutar(entrada(),P)
        self.assertEqual(sum(b.startswith(b'$S,') for _,b in s.writes),1)
    def test_a_desordenada_falla(self):
        with self.assertRaisesRegex(ValueError,'A omitida'):transporte(Serie('orden')).ejecutar(entrada(),P)
    def test_perfil_incorrecto_falla(self):
        with self.assertRaisesRegex(ValueError,'Perfil incorrecto'):transporte(Serie('perfil')).ejecutar(entrada(),P)
    def test_hex_incorrecto_falla(self):
        s=Serie();s.d=bytearray(armar('H',1,'GRUPO-A-C-O','anterior'))
        with self.assertRaisesRegex(ValueError,'HEX equivocado'):transporte(s).ejecutar(entrada(),P)
    def test_write_corto_falla(self):
        with self.assertRaisesRegex(OSError,'Escritura serie incompleta'):transporte(Serie('corta')).ejecutar(entrada(),P)
    def test_rechazo_del_firmware_no_se_oculta(self):
        raw=transporte(Serie('invalida')).ejecutar(entrada(),P)
        self.assertIn(armar('E',0,'TRAMA_INVALIDA','cantidad=1'),raw)

if __name__=='__main__':unittest.main()
