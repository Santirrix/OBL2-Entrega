import copy,json,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"simulacion"))
from ensayo_com import verificar

class Verificador(unittest.TestCase):
    def datos(self):
        r=[]
        for k in range(2800):
            r.append({"tipo":"muestra","k":k,"s":[0,865,3840,50000,1],"a":[0,0,1,51,int(600<=k<1400)]})
        for k,e,valor in ((600,1,1500),(1400,0,0)):
            r.extend([{"tipo":"rx","trama":"L","campos":{"tick":k,"codigo":"COM_FALLA","prioridad":"A","estado":e,"valor":valor,"limite":1500}},
                      {"tipo":"rx","trama":"D","campos":{"tick":k,"texto":"C=6500 h=5000 q=0 s=0 a=1" if e else "C=14500 h=14500 q=3 s=1 a=0"}}])
        return r
    def v(self,r):
        with TemporaryDirectory() as d:
            p=Path(d)/"cap.jsonl";p.write_text("\n".join(json.dumps(x) for x in r));return verificar(p)
    def test_correcto(self):self.assertTrue(self.v(self.datos())["ok"])
    def test_timeout_prematuro(self):
        r=self.datos();r[-3]["campos"]["texto"]="C=6499 h=5000 q=0 s=0 a=1";self.assertFalse(self.v(r)["ok"])
    def test_sin_resincronizar(self):
        r=self.datos();r[-1]["campos"]["texto"]="C=14500 h=14500 q=3 s=0 a=0";self.assertFalse(self.v(r)["ok"])
    def test_dos_heartbeats(self):
        r=self.datos();r[-1]["campos"]["texto"]="C=14500 h=14500 q=2 s=1 a=0";self.assertFalse(self.v(r)["ok"])
    def test_buzzer(self):
        r=self.datos();r[700]["a"][4]=0;self.assertFalse(self.v(r)["ok"])
    def test_captura_incompleta(self):self.assertFalse(self.v(self.datos()[1:])["ok"])
if __name__=="__main__":unittest.main()
