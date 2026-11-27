"""Deposito simplificado para probar GAS_FALLA con las A reales del firmware."""
import json,math,re,time
from pathlib import Path
from verificar_gases import constantes,verificar
CASOS=("o2_bloqueada","aire_bloqueada","o2_degradada","ambas")
class Enlace:
 def __init__(self,leer,escribir,parsear,raw,rows):self.leer=leer;self.escribir=escribir;self.parsear=parsear;self.raw=raw;self.rows=rows;self.normal=False
 def hasta(self,cond,seg=10):
  fin=time.monotonic()+seg
  while time.monotonic()<fin:
   linea=self.leer()
   if not linea:continue
   self.raw.extend(linea)
   t,c=self.parsear(linea.decode("ascii"));self.rows.append({"tipo":"rx","trama":t,"campos":c})
   if t=="H":
    if c["fw"]!="0.9.11-com":raise RuntimeError("HEX incorrecto: "+str(c))
    self.rows.append({"tipo":"presentacion","fw":c["fw"]})
   if t=="D" and c["texto"].startswith("seq_fault="):
    if c["texto"]!="seq_fault=0":raise RuntimeError("Desactivar inyeccion APNEA y recompilar")
    self.normal=True
   if t=="A" and not self.normal:raise RuntimeError("Falta identificacion seq_fault=0")
   if cond(t,c):return c
  raise TimeoutError("Sin respuesta del firmware")

def probar(enlace,armar,fw,salida,caso,terminar):
 cs=constantes(fw);s=(fw/"firmware_base/calibracion_sensores.h").read_text()
 def c(n):return float(re.search(r"\b"+n+r"\s*=\s*([-+\d.eE]+)f",s).group(1))
 salida.mkdir(parents=True,exist_ok=True);pres=.70;pulmon=0;ox=100;prev=[0,0,0,51,0]
 enlace.hasta(lambda t,c:t=="H",20);enlace.escribir(armar("K",1,10,60));p=enlace.hasta(lambda t,c:t=="P")
 assert [p[k] for k in ("vt_ml","fr_x10","ie_x10","peep_x10","plim_x10","fio2_pct")]==[400,200,20,150,350,100],p
 for k in range(12000):
  rai=roo=1
  if caso in ("o2_bloqueada","ambas") and 3000<=k<6000:roo=0
  if caso=="aire_bloqueada" and 3000<=k<6000:rai=0
  if caso=="o2_degradada" and 3000<=k<6000:roo=.5
  if caso=="ambas" and 3500<=k<7000:rai=0
  q=min(75,max(0,pres)*6000*.95) if prev[2] else (-min(75,pulmon*.15) if prev[3]<200 else 0)
  pulmon=max(0,pulmon+q/6)
  pres=max(0,min(.84,pres+prev[1]*cs["SUBIDA_AIRE_BAR_TICK"]*rai+prev[0]*cs["SUBIDA_O2_BAR_TICK"]*roo-max(0,q)/6000))
  paw=15
  # Mismo modelo inverso de sensor y densidad que las constantes del firmware.
  resto=(.028965-.2095*.031999)/(1-.2095);rho=(.031999*(ox/100)+resto*(1-ox/100))/.028965
  dp=round((c("DP_CERO_PA")+c("FLUJO_A")*q+c("FLUJO_B")*rho*q*abs(q))*60)
  campos=[dp,round(c("PAW_CERO_MV")+paw*44.129925),round(cs["PRES_CERO_MV"]+pres*4500),round((ox*(1+paw*98.0665/101325)-c("O2_OFFSET"))/c("O2_GANANCIA")),1]
  enlace.escribir(armar("S",k,*campos));a=enlace.hasta(lambda t,c:t in ("A","H"))
  assert a.get("tick")==k,a
  prev=[a[n] for n in ("vo2","vaire","vinsp","piloto","buzzer")]
  enlace.rows.append({"tipo":"muestra","k":k,"s":campos,"a":prev})
 enlace.escribir(armar("X",11999,"FIN"));terminar(enlace)
 enlace.rows.append({"tipo":"fin","motivo":"FIN"})
 cap=salida/"captura_gases.jsonl";cap.write_text("\n".join(json.dumps(r) for r in enlace.rows)+"\n",encoding="utf-8")
 # Validar tambien todas las tramas/longitudes y orden de alarmas respecto de A.
 ultimo=None;tam=0;maximo=0
 for linea in enlace.raw.splitlines():
  assert len(linea)+1<=64,linea
  t,campo=enlace.parsear(linea.decode())
  if t=="A":maximo=max(maximo,tam);tam=0;ultimo=campo["tick"]
  tam+=len(linea)+1
  if t=="L":assert campo["tick"]==ultimo
  if t=="E":assert campo["codigo"] not in ("WATCHDOG","TRAMA_INVALIDA")
 maximo=max(maximo,tam);assert maximo<=250,maximo
 r=verificar(cap,fw);r["caso"]=caso;r["max_bytes_tick"]=maximo
 if caso=="o2_degradada" and not any(c["linea"]==2 and c["estado"]==2 for c in r["cambios_lineas"]):r["ok"]=False;r["errores"].append("No se confirmo O2 degradada")
 if caso=="ambas" and not all(r["bloqueos"]):r["ok"]=False;r["errores"].append("No se confirmaron ambas bloqueadas")
 (salida/"verificacion_gases.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
 print("GAS",caso,"OK" if r["ok"] else "FALLO",r["observadas"],r["errores"])
 assert r["ok"],r
 return r
