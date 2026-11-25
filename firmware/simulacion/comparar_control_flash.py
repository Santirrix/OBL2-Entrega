"""Compara datos registrados de dos corridas con igual juego, semilla y parametros."""
import argparse
from pathlib import Path
import hashlib
import json


def cargar(p,version):
    inicio=fin=presentacion=None;ticks=[];tramas=[];parametros=[]
    with p.open(encoding='utf-8-sig') as archivo:
        filas=[json.loads(linea) for linea in archivo]
    for r in filas:
        tipo=r['tipo']
        if tipo=='inicio':inicio=r
        if tipo=='presentacion':presentacion=r
        if tipo=='fin':fin=r
        if tipo in ('error','reinicio'):raise ValueError(f'{p}: error o reinicio')
        if tipo=='tick':ticks.append((r['k'],r['s'],r['a'],r['a_recibida']))
        if tipo=='rx' and r['trama'] in ('T','R','L','E','P'):
            tramas.append((r['trama'],r['campos']))
            if r['trama']=='P':parametros.append(r['campos'])
    if not inicio or not fin or fin.get('motivo')!='FIN' or not ticks:
        raise ValueError(f'{p}: corrida incompleta')
    if not presentacion or presentacion.get('fw')!=version:
        raise ValueError(f'{p}: se esperaba firmware {version}')
    if presentacion.get('grupo')!=inicio.get('equipo',{}).get('grupo'):
        raise ValueError(f'{p}: grupo del firmware diferente de equipo.json')
    if [t[0] for t in ticks]!=list(range(len(ticks))) or fin['ticks']!=len(ticks):
        raise ValueError(f'{p}: ticks discontinuos o cantidad incoherente')
    if fin.get('tramas_invalidas') or fin.get('reinicios'):
        raise ValueError(f'{p}: tramas invalidas o reinicios')
    if fin['plazos_vencidos']/len(ticks)>.05:
        raise ValueError(f'{p}: plazos vencidos superan el 5% del banco')
    # D contiene RAM y tiempos: cambian con la optimizacion y se conservan en el log.
    return inicio,fin,ticks,tramas,parametros


def comparar(base,nueva):
    a=cargar(base,'0.10-adc-ctrl');b=cargar(nueva,'0.10.1-flash')
    for k in ('equipo','juego_sensores','escenario','modo','duracion_s'):
        if a[0].get(k)!=b[0].get(k):raise ValueError(f'Difiere configuracion: {k}')
    for etiqueta,x,y in [('S/A aplicadas',[(k,s,v) for k,s,v,_ in a[2]],[(k,s,v) for k,s,v,_ in b[2]]),
                         ('T/R/L/E/P',a[3],b[3]),('parametros',a[4],b[4])]:
        if x!=y:
            for i,(u,v) in enumerate(zip(x,y)):
                if u!=v:raise ValueError(f'{etiqueta}: diferencia {i}: {u!r} != {v!r}')
            raise ValueError(f'{etiqueta}: distinta cantidad de registros')
    return dict(ok=True,alcance='S y salidas aplicadas A; T/R/L/E/P registradas identicas',
                ticks=len(b[2]),tiempo_real_validado=False,
                base_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),
                nueva_sha256=hashlib.sha256(nueva.read_bytes()).hexdigest(),
                comunicacion_base=a[1],comunicacion_nueva=b[1],
                ticks_sin_A_en_plazo_base=[k for k,_,_,rec in a[2] if not rec],
                ticks_sin_A_en_plazo_nueva=[k for k,_,_,rec in b[2] if not rec])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,required=True)
    p.add_argument('--nueva',type=Path,required=True)
    p.add_argument('--salida',type=Path,required=True)
    a=p.parse_args()
    try:
        if a.salida.exists():raise ValueError('Elegir informe nuevo para conservar evidencias')
        r=comparar(a.base,a.nueva);a.salida.parent.mkdir(parents=True,exist_ok=True)
        a.salida.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('OK:',json.dumps(r))
    except (ValueError,OSError,KeyError) as e:p.exit(1,f'Comparacion fallida: {e}\n')


if __name__=='__main__':main()
