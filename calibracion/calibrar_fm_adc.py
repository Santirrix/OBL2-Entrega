"""Ajuste/validacion de DP digital y mezclador con presion ADC, sin usar la verdad del banco."""
import argparse
from bisect import bisect_left
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import statistics as st
import tempfile
from ajustar_flujo import ajustar as ajustar_dp, plan_jeringa, volumen

TOL_VOLUMEN_ML=20.0       # 2% de la jeringa de 1 L; criterio declarado del proyecto.
TOL_REPRODUCCION_ML=3.0   # T redondeada a mL e interpolada a 25 Hz.
TOL_MEZCLADOR_PCT=3.0
TOL_DISENO_PCT=5.0


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def sha_texto(p):return hashlib.sha256(Path(p).read_text(encoding='utf-8-sig').encode('utf-8')).hexdigest()
def resolver(p):
    p=Path(p)
    if p.is_dir():
        logs=list(p.glob('banco_*.jsonl'))
        if len(logs)!=1:raise ValueError(f'{p}: debe contener un unico banco_*.jsonl')
        return logs[0]
    return p


def leer(ruta,juego,perfil,equipo,permitir=False):
    ruta=resolver(ruta)
    with ruta.open(encoding='utf-8-sig') as f:r=[json.loads(l) for l in f]
    ini=[x for x in r if x['tipo']=='inicio'];fin=[x for x in r if x['tipo']=='fin']
    pres=[x for x in r if x['tipo']=='presentacion'];ticks=[x for x in r if x['tipo']=='tick']
    esperado='0.10.2-flujo' if perfil=='J' else '0.10.2-mix'
    if len(ini)!=1 or len(fin)!=1 or len(pres)!=1:raise ValueError('Se requiere una sesion completa unica')
    ini,fin,pres=ini[0],fin[0],pres[0]
    if ini.get('modo')!=('jeringa' if perfil=='J' else 'prueba') or ini.get('juego_sensores')!=juego:
        raise ValueError('Modo o juego incorrecto')
    if ini['equipo']!=equipo or pres.get('grupo')!=equipo['grupo'] or pres.get('fw')!=esperado:
        raise ValueError('Equipo, grupo o firmware incorrectos')
    if equipo.get('alivio_reservorio_bar')!=.865 or equipo.get('alivio_circuito_cmh2o')!=76:
        raise ValueError('Usar equipo.json actualizado, alivios0.865/76')
    if fin.get('motivo')!='FIN' or not ticks or fin.get('ticks')!=len(ticks):raise ValueError('Falta FIN completo')
    if any(type(fin.get(c)) is not int or fin[c]<0 for c in ('plazos_vencidos','a_atrasadas','tramas_invalidas','reinicios')):
        raise ValueError('Contadores finales ausentes o invalidos')
    n=len(ticks)
    if (perfil=='J' and n!=7200) or (perfil=='M' and n<1000):raise ValueError('Duracion incorrecta (J7200; M>=1000 ticks)')
    if n!=round(float(ini['duracion_s'])*100):raise ValueError('Duracion y cantidad de ticks no coinciden')
    for k,t in enumerate(ticks):
        if t['k']!=k or len(t['s'])!=5 or len(t['a'])!=5:raise ValueError('Ticks discontinuos o campos incompletos')
        if any(type(v) is not int for v in t['s']+t['a']):raise ValueError('S/A deben ser enteros')
        if not (-30000<t['s'][0]<30000) or not all(0<v<4900 for v in t['s'][1:3]) or t['s'][3]<=0 or not 0<=t['s'][4]<=255:
            raise ValueError('Saturacion o lectura invalida durante calibracion')
        if any(v not in (0,1) for v in (t['a'][0],t['a'][1],t['a'][2],t['a'][4])) or not 0<=t['a'][3]<=255:
            raise ValueError('Actuadores invalidos')
        if t['a'][2] or t['a'][3] or (t['a'][0] and t['a'][1]):raise ValueError('Orden de valvulas incompatible con calibracion')
        if (perfil=='J' or k<200) and any(t['a'][:4]):raise ValueError('Valvulas abiertas en ventana cerrada')
    tecnicos=[x['campos'] for x in r if x.get('trama')=='E']
    if any(x.get('codigo')!='REINICIO' for x in tecnicos) or any(x['tipo'] in ('error','reinicio') for x in r):
        raise ValueError('Error de entrada, tecnico o reinicio en la captura')
    if any(fin.get(c)!=0 for c in ('tramas_invalidas','reinicios')):raise ValueError('Errores de comunicacion/reinicio')
    tardios=[t['k'] for t in ticks if not t.get('a_recibida')]
    if fin['plazos_vencidos']!=len(tardios):raise ValueError('Contadores de A no coinciden con los ticks')
    excepcion=(permitir and ini.get('rapido') is True and len(tardios)==1 and tardios[0]<200 and
               fin.get('plazos_vencidos')==1 and fin.get('a_atrasadas')==1)
    if (tardios or fin.get('plazos_vencidos') or fin.get('a_atrasadas')) and not excepcion:
        raise ValueError('A ausente/tardia fuera del criterio de arranque permitido')
    textos=[x['campos'] for x in r if x.get('trama')=='D'];ids=[];ceros=[]
    for d in textos:
        m=re.fullmatch(r'cal_fm=1 perfil=([JM]) dt=(\d+) esc=(\d+) id=([0-9A-F]{8})',d.get('texto',''))
        if m:ids.append((m[1],int(m[2]),int(m[3]),int(m[4],16)))
        m=re.fullmatch(r'adc0=(\d+)/(\d+)',d.get('texto',''))
        if m:ceros.append((d['tick'],int(m[1])/100,int(m[2])/100))
    if len(ids)!=1 or ids[0][:3]!=(perfil,10,60) or len(ceros)!=1:raise ValueError('Falta identificacion FM ADC, dt/escala o cero unico')
    if not any(d['texto']=='juego='+juego for d in textos) or not any(d['texto'].startswith('sens=adc1 cal=') for d in textos):
        raise ValueError('La capa ADC o el juego no estan identificados')
    if not 0<=ceros[0][0]<n or not all(0<v<1023 for v in ceros[0][1:]):raise ValueError('Cero ADC invalido')
    return dict(ruta=ruta,registros=r,ticks=ticks,fin=fin,identificador=ids[0][3],cero=ceros[0],
                incidencia_arranque=dict(tick=tardios[0],criterio='Un A tardio confirmado antes de2s, valvulas cerradas; no acredita tiempo real') if excepcion else None)


