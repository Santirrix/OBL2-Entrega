"""Regresion de transporte, incluyendo una A perdida como en la captura real."""
import json,sys,unittest
from pathlib import Path
from collections import deque
from tempfile import TemporaryDirectory
repo=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path('.').resolve();sys.argv=[sys.argv[0]]
sys.path.insert(0,str(repo/'banco_pruebas_estudiantes/banco_pruebas'))
fw=Path(__file__).resolve().parents[1];sys.path.insert(0,str(fw/'simulacion'))
from banco_lib.protocolo import armar,parsear
from recepcion_com_wokwi import RecepcionCom
from ensayo_com import verificar

class Reloj:
    def __init__(self):self.t=0
    def __call__(self):return self.t
class Serie:
    def __init__(self,c):self.c=c;self.d=deque();self.corto=False;self.escritos=[]
    def write(self,b):self.escritos.append(b);return len(b)-1 if self.corto else len(b)
    def readline(self):self.c.t+=.02;return self.d.popleft() if self.d else b''

class Recepcion(unittest.TestCase):
    def setUp(self):self.c=Reloj();self.s=Serie(self.c);self.e=RecepcionCom(self.s,parsear,self.c)
    def enviar(self,k):
        self.e.muestras[k]={'a':None,'a_recibida':False};self.e.escribir(armar('S',k,0,865,3840,50000,1))
    def test_linea_partida_no_se_descarta(self):
        self.enviar(0);a=armar('A',0,0,0,1,51,0);self.s.d.extend([a[:5],a[5:]])
        self.assertEqual(self.e.esperar_a(0,.1)['tick'],0);self.assertEqual(self.e.invalidas,0)
    def test_faltante_y_tardia_no_se_convierten_en_exito(self):
        self.enviar(0);self.assertIsNone(self.e.esperar_a(0,.1));self.enviar(1)
        self.s.d.extend([armar('A',0,0,0,1,51,0),armar('A',1,0,0,1,51,0)])
        self.assertEqual(self.e.esperar_a(1,.1)['tick'],1)
        self.assertEqual(self.e.vencidas,{0});self.assertEqual(self.e.tardias,{0});self.assertFalse(self.e.muestras[0]['a_recibida'])
    def test_no_reenvia_y_registra_tx(self):
        self.enviar(0);self.e.esperar_a(0,.1);self.assertEqual(self.e.tx.count(b'$S,'),1)
    def test_futuro_y_duplicado(self):
        self.enviar(0);self.s.d.append(armar('A',1,0,0,1,51,0))
        with self.assertRaises(RuntimeError):self.e.leer_trama()
    def test_crc_invalida(self):
        self.enviar(0);self.s.d.append(b'$A,0,0,0,1,51,0*00\n')
        with self.assertRaises(Exception):self.e.leer_trama()
        self.assertEqual(self.e.invalidas,1)
    def test_evento_invalido_fatal(self):
        self.enviar(0);self.s.d.append(armar('E',1,'TRAMA_INVALIDA','cantidad=1'))
        with self.assertRaises(RuntimeError):self.e.leer_trama()
        self.assertEqual(self.e.invalidas,1)
    def test_silencio_dos_segundos(self):
        self.enviar(0)
        with self.assertRaises(TimeoutError):
            for _ in range(30):self.e.esperar_a(0,.1)
    def test_escritura_incompleta(self):
        self.s.corto=True
        with self.assertRaises(IOError):self.enviar(0)
    def test_h_de_cierre_no_es_reinicio(self):
        self.enviar(0);self.e.escribir(armar('X',0,'FIN'));self.s.d.append(armar('H',1,'GRUPO-A-C-O','0.9.11-com'))
        self.e.hasta(lambda t,c:t=='H');self.assertEqual(self.e.reinicios,0)
    def test_reinicio_durante_sesion_fatal(self):
        self.e.escribir(armar('K',1,10,60));self.enviar(0);self.s.d.append(armar('H',1,'GRUPO-A-C-O','0.9.11-com'))
        with self.assertRaises(RuntimeError):self.e.leer_trama()
    def test_orden_L_A(self):
        self.enviar(0);self.s.d.extend([armar('L',0,'COM_FALLA','A',1,1500,1500),armar('A',0,0,0,1,51,1)])
        self.e.leer_trama()
        with self.assertRaises(RuntimeError):self.e.leer_trama()
    def test_sincroniza_sesion_anterior_sin_contar_sus_A(self):
        self.s.d.extend([armar('A',40,0,0,1,51,0),armar('D',40,'C=41026 h=41026 q=3 s=1 a=0'),armar('H',1,'GRUPO-A-C-O','0.9.11-com')])
        self.e.sincronizar(armar)
        self.assertEqual(self.e.tx,armar('X',0,'RESYNC'))
        self.assertEqual(self.e.recibidas,set());self.assertIsNone(self.e.ultimo_a)
        self.assertTrue(all(r['fase']=='sincronizacion' for r in self.e.rows if r['tipo'] in ('rx','tx')))
        self.enviar(0);self.s.d.append(armar('A',0,0,0,1,51,0))
        self.assertEqual(self.e.esperar_a(0,.1)['tick'],0)
    def test_sincronizacion_no_oculta_checksum_invalido(self):
        self.s.d.append(b'$A,40,0,0,1,51,0*00\n')
        with self.assertRaises(Exception):self.e.sincronizar(armar)
        self.assertEqual(self.e.invalidas,1);self.assertFalse(self.e.sincronizando)
    def test_sin_H_no_inicia_sesion(self):
        with self.assertRaises(TimeoutError):self.e.sincronizar(armar,.1)
        self.assertNotIn(b'$K,',self.e.tx);self.assertFalse(self.e.sincronizando)
    def test_sincronizar_no_interrumpe_caso_en_marcha(self):
        self.enviar(0)
        with self.assertRaises(RuntimeError):self.e.sincronizar(armar)
    def test_envio_espaciado_mantiene_trama_y_numero_de_tick(self):
        pausas=[]
        def dormir(t):pausas.append(t);self.c.t+=t
        e=RecepcionCom(self.s,parsear,self.c,pausa_byte=.001,dormir=dormir)
        b=armar('S',371,0,865,3838,50374,1);e.escribir(b)
        self.assertEqual(b''.join(self.s.escritos),b)
        self.assertTrue(all(len(x)==1 for x in self.s.escritos))
        self.assertEqual(pausas,[.001]*(len(b)-1))
        self.assertEqual(e.rows[-1]['bytes_escritos'],len(b))
        self.assertEqual(e.rows[-1]['bytes_planificados'],len(b))
        self.assertAlmostEqual(e.rows[-1]['fin_host_s']-e.rows[-1]['inicio_host_s'],.001*(len(b)-1))
    def test_fallo_en_byte_no_reenvia_el_prefijo(self):
        self.s.corto=True
        e=RecepcionCom(self.s,parsear,self.c,pausa_byte=.001,dormir=lambda _:None)
        with self.assertRaises(IOError):e.escribir(armar('S',0,0,865,3838,50374,1))
        self.assertEqual(len(self.s.escritos),1);self.assertEqual(e.rows[-1]['bytes_escritos'],0)
    def test_pausa_por_byte_invalida(self):
        with self.assertRaises(ValueError):RecepcionCom(self.s,parsear,pausa_byte=-1)

