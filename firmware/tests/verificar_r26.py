"""Criterios de captura R2/R6; no relaja faltas de A fuera del arranque cerrado."""
import hashlib
import json
from pathlib import Path
import re


def verificar_banco(log,caso,parametros=None,firmware_esperado='0.10.3-r26'):
    log=Path(log);rows=[json.loads(l) for l in log.read_text(encoding='utf-8-sig').splitlines()]
    ticks=[r for r in rows if r['tipo']=='tick'];fin=[r for r in rows if r['tipo']=='fin'];err=[]
    pres=[r for r in rows if r['tipo']=='presentacion']
    if any(r['tipo'] in ('error','reinicio') for r in rows) or any(r.get('trama')=='E' and r['campos']['codigo']!='REINICIO' for r in rows):
        err.append('Error de entrada, evento tecnico o reinicio')
    if len(pres)!=1 or pres[0].get('fw')!=firmware_esperado:err.append('Firmware incorrecto')
    if len(fin)!=1 or fin[0]['motivo']!='FIN' or fin[0]['ticks']!=len(ticks):err.append('Falta FIN completo')
    if [x['k'] for x in ticks]!=list(range(len(ticks))):err.append('Ticks discontinuos')
    p=[r['campos'] for r in rows if r.get('trama')=='P']
    if parametros and (len(p)!=1 or [p[0][k] for k in ('vt_ml','fr_x10','ie_x10','peep_x10','plim_x10','fio2_pct')]!=parametros):
        err.append('Parametros incorrectos para el ensayo')
    late=[x['k'] for x in ticks if not x.get('a_recibida')]
    if fin:
        f=fin[0]
        if f['tramas_invalidas'] or f['reinicios']:err.append('Comunicacion/reinicios')
        if late or f['plazos_vencidos'] or f['a_atrasadas']:
            if not(len(late)==1 and late[0]<200 and f['plazos_vencidos']==f['a_atrasadas']==1 and
                   not any(any(t['a'][:4]) for t in ticks[:200])):err.append('A ausente/tardia fuera de arranque cerrado')
    rs={x['campos']['tick']:x['campos'] for x in rows if x.get('trama')=='R'}
    ds={}
    for x in rows:
        if x.get('trama')=='D':
            m=re.fullmatch(r'r6=(\d+) ref=(\d+)',x['campos']['texto'])
            if m:ds[x['campos']['tick']]=[int(bool(int(m[1]) & bit)) for bit in (1,2,4,8)]+[int(m[2])]
    if not rs or rs.keys()!=ds.keys():err.append('Falta R/diagnostico R6 por ciclo')
    for k,r in rs.items():
        if k in ds and ds[k][1] and r['vte_ml'] is not None:err.append('VTe numerico en espiracion compensada')
    result=dict(ok=False,caso=caso,captura=str(log),sha256=hashlib.sha256(log.read_bytes()).hexdigest(),
                resumenes=len(rs),ciclos_compensados=[k for k,d in ds.items() if d[0]],
                espiraciones_compensadas=[k for k,d in ds.items() if d[1]],atrasos_arranque=late,
                tiempo_real_validado=False,errores=err)
    if caso=='aspiracion':
        tramo=[t for t in ticks if 6000<=t['k']<6300]
        if len(tramo)!=300:err.append('Faltan300ticks de aspiracion')
        if tramo:
            result['paw_min_aspiracion_cmh2o']=min(t['verdad']['paw'] for t in tramo)
            result['q_aspiracion_lmin']=[min(t['verdad']['q_fuga'] for t in tramo),max(t['verdad']['q_fuga'] for t in tramo)]
            if result['paw_min_aspiracion_cmh2o']<5:err.append('PEEP por debajo de5 durante aspiracion')
            if any(abs(t['verdad']['q_fuga']-30)>.01 for t in tramo):err.append('Succion diferente de30L/min')
            opened=[t['k'] for t in tramo if t['a'][2]];result['pulsos_r6_aspiracion']=len(opened)
            if not opened:err.append('Sin compensacion durante aspiracion')
            if any(b==a+1 for a,b in zip(opened,opened[1:])):err.append('Pulsos R6 consecutivos')
        if not result['espiraciones_compensadas']:err.append('Sin R espiratorio compensado')
    else:
        # Con el pulmon inicialmente vacio hay transitorio de carga. No ocultarlo:
        # registrarlo aparte y exigir ausencia de R6 tras los5ciclos de arranque.
        estables=set(sorted(rs)[5:])
        result['compensaciones_arranque']=[k for k in result['ciclos_compensados'] if k not in estables]
        if any(k in estables for k in result['ciclos_compensados']):err.append('R6 en ventilacion estable sin aspiracion')
        if parametros and max(t['verdad']['paw'] for t in ticks)>parametros[4]/10:err.append('Exceso de Plim')
    result['ok']=not err;return result
