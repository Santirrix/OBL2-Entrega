"""Ensayos de entradas de equipo simuladas. Bit0 de S sigue siendo red presente."""
from pathlib import Path
import json,re,sys
VERSION='0.10.5-eq2'
BASE=('vinsp_dos_ticks','vinsp_trabada','riel','cancelacion')

def probar(repo,fw,salida,transporte,casos=BASE):
    sys.path.insert(0,str(Path(repo)/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.protocolo import armar,parsear
    fw=Path(fw);h=(fw/'firmware_base/calibracion_sensores.h').read_text(encoding='utf-8-sig')
    oh=(fw/'firmware_base/calibracion_o2_adc.h').read_text(encoding='utf-8-sig')
    def c(t,n):return float(re.search(r'\b'+n+r'\s*=\s*([-+\d.eE]+)f',t)[1])
    salida=Path(salida);salida.mkdir(parents=True,exist_ok=True);resultados=[]
    for caso in casos:
        n=1900 if caso=='riel' else 1600 if caso.startswith('vinsp') else 1000
        if caso in ('timeout_sin_vent','watchdog'):n=7
        data=bytearray(armar('K',1,10,60))
        for k in range(n):
            fase=(k-93)%300;p=0 if k<93 else (20 if fase<100 else 15)
            q=0 if k<93 else (75 if 0<fase<34 else (-10 if fase>=100 else 0))
            pres=min(.81,max(0,(k-31)*.0127));din=1
            if caso=='vinsp_dos_ticks' and 400<=k<402:p=40
            if caso=='vinsp_trabada' and 400<=k<410:p=40
            if caso=='riel' and 1600<=k<1640:din|=4
            if caso in ('cancelacion','apagado'):
                if 700<=k<(800 if caso=='cancelacion' else n):din|=2
                if k>=740:din|=8
                if caso=='apagado' and k>=900:din|=16
            if caso in ('timeout_sin_vent','watchdog'):p=q=pres=0
            if caso=='timeout_sin_vent':din|=2
            uv=round(((20.95*(1+p*.980665/1013.25)-c(oh,'O2_ADC_OFFSET'))/c(oh,'O2_ADC_GANANCIA'))*5/1023/63.76*1e6)
            dp=round((c(h,'DP_CERO_PA')+c(h,'FLUJO_A')*q+c(h,'FLUJO_B')*q*abs(q))*60)
            data.extend(armar('S',k,dp,round(c(h,'PAW_CERO_MV')+p*44.129925),round(c(h,'PRES_CERO_MV')+pres*4500),uv,din))
        if caso=='timeout_sin_vent':
            # Solo PC: mantener loop/UART vivos sin S durante el plazo completo.
            data.extend(b''.join(f'@T,{ms}\n'.encode() for ms in range(570,30551,10)))
        data.extend(armar('X',n-1,'FIN'))
        d=salida/caso;d.mkdir();(d/'entrada.txt').write_bytes(data)
        raw=transporte(bytes(data));(d/'salida.txt').write_bytes(raw)
        lineas=raw.splitlines();frames=[parsear(l.decode('ascii')) for l in lineas]
        if any(len(l)+1>64 for l in lineas):raise ValueError('Trama demasiado larga')
        if any(t=='H' and r['fw']!=VERSION for t,r in frames):raise ValueError('HEX incorrecto')
        ps=[r for t,r in frames if t=='P']
        if len(ps)!=1 or [ps[0][k] for k in ('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')]!=[400,200,20,150,350,100]:raise ValueError('Preparar perfil normal400/20/15/35/100')
        aa={r['tick']:r for t,r in frames if t=='A'};ls=[r for t,r in frames if t=='L'];es=[r for t,r in frames if t=='E'];ds={}
        if list(aa)!=list(range(n)):raise ValueError('A ausente o fuera de orden')
        if any(r['codigo']=='COM_FALLA' for r in ls):raise ValueError('Actualizar receptor a HB v2 o revisar enlace')
        for t,r in frames:
            if t=='D':
                m=re.fullmatch(r'equipo=(\d+) ret=(\d)',r['texto'])
                if m:ds[r['tick']]=[int(x) for x in m.groups()]
        textos=[r['texto'] for r in es if r['codigo']=='OTRO']
        if caso=='vinsp_dos_ticks':
            if 'VINSP_TRABADA' in textos:raise ValueError('Persistencia menor que3ticks')
        elif caso=='vinsp_trabada':
            ev=[r for r in es if r['texto']=='VINSP_TRABADA']
            if len(ev)!=1 or ev[0]['tick']!=402:raise ValueError(str(es))
            for k in range(402,410):
                if any(aa[k][x] for x in ('vo2','vaire','vinsp','piloto')) or aa[k]['buzzer']!=1:raise ValueError('No aplico salida segura')
            paw=[r for r in ls if r['codigo']=='PAW_ALTA']
            if not paw or paw[0]['tick']!=402 or paw[0]['estado']!=1:raise ValueError('PAW_ALTA no forzada')
            if not any(r['estado']==0 and r['tick']>410 for r in paw):raise ValueError('Falta recuperacion PAW_ALTA')
        elif caso=='riel':
            ev=[r for r in es if r['texto']=='V_VALV']
            if len(ev)!=1 or ev[0]['tick']!=1609:raise ValueError('Riel:3s/10ticks '+str(es))
            if not all(aa[k]['buzzer'] for k in range(1609,1640)) or aa[1640]['buzzer']:raise ValueError('Riel/buzzer no recupera')
        elif caso=='cancelacion':
            if 'APAGADO_SOL' not in textos or 'APAGADO_CANCEL' not in textos or 'RETENCION_LIBRE' in textos:raise ValueError(str(es))
            if not any(aa[k]['vinsp'] for k in range(710,790)):raise ValueError('Dejo de ventilar antes de FIN')
            if any(ret!=1 for _,ret in ds.values()):raise ValueError('Solto retencion al cancelar')
        elif caso=='apagado':
            if 'RETENCION_LIBRE' not in textos or any(ret!=1 for k,(_,ret) in ds.items() if k<900):raise ValueError('Solto antes de FIN')
            if ds.get(900,[0,1])[1]!=0:raise ValueError('No libera con FIN+ACK')
            if any(any(aa[k][x] for x in ('vo2','vaire','vinsp','piloto')) for k in range(900,n)):raise ValueError('No detuvo ventilacion')
        elif caso=='timeout_sin_vent':
            if textos!=['APAGADO_SOL','RETENCION_LIBRE']:raise ValueError('Timeout sin sensores '+str(es))
        elif caso=='watchdog':
            if not all(a['buzzer'] for a in aa.values()) or not any(e['codigo']=='WATCHDOG' for e in es):raise ValueError('WD no persistente')
        if any(r['codigo'] in ('TRAMA_INVALIDA','SENSOR_FALLA') for r in es):raise ValueError('Datos de ensayo invalidos')
        result=dict(ok=True,caso=caso,eventos=es,estados_equipo=ds,max_bytes_trama=max(len(l)+1 for l in lineas))
        resultados.append(result);print('OK: equipo',caso,flush=True)
    r=dict(ok=True,firmware=VERSION,casos=resultados,estimulacion='S.din de ensayo; Q/F UART se comprueban por unitario independiente',tiempo_real_validado=False)
    (salida/'verificacion_protocolo_equipo.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
