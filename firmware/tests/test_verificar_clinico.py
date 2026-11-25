"""El verificador rechaza CRC y actuadores inseguros; acepta cola de captura parcial."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'simulacion'))
from protocolo_procesamiento import armar
from verificar_clinico_vcd import verificar

def captura(ruta,corrupta=False,insegura=False):
 eventos=[];ids=dict(zip(('SOFT_TX','O2','AIRE','INSP','BUZZER','HOLD','FALLO_SDP'),'abcdefg'))
 def valor(t,n,v):eventos.append((round(t*1e9),str(v)+ids[n]))
 for n in ids:valor(0,n,int(n in ('SOFT_TX','HOLD')))
 valor(1.1,'INSP',1);valor(1.5,'INSP',0);valor(12,'FALLO_SDP',1);valor(12.5,'FALLO_SDP',0);valor(12.01,'BUZZER',1)
 if insegura:valor(12.1,'INSP',1)
 paquetes=[(.01,armar('D','E,0,OTRO,CLINICO_10MS')),(12.02,armar('D','E,1198,SENSOR_FALLA,ADC/O2')),
           (4.01,armar('D','L,397,ALIM_FALLA,M,1,0,1')),(6.01,armar('D','L,597,ALIM_FALLA,M,0,1,1')),
           (1.02,armar('D','E,100,OTRO,VBAT_MV=11818'))]
 for i in range(40):paquetes.append((i*.5+.07,armar('S',i+1,0,400,200,20,150,350,100,0,0)))
 for k in (350,650,950,1550,1850):paquetes.append(((k+1)*.01+.04,armar('D',f'R,{k},200,190,150,400,390,200,100')))
 for k in range(36,2000,4):
  if 1196<=k<1280:continue
  raw=armar('D',f'T,{k},150,0,0,E')
  if corrupta and k==100:raw=raw[:-1]+bytes([raw[-1]^1])
  paquetes.append(((k+1)*.01+.025,raw))
 fin=0
 for t,raw in sorted(paquetes):
  t=max(t,fin)
  for b in raw:
   for j,v in enumerate([0]+[(b>>i)&1 for i in range(8)]+[1]):valor(t+j/38400,'SOFT_TX',v)
   t+=10/38400
  fin=t
 # Byte incompleto al detener la captura, despues de todas las ventanas.
 valor(20.1999,'SOFT_TX',0)
 texto='$timescale 1 ns $end\n'+''.join(f'$var wire 1 {v} {k} $end\n' for k,v in ids.items())+'$enddefinitions $end\n'
 texto+=''.join(f'#{t}\n{v}\n' for t,v in sorted(eventos,key=lambda x:x[0]))+'#20200000000\n'
 ruta.write_text(texto,encoding='ascii')

class Verificador(unittest.TestCase):
 def ensayo(self,**kw):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'captura.vcd';captura(p,**kw);return verificar(p)
 def test_valida_y_cola(self):
  r=self.ensayo();self.assertTrue(r['ok'],r['errores']);self.assertTrue(r['byte_final_incompleto'])
 def test_crc(self):
  r=self.ensayo(corrupta=True);self.assertFalse(r['ok']);self.assertIn('CRC/encuadre de tramas UART',r['errores'])
 def test_vinsp(self):
  r=self.ensayo(insegura=True);self.assertFalse(r['ok']);self.assertIn('CRC SDP: salidas no seguras',r['errores'])
if __name__=='__main__':unittest.main()
