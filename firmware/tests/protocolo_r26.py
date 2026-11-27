"""Vectores de presion/DP sinteticos: comprueban el sketch y los campos vacios, no una planta fisica."""
import json
import math
from pathlib import Path
import re
import sys


def probar(repo,fw,salida,transporte,firmware_esperado='0.10.3-r26'):
    sys.path.insert(0,str(Path(repo)/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.protocolo import armar,parsear
    h=(Path(fw)/'firmware_base/calibracion_sensores.h').read_text(encoding='utf-8-sig')
    o=(Path(fw)/'firmware_base/calibracion_o2_adc.h').read_text(encoding='utf-8-sig')
    def constante(texto,n):return float(re.search(r'\b'+n+r'\s*=\s*([-+\d.eE]+)f',texto)[1])
    if '"prueba02"' not in h or '"prueba02"' not in o:raise ValueError('Estos vectores requieren constantes de prueba02')
    a=constante(h,'FLUJO_A');b=constante(h,'FLUJO_B');dp0=constante(h,'DP_CERO_PA')
    gp=constante(o,'O2_ADC_GANANCIA');op=constante(o,'O2_ADC_OFFSET')
    resultados=[]
    for caso in ('tres_dos','inhibicion','saturacion_hueco','pausa_corta'):
        entrada=bytearray(armar('K',1,10,60));n=1100 if caso in ('saturacion_hueco','pausa_corta') else 1700
        for k in range(n):
            if caso=='saturacion_hueco' and k==510:continue
            fase=(k-200)%300;ciclo=(k-200)//300
            p=0 if k<200 else (25 if fase<100 else 15)
            if caso=='pausa_corta' and k>=200 and fase<100:p=20
            q=0 if k<200 else (75 if 0<fase<34 else (-15 if fase>=100 else 0))
            if caso=='pausa_corta' and ciclo==0:q=0
            if caso=='tres_dos' and k>=200 and ciclo<3 and 170<=fase<190:p=11
            if caso=='inhibicion' and k>=200:
                if ciclo==0:p=15
                if ciclo in (1,2) and 170<=fase<190:p=11
            dp=round((dp0+a*q+b*q*abs(q))*60)
            if caso=='saturacion_hueco' and k==350:dp=-30000
            rawo2=round(((20.95*(1+p*.980665/1013.25)-op)/gp)*5/1023/63.76*1e6)
            entrada.extend(armar('S',k,dp,round(constante(h,'PAW_CERO_MV')+p*44.129925),
                                 round(constante(h,'PRES_CERO_MV')+(0 if k<200 else .81*4500)),rawo2,1))
        entrada.extend(armar('X',n-1,'FIN'))
        dest=Path(salida)/caso;dest.mkdir(parents=True)
        (dest/'entrada.txt').write_bytes(entrada)
        raw=transporte(bytes(entrada));(dest/'salida.txt').write_bytes(raw)
        if any(len(l)+1>64 for l in raw.splitlines()):raise ValueError('Trama mayor que64bytes')
        frames=[parsear(l.decode('ascii')) for l in raw.splitlines()]
        ps=[c for t,c in frames if t=='P']
        if len(ps)!=1 or [ps[0][k] for k in ('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')]!=[400,200,20,150,350,100]:
            raise ValueError('Seleccionar perfil normal antes del protocolo sintetico')
        for t,c in frames:
            if t=='H' and c['fw']!=firmware_esperado:raise ValueError('HEX equivocado')
            if t=='E' and c['codigo']!='REINICIO':raise ValueError('Evento tecnico inesperado: '+str(c))
        aa={c['tick']:c for t,c in frames if t=='A'}
        if len(aa)!=n-(caso=='saturacion_hueco'):raise ValueError('Faltan A')
        rr={c['tick']:c for t,c in frames if t=='R'};dd={}
        ultima=None
        for t,c in frames:
            if t=='A':ultima=c['tick']
            if t in ('R','L') and c['tick']!=ultima:raise ValueError('R/L antes de su A')
            if t=='D':
                m=re.fullmatch(r'r6=(\d+) ref=(\d+)',c['texto'])
                if m:dd[c['tick']]=[int(bool(int(m[1]) & bit)) for bit in (1,2,4,8)]+[int(m[2])]
        esperados=[499,799,1099] if caso in ('saturacion_hueco','pausa_corta') else [499,799,1099,1399,1699]
        if sorted(rr)!=esperados or sorted(dd)!=esperados:raise ValueError('Calendario de R incorrecto')
        paw=[c for t,c in frames if t=='L' and c['codigo']=='PAW_BAJA']
        cambios=[(c['tick'],c['estado']) for c in paw]
        comp=[k for k,d in dd.items() if d[0]]
        if caso=='tres_dos':
            if comp!=[499,799,1099] or cambios!=[(1099,1),(1699,0)]:raise ValueError('Persistencia3/2 incorrecta: '+str((comp,cambios)))
        elif caso=='inhibicion':
            if comp!=[1099] or not dd[799][2] or cambios!=[(499,1),(1699,0)]:raise ValueError('Inhibicion/recuperacion incorrecta: '+str((comp,cambios,dd)))
            if any(aa[k]['vinsp'] for k in range(670,690)):raise ValueError('R6 abrio en ciclo inhibido')
        elif caso=='saturacion_hueco':
            if comp or rr[499]['vte_ml'] is not None or rr[799]['vte_ml'] is not None or rr[1099]['vte_ml'] is None:
                raise ValueError('Vacios por saturacion/hueco incorrectos')
            if rr[799]['pmeseta_x10'] is not None:raise ValueError('Meseta valida con hueco')
        else:
            if comp or rr[499]['pmeseta_x10'] is not None or rr[1099]['pmeseta_x10'] is None:
                raise ValueError('Meseta: pausa insuficiente debe ir vacia y luego recuperar')
        for k,d in dd.items():
            if d[1] and rr[k]['vte_ml'] is not None:raise ValueError('VTe debe ir vacio tras R6 espiratoria')
            if caso!='saturacion_hueco' and not d[1] and rr[k]['vte_ml'] is None:raise ValueError('VTe sano innecesariamente vacio')
        # Pulsos R6 solo en la ventana impuesta, alternados, con piloto espiratorio.
        for c in range(5):
            lo=200+c*300+170;hi=min(lo+20,n)
            ks=[k for k in range(lo,hi) if k in aa and aa[k]['vinsp']]
            if any(y==x+1 for x,y in zip(ks,ks[1:])):raise ValueError('Pulsos consecutivos')
        resultados.append(dict(caso=caso,ok=True,ciclos_compensados=comp,alarmas_paw_baja=paw,
                               resumenes=rr,diagnosticos=dd,max_bytes_trama=max(len(l)+1 for l in raw.splitlines())))
        print('OK: protocolo',caso,flush=True)
    r=dict(ok=True,firmware=firmware_esperado,tipo='Entradas sinteticas al sketch real',casos=resultados,tiempo_real_validado=False)
    Path(salida,'verificacion_protocolo_r26.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    return r