class Criterios(unittest.TestCase):
    def cap(self,n,perfil,previos=False):
        r=[{'tipo':'rx','trama':'H','campos':{'fw':'0.9.11-com'}}]
        if previos:r.append({'tipo':'rx','fase':'sincronizacion','trama':'L','campos':{'tick':40,'codigo':'COM_FALLA','prioridad':'A','estado':1,'valor':1500,'limite':1500}})
        for k in range(2800):r.append({'tipo':'muestra','k':k,'s':[0,865,3840,50000,1],'a':None if k<n else [0,0,1,51,int(600<=k<1400)],'a_recibida':k>=n})
        for k,e,v in ((600,1,1500),(1400,0,0)):
            r.extend([{'tipo':'rx','trama':'L','campos':{'tick':k,'codigo':'COM_FALLA','prioridad':'A','estado':e,'valor':v,'limite':1500}},
                      {'tipo':'rx','trama':'D','campos':{'tick':k,'texto':'C=6500 h=5000 q=0 s=0 a=1' if e else 'C=14500 h=14500 q=3 s=1 a=0'}}])
        r.append({'tipo':'fin','motivo':'FIN','ticks':2800,'plazos_vencidos':n,'a_atrasadas':0,'tramas_invalidas':0,'reinicios':0})
        with TemporaryDirectory() as d:
            p=Path(d)/'c.jsonl';p.write_text('\n'.join(json.dumps(x) for x in r));return verificar(p,perfil)
    def test_un_faltante_banco_explicito(self):self.assertTrue(self.cap(1,'banco')['ok'])
    def test_un_faltante_estricto_falla(self):self.assertFalse(self.cap(1,'estricto')['ok'])
    def test_exactamente_cinco_por_ciento(self):self.assertTrue(self.cap(140,'banco')['ok'])
    def test_mas_de_cinco_falla(self):self.assertFalse(self.cap(141,'banco')['ok'])
    def test_sin_perfil_no_oculta_faltantes(self):self.assertFalse(self.cap(1,None)['ok'])
    def test_alarmas_previas_se_conservan_sin_mezclar_sesiones(self):self.assertTrue(self.cap(0,'estricto',True)['ok'])
if __name__=='__main__':unittest.main()
