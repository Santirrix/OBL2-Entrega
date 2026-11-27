import json,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'simulacion'))
from analizar_usb_com import analizar

class Analisis(unittest.TestCase):
    def caso(self,u=131,v=10,e=0,p=0,a=False):
        rows=[{'tipo':'rx','trama':'D','host_s':1,'campos':{'tick':223,'texto':'U=00000064 N=0014 V=000A E=0000 X=1234 P=0'}},
              {'tipo':'muestra','k':224,'a_recibida':False},
              {'tipo':'tx','trama':'S','fin_host_s':2,'bytes_escritos':31,'campos':{'tick':224,'dp':-17,'paw_mv':865,'pres_mv':3838,'o2_uv':50374,'din':1}}]
        if a:rows.append({'tipo':'rx','trama':'A','campos':{'tick':224}})
        rows.extend([{'tipo':'rx','trama':'D','host_s':3,'campos':{'tick':223,'texto':f'U={u:08X} N=0015 V={v:04X} E={e:04X} X=0000 P={p}'}},
                     {'tipo':'fin','motivo':'INCOMPLETA'}])
        with TemporaryDirectory() as d:
            f=Path(d)/'cap.jsonl';f.write_text('\n'.join(json.dumps(r) for r in rows));return analizar(f)
    def test_bytes_no_consumidos(self):self.assertEqual(self.caso(u=100)['clasificacion'],'menos_bytes_leidos_que_escritos')
    def test_rechazo_no_se_atribuye_a_codigo_control(self):self.assertEqual(self.caso(e=1)['clasificacion'],'parser_rechazo_entrada')
    def test_aceptada_sin_respuesta(self):self.assertEqual(self.caso(v=11)['clasificacion'],'muestra_aceptada_sin_A_observada')
    def test_linea_parcial(self):self.assertEqual(self.caso(p=31)['clasificacion'],'linea_incompleta_o_descartandose')
    def test_siempre_mantiene_ensayo_incompleto(self):
        r=self.caso();self.assertEqual(r['resultado_ensayo'],'INCOMPLETA');self.assertFalse(r['causa_fisica_identificada'])

if __name__=='__main__':unittest.main()
