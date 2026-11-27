import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from verificar_r26 import verificar_banco

if len(sys.argv)<2 or not Path(sys.argv[1]).is_file():
    # Necesita la captura Wokwi de aspiracion que le pasa probar_r2_r6.py; bajo pytest sin captura se omite.
    raise unittest.SkipTest('uso: python test_verificar_r26.py <captura aspiracion .jsonl>')
fixture=Path(sys.argv.pop(1))
original=[json.loads(l) for l in fixture.read_text(encoding='utf-8-sig').splitlines()]

class Rechazos(unittest.TestCase):
    def comprobar(self,cambiar,esperado=False):
        r=copy.deepcopy(original);cambiar(r)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'captura.jsonl';p.write_text('\n'.join(json.dumps(x) for x in r),encoding='utf-8')
            self.assertEqual(verificar_banco(p,'aspiracion',[100,60,10,100,350,21])['ok'],esperado)
    def test_captura_real_aceptada(self):self.comprobar(lambda r:None,True)
    def test_hex_equivocado(self):self.comprobar(lambda r:next(x for x in r if x['tipo']=='presentacion').update(fw='0.10.2-mix'))
    def test_sin_fin(self):self.comprobar(lambda r:r.pop())
    def test_vte_numerico_compensado(self):
        self.comprobar(lambda r:next(x for x in r if x.get('trama')=='R' and x['campos']['vte_ml'] is None)['campos'].update(vte_ml=1))
    def test_aspiracion_no_constante(self):self.comprobar(lambda r:next(x for x in r if x['tipo']=='tick' and x['k']==6100)['verdad'].update(q_fuga=10))
    def test_atraso_durante_aspiracion(self):
        def cambiar(r):
            next(x for x in r if x['tipo']=='tick' and x['k']==6100)['a_recibida']=False
            r[-1].update(plazos_vencidos=1,a_atrasadas=1)
        self.comprobar(cambiar)
    def test_evento_tecnico(self):self.comprobar(lambda r:r.insert(-1,dict(tipo='rx',trama='E',campos=dict(codigo='SENSOR_FALLA'))))

if __name__=='__main__':unittest.main()
