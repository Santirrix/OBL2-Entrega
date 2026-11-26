"""UART3: pruebas del sketch, peer WASM y14 regresiones. --continuar no omite fallos."""
import argparse,hashlib,json,subprocess,sys,re
from pathlib import Path
from vectores_procesamiento import crear
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--salida',type=Path,required=True);p.add_argument('--continuar',action='store_true');a=p.parse_args()
    repo=a.repo.resolve();fw=Path(__file__).resolve().parents[1];out=a.salida.resolve();out.mkdir(parents=True,exist_ok=True)
    diario=out/'continuacion_procesamiento.json';resumen=out/'verificacion_procesamiento.json'
    version=re.search(r'VERSION_CLINICA \"([^\"]+)\"',(fw/'firmware_base/configuracion.h').read_text())[1]
    def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
    fuentes=[*(fw/'firmware_base').glob('*.cpp'),*(fw/'firmware_base').glob('*.h'),*(fw/'firmware_base').glob('*.inc'),fw/'firmware_base/firmware_base.ino',
             *(fw/'tests').glob('*.cpp'),*(fw/'tests').glob('*.h'),*(fw/'tests').glob('*.py'),fw/'tests/test_peer_procesamiento.mjs',
             fw/'simulacion/protocolo_procesamiento.py',fw/'simulacion/procesamiento_chip/procesamiento.chip.wasm',fw/'simulacion/procesamiento_chip/procesamiento_ensayo.chip.wasm']
    identidad={str(f):sha(f) for f in fuentes}
    if a.continuar:
        estado=json.loads(diario.read_text());
        if estado['fuentes']!=identidad:raise ValueError('Fuentes distintas: usar carpeta nueva')
        for r in estado['pasos'].values():
            for f,h in r['archivos'].items():
                if not Path(f).is_file() or sha(Path(f))!=h:raise ValueError('Evidencia modificada')
    else:
        if any(out.iterdir()):p.error('Usar salida nueva o --continuar')
        estado=dict(fuentes=identidad,pasos={});diario.write_text(json.dumps(estado,indent=2))
    def paso(nombre,fn):
        if nombre in estado['pasos']:print('REUTILIZADO',nombre,flush=True);return estado['pasos'][nombre]['resultado']
        print('PASO',nombre,flush=True);resumen.write_text(json.dumps(dict(ok=False,pendiente=nombre)))
        d=out/nombre;d.mkdir(exist_ok=True);r=fn(d)
        estado['pasos'][nombre]=dict(resultado=r,archivos={str(f):sha(f) for f in d.rglob('*') if f.is_file()})
        diario.write_text(json.dumps(estado,indent=2));return r
    def run(cmd,d):
        with (d/'log.txt').open('w',encoding='utf-8') as f:
            try:subprocess.run([str(v) for v in cmd],stdout=f,stderr=subprocess.STDOUT,check=True)
            finally:print((d/'log.txt').read_text(encoding='utf-8',errors='replace'),end='',flush=True)
    def compilar(d,kernel=False):
        exe=d/'prueba.exe';src=[fw/'tests/procesamiento.cpp',fw/'firmware_base/enlace_procesamiento.cpp',fw/'firmware_base/configuracion.cpp'] if kernel else [fw/'tests/firmware_host.cpp',*(fw/'firmware_base').glob('*.cpp')]
        run(['g++','-std=c++11','-Wall','-Wextra','-Werror','-DGASES_DIAGNOSTICO=0','-DMODO_INGENIERIA=1','-I'+str(fw/'tests'),*src,'-o',exe],d);return str(exe)
    try:
        unit=paso('compilar_kernel',lambda d:compilar(d,True));paso('kernel',lambda d:run([unit],d))
        paso('codec',lambda d:run([sys.executable,fw/'tests/test_codec_procesamiento.py'],d))
        exe=paso('compilar_host',compilar)
        def peer(d):
            entrada=d/'entrada.txt';entrada.write_bytes(crear(repo));run(['node',fw/'tests/test_peer_procesamiento.mjs',exe,entrada,d/'resultado.json'],d)
            return json.loads((d/'resultado.json').read_text())
        enlace=paso('enlace_real',peer)
        def negativo(d):
            entrada=d/'entrada.txt';entrada.write_bytes(crear(repo));run(['node',fw/'tests/test_peer_procesamiento.mjs',exe,entrada,d/'resultado.json','--alterar'],d)
            return json.loads((d/'resultado.json').read_text())
        paso('observador_negativo',negativo)
        def transporte(data,fio=100):return subprocess.run([exe,'400','200','20','150','350',str(fio)],input=data,capture_output=True,check=True).stdout
        from protocolo_alarmas_pdf import probar
        paso('regresion_normal',lambda d:probar(repo,fw,d,transporte,'normal',version))
        paso('regresion_fio2',lambda d:probar(repo,fw,d,lambda b:transporte(b,50),'fio2',version))
        from protocolo_r26 import probar as r26
        paso('regresion_r26',lambda d:r26(repo,fw,d,transporte,version))
        r=dict(ok=True,firmware=version,enlace=enlace,regresiones=14,validacion_temporal_oficial=False)
        resumen.write_text(json.dumps(r,indent=2)+'\n');(out/'LEER_RESULTADO.txt').write_text('APROBADO: enlace8/8; regresion14/14; CRC, T/R/L/E/P y campos vacios correctos.\nWokwi y plazo oficial en placa: verificaciones separadas.\n',encoding='utf-8')
        print((out/'LEER_RESULTADO.txt').read_text());return 0
    except Exception as e:
        resumen.write_text(json.dumps(dict(ok=False,error=str(e)),indent=2));print('INCOMPLETA:',e,'\nRepetir MISMO comando con --continuar; ningun paso se omite.');return 1
if __name__=='__main__':sys.exit(main())
