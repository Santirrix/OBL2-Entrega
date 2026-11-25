"""Compatibilidad y huella de una corrida GAS interrumpida; no ejecuta binarios."""
import hashlib
import json
from pathlib import Path

VERSION = "0.9.11-com"
ESTADO = "continuacion_gases.json"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def exigir(condicion, mensaje):
    if not condicion:
        raise RuntimeError(mensaje)


def leer_fin(path):
    with path.open("rb") as f:
        f.seek(max(0, path.stat().st_size - 65536))
        for line in reversed(f.read().splitlines()):
            try:
                r = json.loads(line)
            except (ValueError, UnicodeError):
                continue
            if r.get("tipo") == "fin":
                return r
    raise RuntimeError("Captura sin cierre: " + str(path))


def comprobar_compatibilidad(firmware, salida, duracion):
    fw, out = Path(firmware).resolve(), Path(salida).resolve()
    reg = out / "regresion"
    reporte = reg / "verificacion_apnea.json"
    exigir(reporte.is_file(), "Falta la regresion previa; ejecutar sin --continuar.")
    datos = json.loads(reporte.read_text(encoding="utf-8"))
    exigir(datos.get("ok") is True and datos.get("firmware") == VERSION,
           "La regresion anterior no esta aprobada para " + VERSION)
    matrices = list(reg.rglob("resumen_matriz.json"))
    exigir(len(matrices) == 1, "Debe existir una unica matriz de regresion previa.")
    matriz = json.loads(matrices[0].read_text(encoding="utf-8"))
    exigir(len(matriz) == 7, "Matriz previa incompleta.")
    core = {p.relative_to(fw).as_posix(): sha(p)
            for p in sorted((fw / "firmware_base").glob("*"))
            if p.is_file() and p.suffix in (".cpp", ".h", ".ino")}
    for caso in matriz:
        exigir(caso.get("fuentes_sha256") == core,
               "Firmware o constantes cambiaron desde la regresion; no se puede reutilizar.")
        exigir(caso.get("version_observada") == VERSION and not caso.get("supera_plim"),
               "Matriz previa incompatible o presion fuera de limite.")
        exigir(not caso.get("vt_exigido_en_este_caso") or caso.get("cumple_vt_10ml"),
               "La matriz previa no cumple VT.")
        exigir(caso.get("paw_alta", {}).get("ok") is True and
               caso.get("diagnostico_presion", {}).get("ok") is True,
               "La matriz previa tiene verificaciones pendientes.")
    capturas = list(reg.rglob("banco_*.jsonl"))
    exigir(len(capturas) >= 14, "Faltan capturas de la regresion previa.")
    for cap in capturas:
        with cap.open(encoding="utf-8") as f:
            inicio = json.loads(f.readline())
        fin = leer_fin(cap)
        exigir(inicio.get("tipo") == "inicio" and inicio.get("duracion_s", 0) >= duracion,
               "La regresion previa no alcanza la duracion solicitada: " + str(cap))
        exigir(fin.get("motivo") == "FIN" and fin.get("ticks", 0) >= duracion * 100 and
               not any(fin.get(k, 0) for k in ("tramas_invalidas", "a_atrasadas", "reinicios")),
               "Captura previa incompleta o con errores: " + str(cap))
    binarios = {n: fw / "tests/build" / n for n in ("control_host.exe", "gases.exe")}
    for p in binarios.values():
        exigir(p.is_file(), "Falta un binario ya compilado: " + str(p))
    dependencias = [fw / "tests/gases.cpp", fw / "firmware_base/gestion_gases.cpp",
                    fw / "firmware_base/gestion_gases.h", fw / "firmware_base/calibracion_sensores.h",
                    fw / "firmware_base/sensores_actuadores.h"]
    exigir(all(p.is_file() for p in dependencias), "Faltan fuentes del unitario de gases.")
    exigir(all(p.stat().st_mtime_ns <= binarios["gases.exe"].stat().st_mtime_ns for p in dependencias),
           "Una fuente del unitario es posterior a gases.exe; compilar de nuevo sin --continuar.")
    exigir(binarios["control_host.exe"].stat().st_mtime_ns <= matrices[0].stat().st_mtime_ns,
           "control_host.exe fue reemplazado despues de la matriz; no se puede reutilizar.")
    core["tests/gases.cpp"] = sha(fw / "tests/gases.cpp")
    for nombre in ("firmware_host.cpp", "Arduino.h", "SoftwareSerial.h"):
        p = fw / "tests" / nombre
        exigir(p.is_file(), "Falta fuente del host: " + str(p))
        exigir(p.stat().st_mtime_ns <= binarios["control_host.exe"].stat().st_mtime_ns,
               "El host tiene fuentes mas recientes; ejecutar sin --continuar.")
        core["tests/" + nombre] = sha(p)
    return {
        "schema": 1, "firmware": VERSION, "duracion": duracion,
        "fuentes_sha256": core,
        "binarios_sha256": {k: sha(v) for k, v in binarios.items()},
        "regresion_sha256": {p.relative_to(reg).as_posix(): sha(p)
                             for p in sorted(reg.rglob("*")) if p.is_file()},
    }


def guardar_estado(firmware, salida, duracion):
    state = comprobar_compatibilidad(firmware, salida, duracion)
    (Path(salida) / ESTADO).write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return state


def preparar_continuacion(firmware, salida, duracion):
    state = comprobar_compatibilidad(firmware, salida, duracion)
    archivo = Path(salida) / ESTADO
    if archivo.exists():
        exigir(json.loads(archivo.read_text(encoding="utf-8")) == state,
               "Fuentes, binarios o evidencias cambiaron desde el punto de continuacion.")
    else:
        # Compatibilidad con el orquestador anterior, que no guardaba un punto de control.
        archivo.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return state
