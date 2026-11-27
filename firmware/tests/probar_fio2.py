"""FiO2: unitarios, sketch real, regresion compacta y cinco fallas del banco.

--continuar comprueba fuentes y evidencias antes de reutilizar pasos aprobados.
Un bloqueo de App Control deja la prueba incompleta; no se altera la politica.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--repo", type=Path, default=Path("."))
p.add_argument("--fuentes", type=Path)
p.add_argument("--salida", type=Path, default=Path("resultados/fase5_fio2"))
p.add_argument("--duracion", type=int, default=300)
p.add_argument("--continuar", action="store_true")
p.add_argument("--incluir-alimentacion", action="store_true", help="Usado por probar_alimentacion.py")
p.add_argument("--incluir-com", action="store_true", help="Usado por probar_com.py")
a = p.parse_args()
if a.duracion < 180: p.error("Usar al menos 180 s para falla, sondeos y recuperacion")
repo = a.repo.resolve()
fw = a.fuentes.resolve() if a.fuentes else repo / "firmware"
dest = a.salida.resolve()
dest.mkdir(parents=True, exist_ok=True)
build = fw / "tests/build"
build.mkdir(parents=True, exist_ok=True)
diario = dest / "continuacion_fio2.json"
resumen = dest / ("verificacion_alimentacion.json" if a.incluir_alimentacion else "verificacion_fio2.json")
if a.incluir_com:resumen=dest/"verificacion_com.json"


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def fuentes():
    return {p.relative_to(fw).as_posix(): sha(p) for p in sorted(fw.rglob("*"))
            if p.is_file() and p.suffix in (".cpp", ".ino", ".h", ".py", ".wasm", ".mjs") and "build" not in p.relative_to(fw).parts}


def inventario(paths):
    archivos = set()
    for path in paths:
        if not path.exists(): raise RuntimeError("Falta evidencia: " + str(path))
        archivos.update(x for x in path.rglob("*") if x.is_file()) if path.is_dir() else archivos.add(path)
    return {str(x): sha(x) for x in sorted(archivos)}


try:
    if a.continuar:
        estado = json.loads(diario.read_text(encoding="utf-8"))
        if estado["fuentes"] != fuentes() or estado["duracion"] != a.duracion or estado["repo"] != str(repo) or estado.get("incluye_alimentacion",False)!=a.incluir_alimentacion or estado.get("incluye_com",False)!=a.incluir_com:
            raise RuntimeError("Fuentes, repo o duracion cambiaron; no se reutilizan resultados incompatibles")
        for nombre, paso in estado["pasos"].items():
            if any(not Path(x).is_file() or sha(Path(x)) != h for x, h in paso.items()):
                raise RuntimeError("Evidencia/binario modificado en " + nombre)
    else:
        if diario.exists(): raise RuntimeError("La carpeta ya tiene un ensayo. Usar --continuar o una salida nueva")
        estado = {"fuentes": fuentes(), "duracion": a.duracion, "repo": str(repo), "incluye_alimentacion":a.incluir_alimentacion,"incluye_com":a.incluir_com,"pasos": {}}
        diario.write_text(json.dumps(estado, indent=2) + "\n", encoding="utf-8")
except (OSError, ValueError, KeyError, RuntimeError) as error:
    print("No se puede iniciar/continuar:", error)
    raise SystemExit(1)


def guardar(): diario.write_text(json.dumps(estado, indent=2) + "\n", encoding="utf-8")


def paso(nombre, comando=None, archivos=(), accion=None):
    if nombre in estado["pasos"]:
        print("REUTILIZADO", nombre, flush=True)
        return
    print("PASO", nombre, flush=True)
    resumen.write_text(json.dumps({"ok": False, "firmware": "0.9.11-com", "paso_pendiente": nombre}) + "\n")
    try:
        log = dest / "logs" / (nombre + ".txt")
        log.parent.mkdir(parents=True, exist_ok=True)
        if comando:
            with log.open("w", encoding="utf-8") as f:
                try: subprocess.run([str(v) for v in comando], check=True, stdout=f, stderr=subprocess.STDOUT)
                finally: f.flush(); print(log.read_text(encoding="utf-8", errors="replace"), end="", flush=True)
        if accion: accion()
        estado["pasos"][nombre] = inventario([*archivos, *([log] if comando else [])])
        guardar()
    except (OSError, subprocess.CalledProcessError, AssertionError, RuntimeError) as error:
        resumen.write_text(json.dumps({"ok": False, "firmware": "0.9.11-com", "paso_pendiente": nombre,
                                      "error": str(error), "reanudable": True}, indent=2) + "\n", encoding="utf-8")
        print("INCOMPLETA:", error, flush=True)
        print("Para reintentar el mismo paso/binario, repetir el comando con --continuar. No se omite ni aprueba el paso.", flush=True)
        raise SystemExit(1)


cc = ["g++", "-std=c++11", "-Wall", "-Wextra", "-Werror", "-I" + str(fw / "tests")]
units = [("fio2", ["alarmas_fio2.cpp"]), ("gases", ["gestion_gases.cpp"]),
         ("paw_alta", ["alarma_paw_alta.cpp"]), ("paw_baja", ["alarma_paw_baja.cpp"]),
         ("peep_baja", ["alarma_peep_baja.cpp"]), ("vt_alto", ["alarma_vt_alto.cpp"]),
         ("vt_bajo", ["alarma_vt_bajo.cpp"]), ("apnea", ["alarma_apnea.cpp"]),
         ("control_unitario", ["control.cpp", "gestion_gases.cpp", "alarma_apnea.cpp", "configuracion.cpp",
                               "calibracion_mezclador.cpp", "medicion_flujo.cpp", "medicion_o2.cpp"])]
for nombre, cpp in units:
    exe = build / (nombre + ".exe")
    paso("compilar_" + nombre, [*cc, fw / "tests" / (nombre + ".cpp"),
                               *[fw / "firmware_base" / n for n in cpp], "-o", exe], [exe])
    paso("unitario_" + nombre, [exe])
host = build / "control_host.exe"
paso("compilar_host", [*cc, fw / "tests/firmware_host.cpp", *sorted((fw / "firmware_base").glob("*.cpp")), "-o", host], [host])
paso("oraculo_fio2", [sys.executable, fw / "tests/test_verificar_fio2.py"])
paso("oraculo_gas", [sys.executable, fw / "tests/test_verificar_gases.py"])
paso("enlace_gas", [sys.executable, fw / "tests/test_enlace_gases.py", repo])
for nombre in ("paw_alta", "paw_baja", "peep_baja", "vt_alto", "vt_bajo"):
    out = dest / "regresion_protocolo" / nombre
    cmd = [sys.executable, fw / "tests" / ("protocolo_" + nombre + ".py"), "--repo", repo, "--firmware", host]
    if nombre not in ("paw_alta", "paw_baja"): cmd += ["--salida", out]
    paso("protocolo_" + nombre, cmd, [out] if nombre not in ("paw_alta", "paw_baja") else [])
paso("nueva_sesion_fio2", [sys.executable, fw / "tests/sesion_fio2.py", "--repo", repo,
                           "--firmware", host, "--salida", dest / "nueva_sesion"], [dest / "nueva_sesion"])
paso("protocolo_fio2", [sys.executable, fw / "tests/protocolo_fio2_host.py", "--repo", repo,
                        "--firmware", host, "--salida", dest / "protocolo"], [dest / "protocolo"])
paso("fixture_gases", [sys.executable, fw / "tests/protocolo_gases_host.py", "--repo", repo,
                       "--firmware", host, "--salida", dest / "fixture_gases"], [dest / "fixture_gases"])
paso("matriz", [sys.executable, fw / "tests/matriz_host.py", "--repo", repo, "--fuentes", fw,
                 "--ejecutable", host, "--duracion", a.duracion, "--salida", dest / "matriz"], [dest / "matriz"])
sys.path.insert(0, str(fw / "simulacion"))
from verificar_fio2 import verificar
from verificar_gases import verificar as verificar_gas


def validar_normales():
    resultados = []
    for cap in sorted((dest / "matriz").rglob("banco_*.jsonl")):
        r, g = verificar(cap, fw), verificar_gas(cap, fw, "ninguna")
        if not r["ok"] or r["observadas"] or not g["ok"]: raise AssertionError((r, g))
        resultados.append(r)
    if len(resultados) != 7: raise AssertionError("Se requieren siete capturas de regresion")
    (dest / "verificacion_fio2_normales.json").write_text(json.dumps(resultados, indent=2) + "\n", encoding="utf-8")


paso("fio2_sin_falsas_alarmas", archivos=[dest / "verificacion_fio2_normales.json"], accion=validar_normales)
for nombre, fio, eventos in [
    ("o2_bloqueada", 100, ["caida_o2@60", "fin_evento@90"]),
    ("aire_bloqueada", 21, ["caida_aire@60", "fin_evento@90"]),
    ("aire_sin_uso", 100, ["caida_aire@60", "fin_evento@90"]),
    ("o2_degradada", 100, ["caida_o2:1.2@60", "fin_evento@90"]),
    ("ambas", 100, ["caida_o2@60", "caida_aire@70", "fin_evento@90", "fin_evento@110"])]:
    out = dest / "gas_banco" / nombre
    cmd = [sys.executable, fw / "tests/banco_host.py", "--repo", repo, "--firmware", host, "--duracion", a.duracion,
           "--parametros", 400, 200, 20, 150, 350, fio, "--salida", out]
    for evento in eventos: cmd += ["--evento", evento]
    paso("banco_" + nombre, cmd, [out])
    def validar(out=out, nombre=nombre):
        cap = max(out.glob("banco_*.jsonl"), key=lambda x: x.stat().st_mtime)
        r, g = verificar(cap, fw), verificar_gas(cap, fw)
        if not r["ok"] or not g["ok"]: raise AssertionError((r, g))
        if nombre == "o2_degradada" and not any(x["linea"] == 2 and x["estado"] == 2 for x in g["cambios_lineas"]):
            raise AssertionError("No se observo O2 degradada")
        if nombre == "ambas" and not all(g["bloqueos"]): raise AssertionError("No se bloquearon ambas lineas")
        (out.parent / (nombre + "_verificacion.json")).write_text(json.dumps({"ok": True, "fio2": r, "gas": g}, indent=2) + "\n", encoding="utf-8")
    paso("validar_" + nombre, archivos=[out.parent / (nombre + "_verificacion.json")], accion=validar)

if a.incluir_alimentacion:
    from verificar_alimentacion import verificar as verificar_alim
    exe=build/"alimentacion.exe"
    paso("compilar_alimentacion",[*cc,fw/"tests/alimentacion.cpp",fw/"firmware_base/alarma_alimentacion.cpp","-o",exe],[exe])
    paso("unitario_alimentacion",[exe])
    paso("oraculo_alimentacion",[sys.executable,fw/"tests/test_verificar_alimentacion.py"])
    paso("sesion_alimentacion",[sys.executable,fw/"tests/sesion_alimentacion.py","--repo",repo,"--firmware",host,"--salida",dest/"sesion_alimentacion"],[dest/"sesion_alimentacion"])
    paso("protocolo_alimentacion",[sys.executable,fw/"tests/protocolo_alimentacion_host.py","--repo",repo,"--firmware",host,"--salida",dest/"alimentacion"],[dest/"alimentacion"])
    wd=build/"host_watchdog_alim.exe"
    paso("compilar_watchdog_alim",[*cc,"-DPRUEBA_HOST","-DPRUEBA_WATCHDOG_PERSISTENTE",fw/"tests/firmware_host.cpp",*sorted((fw/"firmware_base").glob("*.cpp")),"-o",wd],[wd])
    paso("watchdog_y_alim",[sys.executable,fw/"tests/protocolo_alimentacion_host.py","--repo",repo,"--firmware",wd,"--caso","falla_recuperacion","--watchdog-simulado","--salida",dest/"watchdog_alim"],[dest/"watchdog_alim"])
    out=dest/"banco_alimentacion"
    paso("banco_alimentacion",[sys.executable,fw/"tests/banco_host.py","--repo",repo,"--firmware",host,"--duracion",a.duracion,"--evento","falla_alimentacion@60","--evento","fin_evento@90","--salida",out],[out])
    def validar_alimentacion():
        cap=max(out.glob("banco_*.jsonl"),key=lambda x:x.stat().st_mtime)
        r=verificar_alim(cap)
        assert r["ok"] and [x["estado"] for x in r["observadas"]]==[1,0],r
        normal=max((dest/"matriz/sano").glob("banco_*.jsonl"),key=lambda x:x.stat().st_mtime)
        def ticks(p):
            with p.open(encoding="utf-8") as f:return [x for l in f if (x:=json.loads(l))["tipo"]=="tick"]
        real,base=ticks(cap),ticks(normal)
        assert len(real)==len(base)
        assert all(x["s"][:4]==y["s"][:4] and x["a"][:4]==y["a"][:4] for x,y in zip(real,base)),"ALIM modifico la neumatica"
        r["ticks_neumaticos_identicos_a_sano"]=len(real)
        for c in (dest/"matriz").rglob("banco_*.jsonl"):
            v=verificar_alim(c);assert v["ok"] and not v["observadas"],v
        (dest/"verificacion_banco_alimentacion.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
    paso("validar_banco_alimentacion",archivos=[dest/"verificacion_banco_alimentacion.json"],accion=validar_alimentacion)

if a.incluir_com:
    bits=build/"uart_bits.exe"
    paso("compilar_uart_bits",[*cc,fw/"tests/uart_bits.cpp","-o",bits],[bits])
    paso("unitario_uart_bits",[bits])
    excom=build/"com.exe"
    paso("compilar_com",[*cc,fw/"tests/com.cpp",fw/"firmware_base/enlace_procesamiento.cpp","-o",excom],[excom])
    paso("unitario_com",[excom])
    paso("oraculo_com",[sys.executable,fw/"tests/test_verificar_com.py"])
    cmhost=build/"com_host.exe"
    paso("compilar_host_com",[*cc,"-DENSAYO_COM_PROCESAMIENTO=1",fw/"tests/firmware_host.cpp",*sorted((fw/"firmware_base").glob("*.cpp")),"-o",cmhost],[cmhost])
    paso("sesion_com",[sys.executable,fw/"tests/sesion_com.py","--repo",repo,"--firmware",cmhost,"--salida",dest/"sesion_com"],[dest/"sesion_com"])
    paso("protocolo_com",[sys.executable,fw/"tests/protocolo_com_host.py","--repo",repo,"--firmware",cmhost,"--salida",dest/"com"],[dest/"com"])

resultado={"ok": True, "firmware": "0.9.11-com", "pasos_aprobados": list(estado["pasos"]),
                              "perfiles_fio2": json.loads((dest / "protocolo/verificacion_fio2_host.json").read_text()),
                              "matriz": str(dest / "matriz/resumen_matriz.json"),
                              "alcance": "PC; Wokwi, AVR/SRAM y placa fisica pendientes de sus ensayos"}
if a.incluir_alimentacion:
    resultado["alimentacion"]=json.loads((dest/"alimentacion/verificacion_alimentacion_host.json").read_text())
    resultado["watchdog"]=json.loads((dest/"watchdog_alim/verificacion_alimentacion_host.json").read_text())
    resultado["banco_alimentacion"]=json.loads((dest/"verificacion_banco_alimentacion.json").read_text())
if a.incluir_com:resultado["com"]=json.loads((dest/"com/verificacion_com_host.json").read_text())
resumen.write_text(json.dumps(resultado,indent=2)+"\n",encoding="utf-8")
print("OK: FIO2_ALTA/BAJA, GAS_FALLA, activacion, recuperacion y regresion compacta.")
if a.incluir_alimentacion:print("OK: ALIM_FALLA 100ms/1s, bit0, buzzer, watchdog, continuidad y regresion.")
if a.incluir_com:print("OK: COM_FALLA perdida/recuperacion, CRC, replay, snapshot, 3HB y reloj independiente.")
