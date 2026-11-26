"""Vectores sinteticos de sensores para el sketch real; no representan una planta fisica."""
from pathlib import Path
import json
import re
import sys

VERSION='0.10.4-alm'
INICIO=93  # Deposito sube0.0127bar/tick desde31; cruza0.78 en93, ADC incluido.
NORMALES=('peep','peep_activa','apnea','apnea_activa','apnea_inhibida','vt_inhibida','vt_activa')
FIO2=('fio2_alta_activa','fio2_baja_activa','fio2_inhibida')


def probar(repo,fw,salida,transporte,grupo='normal',firmware_esperado=VERSION):
    sys.path.insert(0,str(Path(repo)/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.protocolo import armar,parsear
    h=(Path(fw)/'firmware_base/calibracion_sensores.h').read_text(encoding='utf-8-sig')
    oh=(Path(fw)/'firmware_base/calibracion_o2_adc.h').read_text(encoding='utf-8-sig')
    def c(text,n):return float(re.search(r'\b'+n+r'\s*=\s*([-+\d.eE]+)f',text)[1])
    a,b,zero=[c(h,k) for k in ('FLUJO_A','FLUJO_B','DP_CERO_PA')]
    gp,op=[c(oh,k) for k in ('O2_ADC_GANANCIA','O2_ADC_OFFSET')]
    if '"prueba02"' not in h or '"prueba02"' not in oh:raise ValueError('Se requieren headers ADC de prueba02')
    salida=Path(salida);salida.mkdir(parents=True,exist_ok=True);resultados=[]
    for caso in NORMALES if grupo=='normal' else FIO2:
        ciclos=10 if caso.startswith('vt_') else 6 if caso.endswith('_activa') else 4
        n=INICIO+300*ciclos if grupo=='normal' else (13000 if caso=='fio2_inhibida' else 3000)
        entrada=bytearray(armar('K',1,10,60))
        for k in range(n):
            fase=(k-INICIO)%300;ciclo=(k-INICIO)//300
            p=0 if k<INICIO else (20 if fase<100 else 15)
            q=0 if k<INICIO else (75 if 0<fase<34 else (-10 if fase>=100 else 0))
            pres=min(.81,max(0,(k-31)*.0127));ox=20.95
            if grupo=='normal' and k>=INICIO:
                if caso in ('peep','peep_activa') and ciclo<2 and fase>=298:p=11
                if caso=='peep_activa' and ciclo in (2,3):p=0
                if caso in ('apnea','apnea_activa') and ciclo<(4 if caso=='apnea_activa' else 2):q=0
                if caso=='apnea_activa' and ciclo in (2,3):p=0
                if caso=='apnea_inhibida':
                    q=0
                    if ciclo<2:p=15
                if caso.startswith('vt_'):
                    if ciclo>=5 and (caso=='vt_inhibida' or ciclo<=7):
                        if fase>=100:q=-20
                    if (caso=='vt_inhibida' and ciclo in (5,6)) or (caso=='vt_activa' and ciclo==7):p=15
            if grupo=='fio2':
                ox=50
                if caso=='fio2_inhibida':
                    if 700<=k<12000:ox=40
                    if 300<=k<3300:pres=.70
                    # Respuesta franca durante los sondeos: confirma >=90%
                    # pese al historial filtrado de la falla de ambas lineas.
                    elif 3300<=k<3318:pres=.35+.026*(k-3300)
                    elif k>=3318:pres=.81
                else:
                    if 700<=k<2500:ox=60 if caso=='fio2_alta_activa' else 40
                    if k>=2000:pres=.70
            resto=(.028965-.2095*.031999)/(1-.2095)
            rho=(.031999*(ox/100)+resto*(1-ox/100))/.028965
            dp=round((zero+a*q+b*rho*q*abs(q))*60)
            uv=round(((ox*(1+p*.980665/1013.25)-op)/gp)*5/1023/63.76*1e6)
            entrada.extend(armar('S',k,dp,round(c(h,'PAW_CERO_MV')+p*44.129925),round(c(h,'PRES_CERO_MV')+pres*4500),uv,1))
        entrada.extend(armar('X',n-1,'FIN'))
        dest=salida/caso;dest.mkdir();(dest/'entrada.txt').write_bytes(entrada)
        raw=transporte(bytes(entrada));(dest/'salida.txt').write_bytes(raw)
        lineas=raw.splitlines()
        if any(len(x)+1>64 for x in lineas):raise ValueError('Linea demasiado larga')
        frames=[parsear(l.decode('ascii')) for l in lineas]
        if not any(t=='H' and r['fw']==firmware_esperado for t,r in frames):raise ValueError('HEX incorrecto')
        if any(t=='H' and r['fw']!=firmware_esperado for t,r in frames):raise ValueError('Version inconsistente')
        parametros=[r for t,r in frames if t=='P']
        esperado=[400,200,20,150,350,50 if grupo=='fio2' else 100]
        if len(parametros)!=1 or [parametros[0][x] for x in ('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')]!=esperado:
            raise ValueError('Perfil incorrecto; esperado '+str(esperado))
        aa=[r for t,r in frames if t=='A'];rr=[r for t,r in frames if t=='R'];ls=[r for t,r in frames if t=='L']
        if [r['tick'] for r in aa]!=list(range(n)):raise ValueError('Faltan A o hay duplicados')
        if [r['tick'] for r in rr]!=list(range(INICIO+299,n,300)):raise ValueError('Calendario incorrecto')
        ultima=None;bytes_tick=0;maximo=0
        for linea,(tipo,r) in zip(lineas,frames):
            if tipo=='A':ultima=r['tick'];maximo=max(maximo,bytes_tick);bytes_tick=0
            bytes_tick+=len(linea)+1
            if tipo in ('R','L') and r['tick']!=ultima:raise ValueError('R/L antes de A')
            if tipo=='E' and r['codigo']!='REINICIO':raise ValueError('Evento tecnico inesperado: '+str(r))
        maximo=max(maximo,bytes_tick)
        def cambios(codigo):return [(r['tick'],r['estado']) for r in ls if r['codigo']==codigo]
        def fin(c):return INICIO+299+300*c
        if caso=='peep':
            if cambios('PEEP_BAJA')!=[(fin(1),1),(fin(3),0)]:raise ValueError(str(ls))
        elif caso=='peep_activa':
            if cambios('PEEP_BAJA')!=[(fin(1),1),(fin(5),0)]:raise ValueError(str(ls))
            if not cambios('PAW_BAJA'):raise ValueError('No se probo PAW_BAJA')
        elif caso=='apnea':
            if cambios('APNEA')!=[(fin(1),1),(fin(3),0)]:raise ValueError(str(ls))
        elif caso=='apnea_activa':
            if cambios('APNEA')!=[(fin(1),1),(fin(5),0)] or not cambios('PAW_BAJA'):raise ValueError(str(ls))
        elif caso=='apnea_inhibida':
            if cambios('APNEA') or not cambios('PAW_BAJA'):raise ValueError(str(ls))
        elif caso=='vt_inhibida':
            if cambios('VT_ALTO')!=[(fin(9),1)] or not cambios('PAW_BAJA'):raise ValueError(str(ls))
        elif caso=='vt_activa':
            if cambios('VT_ALTO')!=[(fin(6),1),(fin(9),0)] or not cambios('PAW_BAJA'):raise ValueError(str(ls))
        else:
            codigo='FIO2_ALTA' if caso=='fio2_alta_activa' else 'FIO2_BAJA'
            fi=cambios(codigo);gas=cambios('GAS_FALLA')
            if [e for _,e in fi]!=[1,0] or not gas or gas[0][1]!=1:raise ValueError(str(ls))
            if caso!='fio2_inhibida':
                if not(fi[0][0]<gas[0][0]<fi[1][0]) or len(gas)!=1:raise ValueError('Activa no conservada/recuperada bajo GAS: '+str(ls))
            else:
                if len(gas)!=2 or gas[1][1]!=0 or not 6999<=fi[0][0]-gas[1][0]<=7001:raise ValueError('Rearme60s y persistencia10s tras GAS incorrectos: '+str(ls))
        result=dict(caso=caso,ok=True,alarmas=ls,resumenes=len(rr),max_bytes_trama=max(len(x)+1 for x in lineas),max_bytes_tick=maximo)
        if grupo=='fio2':
            result['gas_activa_final']=gas[-1][1]==1
            result['fio2_activa_final']=fi[-1][1]==1
            result['conservada_al_entrar_gas']=caso!='fio2_inhibida'
            if caso=='fio2_inhibida':result['espera_tras_gas_ticks']=fi[0][0]-gas[1][0]
        resultados.append(result);print('OK:',caso,flush=True)
    r=dict(ok=True,firmware=firmware_esperado,grupo=grupo,casos=resultados,tipo='Sensores sinteticos al sketch real',tiempo_real_validado=False)
    (salida/'verificacion_protocolo_alarmas_pdf.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    return r
