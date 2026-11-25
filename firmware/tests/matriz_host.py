"""Compila y ejecuta la matriz de pacientes contra el banco original en PC."""
import argparse
import csv
import json
import hashlib
from pathlib import Path
import subprocess
import sys

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--repo",type=Path,default=Path("."))
p.add_argument("--salida",type=Path,default=Path("resultados/matriz09"))
p.add_argument("--duracion",type=int,default=300)
p.add_argument("--semilla",type=int,default=2)
p.add_argument("--referencia",type=Path,help="Matriz previa del ajuste4 para comparar S, A, verdad y R.")
p.add_argument("--fuentes",type=Path,help="Directorio firmware alternativo; el banco se carga desde --repo.")
p.add_argument("--ejecutable",type=Path,help="Reutiliza host compilado; no ejecuta unitarios C++.")
args=p.parse_args()
repo=args.repo.resolve()
firmware=args.fuentes.resolve() if args.fuentes else repo/"firmware"
build=firmware/"tests/build"
build.mkdir(parents=True,exist_ok=True)
exe=build/"control_host.exe"
comando=["g++","-std=c++11","-Wall","-Wextra","-Werror","-I"+str(firmware/"tests"),
         str(firmware/"tests/firmware_host.cpp"),
         *[str(p) for p in (firmware/"firmware_base").glob("*.cpp")],"-o",str(exe)]
if args.ejecutable:
    exe=args.ejecutable.resolve()
else:
    subprocess.run(comando,check=True)
    unitario=build/"control_unitario.exe"
    nombres=["control.cpp","gestion_gases.cpp","alarma_apnea.cpp","configuracion.cpp","calibracion_mezclador.cpp","medicion_flujo.cpp","medicion_o2.cpp"]
    subprocess.run(["g++","-std=c++11","-Wall","-Wextra","-Werror","-I"+str(firmware/"tests"),
        str(firmware/"tests/control_unitario.cpp"),
        *[str(firmware/"firmware_base"/n) for n in nombres],"-o",str(unitario)],check=True)
    subprocess.run([str(unitario)],check=True)
    unit_paw=build/"paw_alta.exe"
    subprocess.run(["g++","-std=c++11","-Wall","-Wextra","-Werror","-I"+str(firmware/"tests"),
        str(firmware/"tests/paw_alta.cpp"),str(firmware/"firmware_base/alarma_paw_alta.cpp"),
        "-o",str(unit_paw)],check=True)
    subprocess.run([str(unit_paw)],check=True)
    subprocess.run([sys.executable,str(firmware/"tests/protocolo_paw_alta.py"),
        "--repo",str(repo),"--firmware",str(exe)],check=True)