def constantes_header(p,juego):
    s=Path(p).read_text(encoding='utf-8-sig')
    m=re.search(r'JUEGO_SENSORES\[\]\s*=\s*"([^"]+)"',s)
    if not m or m[1]!=juego:raise ValueError('El encabezado base pertenece a otro juego')
    c={k:float(v) for k,v in re.findall(r'const\s+float\s+(\w+)\s*=\s*([-+0-9.eE]+)f\s*;',s)}
    requeridas=('DP_CERO_PA','FLUJO_A','FLUJO_B','PAW_CERO_MV','PRES_CERO_MV','O2_GANANCIA','O2_OFFSET',
                'CAUDAL_AIRE_LMIN','CAUDAL_O2_LMIN','SUBIDA_AIRE_BAR_TICK','SUBIDA_O2_BAR_TICK')
    if not all(k in c and math.isfinite(c[k]) for k in requeridas):raise ValueError('Encabezado base incompleto')
    return {k:c[k] for k in requeridas}


def curva(log):
    with tempfile.TemporaryDirectory(prefix='dp_digital_') as tmp:
        p=Path(tmp)/'lecturas.csv'
        with p.open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f);w.writerow(['tick','dp','paw_mv','pres_mv'])
            w.writerows([t['k'],*t['s'][:3]] for t in log['ticks'])
        try:c=ajustar_dp(p,60,.01)
        except ArithmeticError as e:raise ValueError('Respuesta de jeringa insuficiente o ajuste degenerado') from e
    c.pop('origen',None)
    if max(abs(e['error_pct']) for e in c['emboladas'])>2:raise ValueError('Ajuste de jeringa supera2%')
    return c


