"""Oraculo de GAS_FALLA sobre S y A observadas; admite banco y fixture sintetica."""
import argparse,json,re
from pathlib import Path
from comunicacion_gases import evaluar

def constantes(firmware):
 s=(Path(firmware)/"firmware_base/calibracion_sensores.h").read_text()
 return {n:float(re.search(r"\b"+n+r"\s*=\s*([-+\d.eE]+)f",s).group(1)) for n in ("PRES_CERO_MV","SUBIDA_AIRE_BAR_TICK","SUBIDA_O2_BAR_TICK")}

def verificar(captura,firmware,esperar="recuperacion",perfil_comunicacion="estricto"):
 cs=constantes(firmware);refs=[cs["SUBIDA_AIRE_BAR_TICK"],cs["SUBIDA_O2_BAR_TICK"]]
 estados=[0,0];candidatos=[0,0];cuentas=[0,0];usados=[0,0];activa=False;origen=0
 esperadas=[];observadas=[];errores=[];anterior=None;fin=False;version=None;bloqueos=[0,0];sondeos=[0,0];cambios=[];fin_datos=None
 rows=[json.loads(l) for l in Path(captura).read_text(encoding="utf-8").splitlines() if l.strip()]
 muestras=[r for r in rows if r["tipo"] in ("tick","muestra")]
 for r in rows:
  if r["tipo"]=="presentacion":version=r["fw"]
  if r["tipo"]=="fin":
   fin=r.get("motivo")=="FIN"
   fin_datos=r
  if r["tipo"]=="rx" and r["trama"]=="L" and r["campos"]["codigo"]=="GAS_FALLA":observadas.append(r["campos"])
 for m in muestras:
  k=m["k"];p=m["s"][2];a=m["a"];valida=0<p<4900
  if a[0] and a[1]:errores.append(f"Ambas lineas abiertas en{k}")
  continua=anterior is not None and k-anterior["k"]==1
  if anterior:
   pa=anterior["s"][2];aa=anterior["a"]
   if not continua or not valida or not 0<pa<4900:cuentas=[0,0]
   if continua and valida and 0<pa<4900 and not aa[2] and bool(aa[0])!=bool(aa[1]):
    i=0 if aa[1] else 1
    if (pa-cs["PRES_CERO_MV"])/4500<.8 and (p-cs["PRES_CERO_MV"])/4500<.85:
     ratio=(p-pa)/4500/refs[i]
     destino=3 if ratio<.3 else (2 if ratio<.7 else (1 if ratio>=.9 else 0))
     if not destino or destino==estados[i]:cuentas[i]=0
     else:
      cuentas[i]=cuentas[i]+1 if cuentas[i] and candidatos[i]==destino else 1;candidatos[i]=destino
      if cuentas[i]>=2:
       estados[i]=destino;cuentas[i]=0;cambios.append({"tick":k,"linea":i+1,"estado":destino,"ratio":round(ratio,4)})
       if destino==3:bloqueos[i]+=1
       if not activa and destino in (2,3):
        activa=True;origen=i+1;esperadas.append({"tick":k,"codigo":"GAS_FALLA","prioridad":"A","estado":1,"valor":origen,"limite":None})
    else:cuentas[i]=0
  if activa and estados==[1,1]:
   activa=False;esperadas.append({"tick":k,"codigo":"GAS_FALLA","prioridad":"A","estado":0,"valor":origen,"limite":None})
  for i in range(2):
   abierta=a[1] if i==0 else a[0]
   if abierta and estados[i]==3:
    permitido=not a[2] and valida and (p-cs["PRES_CERO_MV"])/4500<.8 and (k-usados[i]>=3000 or cuentas[i]>0)
    if not permitido:errores.append(f"Linea bloqueada {i+1} usada sin sondeo permitido en{k}")
    sondeos[i]+=1
   if abierta:usados[i]=k
  anterior=m
 comunicacion,fallos,advertencias=evaluar(fin_datos or {},perfil_comunicacion,len(muestras))
 errores.extend(fallos)
 if perfil_comunicacion=="banco":
  n=comunicacion.get("ticks")
  if type(n) is not int or n!=len(muestras) or any(m["k"]!=i for i,m in enumerate(muestras)):
   errores.append("Inventario de muestras incompleto o fuera de orden")
  if any(type(m.get("a_recibida")) not in (bool,int) or m["a_recibida"] not in (0,1) for m in muestras):
   errores.append("Faltan indicadores de recepcion A del banco")
  elif sum(not m["a_recibida"] for m in muestras)!=comunicacion.get("plazos_vencidos"):
   errores.append("Plazos vencidos no coinciden con las muestras")
 if version!="0.9.11-com":errores.append("Firmware inesperado")
 if not fin:errores.append("Captura incompleta")
 if esperadas!=observadas:errores.append("Transiciones GAS_FALLA difieren del oraculo")
 if esperar=="recuperacion" and (len(observadas)!=2 or [c["estado"] for c in observadas]!=[1,0] or estados!=[1,1]):errores.append("No confirma una falla y recuperacion global")
 if esperar=="ninguna" and observadas:errores.append("GAS_FALLA inesperada")
 return {"ok":not errores,"firmware":version,"captura":str(captura),"estados_finales":estados,
         "esperadas":esperadas,"observadas":observadas,"bloqueos":bloqueos,"ticks_sondeo_bloqueada":sondeos,"cambios_lineas":cambios,
         "comunicacion":comunicacion,"advertencias":advertencias,"errores":errores[:30]}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("captura",type=Path);p.add_argument("--firmware",type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument("--esperar",choices=["recuperacion","ninguna"],default="recuperacion");p.add_argument("--salida",type=Path)
 p.add_argument("--perfil-comunicacion",choices=["estricto","banco"],default="estricto");a=p.parse_args();r=verificar(a.captura,a.firmware,a.esperar,a.perfil_comunicacion)
 if a.salida:a.salida.write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
 print("OK" if r["ok"] else "FALLO",json.dumps(r));raise SystemExit(0 if r["ok"] else 1)
