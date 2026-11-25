"""Reproduce FC+$K observado en Wokwi; el ruido se registra y las tramas siguen estrictas."""
from pathlib import Path
import json,re,subprocess,sys

def probar(repo,fw,salida,exe):
    repo=Path(repo);fw=Path(fw);salida=Path(salida);salida.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(repo/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.protocolo import armar,parsear
    h=(fw/'firmware_base/calibracion_sensores.h').read_text(encoding='utf-8-sig')
    oh=(fw/'firmware_base/calibracion_o2_adc.h').read_text(encoding='utf-8-sig')
    def c(t,n):return float(re.search(r'\b'+n+r'\s*=\s*([-+\d.eE]+)f',t)[1])
    uv=round((20.95-c(oh,'O2_ADC_OFFSET'))/c(oh,'O2_ADC_GANANCIA')*5/1023/63.76*1e6)
    k=armar('K',1,10,60)
    sensores=b''.join(armar('S',n,round(c(h,'DP_CERO_PA')*60),round(c(h,'PAW_CERO_MV')),round(c(h,'PRES_CERO_MV')),uv,1) for n in range(3))
    fin=armar('X',2,'FIN')
    parcial=lambda b:b'@B,'+b.hex().encode()+b'\n'
    # (caso,bytes al sketch,ruido esperado,rechazos esperados,P esperadas,A esperadas)
    casos=[('limpio',k+sensores+fin,0,0,1,3),
      ('fc_antes_k',parcial(b'\xfc')+k+sensores+fin,1,0,1,3),
      ('varios_binarios',parcial(b'\xfc\xff\x80')+k+sensores+fin,3,0,1,3),
      ('fc_y_k_byte_a_byte',parcial(b'\xfc')+b''.join(parcial(bytes([b])) for b in k)+sensores+fin,1,0,1,3),
      ('binario_dentro_k',parcial(k[:5]+b'\xfc'+k[5:])+k+sensores+fin,0,1,1,3),
      ('checksum_malo',k.replace(b'*51',b'*50')+k+sensores+fin,0,1,1,3),
      ('prefijo_ascii',b'X'+k+k+sensores+fin,0,1,1,3),
      ('fc_durante_sesion',k+parcial(b'\xfc')+sensores+fin,0,1,1,2),
      ('fc_despues_primera_sesion',k+sensores+fin+parcial(b'\xfc')+k+k+sensores+fin,0,1,2,6)]
    resultados=[]
    for nombre,entrada,ruido,invalidas,np,na in casos:
        d=salida/nombre;d.mkdir();(d/'entrada.txt').write_bytes(entrada)
        raw=subprocess.run([str(Path(exe).resolve()),'400','200','20','150','350','100'],input=entrada,capture_output=True,check=True).stdout
        (d/'salida.txt').write_bytes(raw);fs=[parsear(l.decode('ascii')) for l in raw.splitlines()]
        assert sum(t=='P' for t,_ in fs)==np,nombre
        assert sum(t=='A' for t,_ in fs)==na,nombre
        es=[c for t,c in fs if t=='E'];rs=[e for e in es if e['codigo']=='OTRO' and e['texto'].startswith('RUIDO_INICIO')]
        assert sum(int(e['texto'].split('cantidad=')[1]) for e in rs)==ruido,(nombre,es)
        assert len(rs)==int(ruido>0),(nombre,rs)
        assert sum(int(e['texto'].split('cantidad=')[1]) for e in es if e['codigo']=='TRAMA_INVALIDA')==invalidas,(nombre,es)
        assert not any(e['codigo']=='SENSOR_FALLA' for e in es),nombre
        assert all(len(l)<=64 for l in raw.splitlines()),nombre
        # A sigue siendo la primera respuesta tras cada S, aun al informar ruido.
        for n in range(len(fs)-1):
            if fs[n][0]=='E' and fs[n][1] in rs:assert any(t=='A' for t,_ in fs[:n]),nombre
        resultados.append(dict(caso=nombre,ok=True,ruido=ruido,tramas_invalidas=invalidas));print('OK arranque USB:',nombre,flush=True)
    r=dict(ok=True,casos=resultados,criterio='Solo binarios fuera de trama antes de primera K; ruido registrado, CRC y sesiones posteriores estrictos')
    (salida/'verificacion_arranque_usb.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
