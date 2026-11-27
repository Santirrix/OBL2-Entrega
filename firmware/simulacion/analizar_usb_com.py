"""Compara el registro TX del host con los contadores leidos por el firmware.

No identifica una causa fisica ni convierte un ensayo incompleto en aprobado.
"""
import argparse,binascii,json,re
from pathlib import Path

PATRON=re.compile(r'U=([0-9A-F]{8}) N=([0-9A-F]{4}) V=([0-9A-F]{4}) E=([0-9A-F]{4}) X=([0-9A-F]{4}) P=(\d+)')


def analizar(captura):
    filas=[json.loads(l) for l in Path(captura).read_text(encoding='utf-8').splitlines() if l.strip()]
    instantaneas=[]
    for i,r in enumerate(filas):
        if r['tipo']!='rx' or r.get('fase')=='sincronizacion' or r['trama']!='D':continue
        m=PATRON.fullmatch(r['campos']['texto'])
        if not m:continue
        g=m.groups();p=int(g[5])
        instantaneas.append({'indice':i,'host_s':r.get('host_s'),'tick_ultima_A':r['campos']['tick'],
            **dict(zip(('bytes','lineas','validas','rechazadas','crc_ultima_linea'),[int(v,16) for v in g[:5]])),
            'bytes_parciales':p&127,'descartando':bool(p&128)})
    fin=next((r for r in reversed(filas) if r['tipo']=='fin'),{})
    faltantes=[r['k'] for r in filas if r['tipo']=='muestra' and not r.get('a_recibida',True)]
    salida={'resultado_ensayo':fin.get('motivo','INCOMPLETA'),'captura':str(captura),
            'faltantes_A':faltantes,'instantaneas':instantaneas,'causa_fisica_identificada':False,
            'clasificacion':'sin_datos_suficientes'}
    if fin.get('motivo')=='FIN' and not faltantes:
        salida['clasificacion']='no_se_reprodujo_ausencia_A'
        return salida
    if len(instantaneas)<2:return salida
    base,ultima=instantaneas[0],instantaneas[-1]
    tx=[r for r in filas[base['indice']+1:ultima['indice']] if r['tipo']=='tx' and r['trama']=='S']
    # La captura modifica las filas TX al completar write; timestamps excluyen
    # una escritura finalizada despues de recibir la instantanea del MCU.
    if ultima['host_s'] is not None:
        tx=[r for r in tx if r.get('fin_host_s',float('inf'))<=ultima['host_s']]
    if not tx:return salida
    consumidos=(ultima['bytes']-base['bytes'])&0xffffffff
    escritos=sum(r.get('bytes_escritos',0) for r in tx)
    validas=ultima['validas']-base['validas'];rechazos=ultima['rechazadas']-base['rechazadas']
    aceptadas_host=sum(r['tipo']=='rx' and r.get('fase')!='sincronizacion' and r.get('trama')=='A'
                      for r in filas[base['indice']+1:ultima['indice']])
    salida['comparacion']={'bytes_aceptados_por_pyserial':escritos,'bytes_leidos_de_Serial':consumidos,
                          'S_enviadas':len(tx),'S_aceptadas_por_firmware':validas,
                          'A_observadas':aceptadas_host,'rechazos_nuevos':rechazos}
    c=tx[-1]['campos'];cuerpo='S,'+','.join(str(c[n]) for n in ('tick','dp','paw_mv','pres_mv','o2_uv','din'))
    cc=0
    for b in cuerpo.encode('ascii'):cc^=b
    crudo=f'${cuerpo}*{cc:02X}'.encode('ascii')
    salida['ultima_S_enviada']={'tick':c['tick'],'crc16_crudo_sin_LF':binascii.crc_hqx(crudo,0xffff),
                              'crc_coincide_con_ultima_linea_MCU':binascii.crc_hqx(crudo,0xffff)==ultima['crc_ultima_linea']}
    if any(x[k]==65535 for x in (base,ultima) for k in ('lineas','validas','rechazadas')):
        salida['clasificacion']='contadores_saturados_reiniciar_simulador'
    elif rechazos>0:salida['clasificacion']='parser_rechazo_entrada'
    elif validas>aceptadas_host:salida['clasificacion']='muestra_aceptada_sin_A_observada'
    elif ultima['bytes_parciales'] or ultima['descartando']:salida['clasificacion']='linea_incompleta_o_descartandose'
    elif consumidos<escritos:salida['clasificacion']='menos_bytes_leidos_que_escritos'
    elif validas<len(tx):salida['clasificacion']='entradas_sin_aceptacion_de_S'
    else:salida['clasificacion']='sin_discrepancia_en_ventana_observada'
    return salida


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('captura',type=Path);p.add_argument('--salida',type=Path,required=True)
    a=p.parse_args();r=analizar(a.captura)
    a.salida.parent.mkdir(parents=True,exist_ok=True);a.salida.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(r['clasificacion'])