def adc_mv(mv):
    # Exacto para entradas enteras0..5000: round-half-up, igual a lroundf del Uno.
    return max(0,min(1023,(1023*mv+2500)//5000))


def mezclador(log,equipo):
    t=log['ticks'];cero_tick,_,cero=log['cero'];v=float(equipo['volumen_reservorio_l'])
    if v<=0:raise ValueError('Volumen de reservorio invalido')
    p=[(adc_mv(x['s'][2])-cero)*5000/1023/4500 for x in t]
    if max(p)>=.8:raise ValueError('Presion del reservorio alcanzo0.8bar')
    grupos=[];k=0
    while k<len(t):
        linea='aire' if t[k]['a'][1] else 'o2' if t[k]['a'][0] else None
        if not linea:k+=1;continue
        a=k;col=1 if linea=='aire' else 0
        while k<len(t) and t[k]['a'][col]:k+=1
        grupos.append((linea,a,k))
    if len(grupos)!=7 or grupos[0][0]!='aire' or grupos[0][2]-grupos[0][1]<=5:
        raise ValueError('Se requiere llenado inicial y exactamente6 pulsos')
    if cero_tick>=grupos[0][1]:raise ValueError('La primera linea abrio antes del cero ADC')
    pulsos=[]
    for gas,a,b in grupos[1:]:
        if b-a!=5 or a<5 or b+5>len(t):raise ValueError('Pulso debe durar5ticks con ventanas de reposo')
        if any(any(x['a'][:2]) for x in t[a-5:a]+t[b:b+5]):raise ValueError('Falta reposo antes/despues del pulso')
        p0=st.mean(p[a-5:a]);p1=st.mean(p[b:b+5]);subida=(p1-p0)/5
        if subida<=0:raise ValueError('Pulso sin subida positiva')
        pulsos.append(dict(gas=gas,tick_inicio=a,subida_bar_tick=subida,caudal_lmin=v*subida*6000/1.01325))
    ds=[x.get('campos',{}).get('texto','') for x in log['registros'] if x.get('trama')=='D']
    if 'mix=FIN pulsos=6' not in ds or any(s.startswith('mix=ERROR') for s in ds):raise ValueError('Falta cierre mix=FIN pulsos=6')
    resultado=dict(modelo='presion_adc10bits_cero_dinamico',pres_max_bar=max(p),pulsos=pulsos,cero_adc=cero)
    for gas,nom in (('aire',75.0),('o2',71.4)):
        g=[x for x in pulsos if x['gas']==gas]
        if len(g)!=3:raise ValueError('Se requieren3pulsos por linea')
        q=st.mean(x['caudal_lmin'] for x in g);disp=max(abs(x['caudal_lmin']-q) for x in g)/q*100
        if disp>TOL_MEZCLADOR_PCT or abs(q/nom-1)*100>TOL_DISENO_PCT:raise ValueError('Caudal/dispersion fuera del criterio declarado')
        resultado[gas]=dict(caudal_lmin=q,subida_bar_tick=st.mean(x['subida_bar_tick'] for x in g),
                            dispersion_pct=disp,referencia_diseno_lmin=nom)
    return resultado


def generar(juego,flujo,mix,base,equipo_path,salida,permitir=False):
    equipo=json.loads(Path(equipo_path).read_text(encoding='utf-8-sig'));f=leer(flujo,juego,'J',equipo,permitir);m=leer(mix,juego,'M',equipo,permitir)
    if f['identificador']!=m['identificador']:raise ValueError('Los ensayos usaron distintos juegos de constantes')
    c=constantes_header(base,juego);cf=curva(f);cm=mezclador(m,equipo)
    c.update(DP_CERO_PA=cf['dp_cero_pa'],FLUJO_A=cf['a_pa_por_lmin'],FLUJO_B=cf['b_pa_por_lmin_cuadrado'],
             CAUDAL_AIRE_LMIN=cm['aire']['caudal_lmin'],CAUDAL_O2_LMIN=cm['o2']['caudal_lmin'],
             SUBIDA_AIRE_BAR_TICK=cm['aire']['subida_bar_tick'],SUBIDA_O2_BAR_TICK=cm['o2']['subida_bar_tick'])
    if not all(math.isfinite(v) for v in c.values()) or any(c[k]<=0 for k in ('FLUJO_A','FLUJO_B','CAUDAL_AIRE_LMIN','CAUDAL_O2_LMIN')):raise ValueError('Constantes invalidas')
    texto={k:format(v,'.11e') for k,v in c.items()}
    ident=int(hashlib.sha256(json.dumps(dict(juego=juego,equipo=equipo,constantes=texto),sort_keys=True).encode()).hexdigest()[:8],16) or 1
    salida=Path(salida)
    if salida.exists() and any(salida.iterdir()):raise ValueError('Elegir carpeta de constantes nueva')
    salida.mkdir(parents=True,exist_ok=True)
    h='#pragma once\n// DP digital; presion ADC con cero por sesion. O2_ADC vive en su propio header.\n'
    h+=f'#define CAL_FM_ID 0x{ident:08X}UL\nconst char JUEGO_SENSORES[] = "{juego}";\n'
    h+='// PAW/PRES_CERO_MV y O2_GANANCIA/OFFSET conservados solo por compatibilidad.\n'
    h+=''.join(f'const float {k} = {v}f;\n' for k,v in texto.items())
    hp=salida/'calibracion_sensores.h';hp.write_text(h,encoding='utf-8')
    datos=dict(modelo='adc_fm1',juego=juego,id_fm=f'{ident:08X}',constantes=c,equipo=equipo,
               header_sha256_lf=sha_texto(hp),base_sha256_lf=sha_texto(base),curva=cf,mezclador=cm,
               fuentes={k:dict(archivo=l['ruta'].name,sha256=sha(l['ruta']),incidencia_arranque=l['incidencia_arranque']) for k,l in (('flujo',f),('mezclador',m))},
               criterios=dict(volumen_ml=TOL_VOLUMEN_ML,reproduccion_telemetria_ml=TOL_REPRODUCCION_ML,
                              mezclador_pct=TOL_MEZCLADOR_PCT,diseno_pct=TOL_DISENO_PCT),
               estado='ajuste generado; validar otra semilla sin reajustar',o2='No recalibrada ni reemplazada por este ajuste')
    (salida/'coeficientes_fm_adc.json').write_text(json.dumps(datos,indent=2)+'\n',encoding='utf-8');return datos


def validar(juego,flujo,mix,coef,equipo_path,permitir=False):
    coef=Path(coef);c=json.loads(coef.read_text(encoding='utf-8-sig'));equipo=json.loads(Path(equipo_path).read_text(encoding='utf-8-sig'))
    if c.get('modelo')!='adc_fm1' or c.get('juego')!=juego or c.get('equipo')!=equipo:raise ValueError('Modelo/juego/equipo incompatible')
    if sha_texto(coef.with_name('calibracion_sensores.h'))!=c.get('header_sha256_lf'):raise ValueError('Header guardado alterado')
    f=leer(flujo,juego,'J',equipo,permitir);m=leer(mix,juego,'M',equipo,permitir);ident=int(c['id_fm'],16)
    if f['identificador']!=ident or m['identificador']!=ident:raise ValueError('Firmware no identifica las constantes nuevas')
    for k,l in (('flujo',f),('mezclador',m)):
        if sha(l['ruta'])==c['fuentes'][k]['sha256']:raise ValueError('La validacion requiere otra corrida y semilla')
    ts=[x['campos'] for x in f['registros'] if x.get('trama')=='T']
    if [x['tick'] for x in ts]!=list(range(0,7200,4)) or any(not isinstance(x.get('vol_ml'),(int,float)) or not math.isfinite(x['vol_ml']) for x in ts):raise ValueError('Telemetria T incompleta')
    tiempos=[x['tick'] for x in ts]
    def v(t):
        i=bisect_left(tiempos,t)
        if i<len(ts) and tiempos[i]==t:return ts[i]['vol_ml']
        if not 0<i<len(ts):raise ValueError('Falta telemetria en extremo de embolada')
        return ts[i-1]['vol_ml']+(ts[i]['vol_ml']-ts[i-1]['vol_ml'])*(t-tiempos[i-1])/(tiempos[i]-tiempos[i-1])
    cons=c['constantes'];dp0=cons['DP_CERO_PA'];a=cons['FLUJO_A'];b=cons['FLUJO_B'];emboladas=[]
    for numero,(inicio,dur,_,signo) in enumerate(plan_jeringa(),1):
        lo=round(inicio*100)-1;hi=round((inicio+dur+.5)*100);med=v(hi)-v(lo)
        puntos=[(t['k']*.01,t['s'][0]/60-dp0) for t in f['ticks'][lo:hi+1]]
        calculado=volumen(puntos,a,b)*1000;error=abs(signo*med-1000);repro=abs(med-calculado)
        if error>TOL_VOLUMEN_ML or repro>TOL_REPRODUCCION_ML:raise ValueError(f'Embolada{numero}: error{error:.3f}mL; reproduccion{repro:.3f}mL')
        emboladas.append(dict(numero=numero,volumen_firmware_ml=med,error_ml=error,reproduccion_ml=repro))
    cm=mezclador(m,equipo);diferencias={}
    for gas,cq,cs in (('aire','CAUDAL_AIRE_LMIN','SUBIDA_AIRE_BAR_TICK'),('o2','CAUDAL_O2_LMIN','SUBIDA_O2_BAR_TICK')):
        dq=abs(cm[gas]['caudal_lmin']/cons[cq]-1)*100;ds=abs(cm[gas]['subida_bar_tick']/cons[cs]-1)*100
        if max(dq,ds)>TOL_MEZCLADOR_PCT:raise ValueError('Caudal/subida de otra semilla difiere mas de3%')
        diferencias[gas]=dict(caudal_lmin=cm[gas]['caudal_lmin'],subida_bar_tick=cm[gas]['subida_bar_tick'],diferencia_pct=dq)
    return dict(ok=True,modelo='adc_fm1',juego=juego,id_fm=c['id_fm'],emboladas=emboladas,
                error_volumen_max_ml=max(e['error_ml'] for e in emboladas),mezclador=diferencias,
                incidencias={k:l['incidencia_arranque'] for k,l in (('flujo',f),('mezclador',m))},tiempo_real_validado=False,
                fuentes={k:dict(archivo=l['ruta'].name,sha256=sha(l['ruta'])) for k,l in (('flujo',f),('mezclador',m))},
                coeficientes_sha256=sha(coef),o2='Fuera del alcance de esta validacion de flujo/mezclador')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--juego',required=True,choices=('lote01','prueba02'));p.add_argument('--flujo',type=Path,required=True)
    p.add_argument('--mezclador',type=Path,required=True);p.add_argument('--equipo',type=Path,default=Path('equipo.json'))
    p.add_argument('--base',type=Path);p.add_argument('--coeficientes',type=Path,help='Validar; no reajustar')
    p.add_argument('--salida',type=Path,required=True);p.add_argument('--permitir-atraso-arranque',action='store_true')
    a=p.parse_args()
    try:
        if a.coeficientes:
            if a.salida.exists():raise ValueError('El informe de salida ya existe')
            r=validar(a.juego,a.flujo,a.mezclador,a.coeficientes,a.equipo,a.permitir_atraso_arranque)
            a.salida.parent.mkdir(parents=True,exist_ok=True);a.salida.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
            print('OK:',a.juego,'18 emboladas; error max',round(r['error_volumen_max_ml'],3),'mL; mezclador',r['mezclador'])
        else:
            if not a.base:raise ValueError('Para ajustar indicar --base calibracion_sensores.h del juego')
            r=generar(a.juego,a.flujo,a.mezclador,a.base,a.equipo,a.salida,a.permitir_atraso_arranque)
            print('OK: ajuste',a.juego,'id',r['id_fm'],'caudales',r['constantes']['CAUDAL_AIRE_LMIN'],r['constantes']['CAUDAL_O2_LMIN'])
    except (ValueError,OSError,KeyError,TypeError) as e:p.exit(1,f'Calibracion FM rechazada: {e}\n')


if __name__=='__main__':main()