fuentes_sha={p.relative_to(firmware).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted((firmware/"firmware_base").glob("*")) if p.is_file() and p.suffix in (".cpp",".h",".ino")}
casos=[
 ("sano","sano",[400,200,20,150,350,100],None,None),
 ("sdra","sdra",[300,200,20,100,350,60],None,None),
 ("epoc","epoc",[400,120,30,50,350,40],None,None),
 ("adicional1","sano",[400,160,20,80,350,50],7,35),
 ("adicional2","sano",[400,120,30,50,350,80],18,45),
 ("saturacion","sano",[400,200,20,100,350,21],3,80),
 ("limite_presion","sdra",[400,200,20,150,350,100],None,None),
]
sys.path.insert(0,str(firmware/"simulacion"))
from verificar_cortes_presion import analizar_cortes,comparar_referencia
from verificar_paw_alta import verificar as verificar_paw
resumen=[]
for nombre,escenario,parametros,r,c in casos:
    destino=args.salida/nombre
    cmd=[sys.executable,str(firmware/"tests/banco_host.py"),"--repo",str(repo),
         "--firmware",str(exe),"--escenario",escenario,"--duracion",str(args.duracion),
         "--semilla",str(args.semilla),
         "--parametros",*[str(v) for v in parametros],"--salida",str(destino)]
    if r is not None: cmd+=["--r",str(r),"--c",str(c)]
    subprocess.run(cmd,check=True)
    captura=max(destino.glob("banco_*.jsonl"),key=lambda p:p.stat().st_mtime)
    version=None
    pico_total=0.0
    with captura.open(encoding="utf-8") as f:
        for linea in f:
            dato=json.loads(linea)
            if dato.get("tipo")=="presentacion": version=dato["fw"]
            if dato.get("tipo")=="tick": pico_total=max(pico_total,dato["verdad"]["paw"])
    if version!="0.9.11-com":
        raise SystemExit(f"Firmware inesperado: {version}; se esperaba 0.9.11-com.")
    diagnostico=analizar_cortes(captura,esperar_corte=nombre=="limite_presion")
    paw=verificar_paw(captura,"activa" if nombre=="limite_presion" else "ninguna")
    regresion=None
    if args.referencia:
        anterior=max((args.referencia/nombre).glob("banco_*.jsonl"),key=lambda p:p.stat().st_mtime)
        regresion=comparar_referencia(captura,anterior)
    archivo=max(destino.glob("ciclos_*.csv"),key=lambda p:p.stat().st_mtime)
    with archivo.open(encoding="utf-8-sig",newline="") as f:
        filas=list(csv.DictReader(f))[5:]
    if not filas:
        raise SystemExit(f"{nombre}: sin ciclos suficientes.")
    volumen=[float(f["vt_real_ml"]) for f in filas]
    pico=max(float(f["ppico"]) for f in filas)
    resumen.append({"caso":nombre,"parametros":parametros,"ciclos":len(filas),
        "vt_min_ml":min(volumen),"vt_max_ml":max(volumen),
        "vt_media_ml":sum(volumen)/len(volumen),"pico_cmH2O":pico,
        "ciclos_fuera_vt_10ml":sum(abs(v-parametros[0])>10.000001 for v in volumen),
        "cumple_vt_10ml":all(abs(v-parametros[0])<=10.000001 for v in volumen),
        "vt_exigido_en_este_caso":nombre!="limite_presion",
        "version_observada":version,
        "semilla":args.semilla,
        "diagnostico_presion":diagnostico,
        "paw_alta":paw,
        "regresion_ajuste4":regresion,
        "pico_total_cmH2O":pico_total,
        "fuentes_sha256":fuentes_sha,
        "supera_plim":pico_total>parametros[4]/10,
        "error_max_vt_ml":max(abs(v-parametros[0]) for v in volumen),
        "resumen_ciclos":str(archivo)})
args.salida.mkdir(parents=True,exist_ok=True)
salida=args.salida/"resumen_matriz.json"
salida.write_text(json.dumps(resumen,indent=2),encoding="utf-8")
print("Matriz guardada en",salida)
for r in resumen:
    print(r["caso"],"VT fuera de tolerancia:",r["ciclos_fuera_vt_10ml"],"/",r["ciclos"],
          "limite de presion:","FALLA" if r["supera_plim"] else "OK",
          "preventivos:",r["diagnostico_presion"]["bloqueos_preventivos"],
          "cortes:",r["diagnostico_presion"]["cortes_efectivos"],
          "diagnostico:","OK" if r["diagnostico_presion"]["ok"] else "FALLA",
          "PAW_ALTA:","OK" if r["paw_alta"]["ok"] else "FALLA")
fallo=any(r["supera_plim"] or (r["vt_exigido_en_este_caso"] and not r["cumple_vt_10ml"])
    or not r["diagnostico_presion"]["ok"] or not r["paw_alta"]["ok"]
    or (r["regresion_ajuste4"] is not None and not r["regresion_ajuste4"]["ok"])
    for r in resumen)
if fallo:
    print("VALIDACION PENDIENTE: revisar criterios y diagnosticos en resumen_matriz.json.")
    raise SystemExit(1)
print("OK: VT, pico y separacion preventivo/corte efectivo verificados.")
if args.referencia:
    print("OK: S, A, verdad y R identicas a la referencia del ajuste4.")
