"""Vector de enlace: incluye R con VTe vacio y transiciones reales de alarma."""
from pathlib import Path
import re

def crear(repo):
    import sys
    repo=Path(repo).resolve();sys.path.insert(0,str(repo/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.protocolo import armar
    fw=repo/'firmware/firmware_base';h=(fw/'calibracion_sensores.h').read_text(encoding='utf-8-sig');o=(fw/'calibracion_o2_adc.h').read_text(encoding='utf-8-sig')
    if '"prueba02"' not in h or '"prueba02"' not in o:raise ValueError('Seleccionar constantes ADC de prueba02')
    def c(s,n):return float(re.search(r'\b'+n+r'\s*=\s*([-+\d.eE]+)f',s)[1])
    a,b,z=[c(h,k) for k in ('FLUJO_A','FLUJO_B','DP_CERO_PA')];gp,op=[c(o,k) for k in ('O2_ADC_GANANCIA','O2_ADC_OFFSET')]
    r=bytearray(armar('K',1,10,60))
    for k in range(1700):
        fase=(k-200)%300;ciclo=(k-200)//300
        p=0 if k<200 else 25 if fase<100 else 15
        if k>=200 and ciclo<3 and 170<=fase<190:p=11
        q=0 if k<200 else 75 if 0<fase<34 else -15 if fase>=100 else 0
        dp=round((z+a*q+b*q*abs(q))*60)
        if k==350:dp=-30000
        rawo2=round(((20.95*(1+p*.980665/1013.25)-op)/gp)*5/1023/63.76*1e6)
        r.extend(armar('S',k,dp,round(c(h,'PAW_CERO_MV')+p*44.129925),round(c(h,'PRES_CERO_MV')+(0 if k<200 else .81*4500)),rawo2,1))
    return bytes(r)
