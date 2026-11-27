"""Selecciona banco físico/watchdog de 0.12.4 y restaura la configuración previa."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ARCHIVOS = ("configuracion.h", "configuracion.cpp")
PARAMETROS = ("vt_ml", "fr_x10", "ie_x10", "peep_x10", "plim_x10", "fio2_pct")
CASOS = dict(sano=(400, 200, 20, 150, 350, 100), sdra=(300, 200, 20, 100, 350, 60),
             epoc=(400, 120, 30, 50, 350, 40), adicional1=(400, 160, 20, 80, 350, 50),
             adicional2=(400, 120, 30, 50, 350, 80), adicional3=(400, 200, 20, 100, 350, 21),
             limite_presion=(400, 200, 20, 150, 350, 100))


def sha(datos):
    return hashlib.sha256(datos).hexdigest()


def normalizado(path):
    return sha((path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").rstrip()+"\n").encode())


def sustituir(texto, patron, reemplazo):
    nuevo, n = re.subn(patron, reemplazo, texto, flags=re.M)
    if n != 1:
        raise ValueError("Campo ausente o duplicado: " + patron)
    return nuevo


def preparar(repo, respaldo, perfil, caso="sano"):
    repo, respaldo = Path(repo).resolve(), Path(respaldo).resolve()
    fw = repo / "firmware/firmware_base"
    h = (fw / ARCHIVOS[0]).read_text(encoding="utf-8-sig")
    if not re.search(r'^#define VERSION_CLINICA "0\.12\.4-vol"$', h, re.M):
        raise ValueError("Se requiere 0.12.4-vol; no sobrescribir otra versión del equipo")
    manifest = repo / "docs/evidencias/congelamiento0124/fuentes_mcu.json"
    fuentes = json.loads(manifest.read_text(encoding="utf-8"))["fuentes_normalizadas_sha256"]
    exceptuados = {"firmware/firmware_base/"+n for n in ARCHIVOS}
    errores = [n for n, digest in fuentes.items()
               if n.replace("\\", "/") not in exceptuados and normalizado(repo/n) != digest]
    if errores:
        raise ValueError("Fuentes distintas del congelamiento: " + ", ".join(errores))
    ruta = respaldo / "respaldo.json"
    actuales = {n: sha((fw/n).read_bytes()) for n in ARCHIVOS}
    if ruta.exists():
        m = json.loads(ruta.read_text(encoding="utf-8"))
        if m["repo"] != str(repo):
            raise ValueError("El respaldo pertenece a otro repositorio")
        if actuales not in (m["original_sha256"], m["ultimo_sha256"]):
            raise ValueError("Configuración editada después del preparador; conservar y revisar antes de sobrescribir")
        for n, digest in m["original_sha256"].items():
            if sha((respaldo/n).read_bytes()) != digest:
                raise ValueError("Respaldo alterado: " + n)
    else:
        if perfil == "restaurar":
            raise ValueError("No existe el respaldo original")
        if respaldo.exists():
            raise ValueError("Usar una carpeta de respaldo nueva")
        # Verificar las fuentes congeladas; se permite seleccionar otros parámetros
        # en las dos configuraciones, que se respaldan byte por byte.
        respaldo.mkdir(parents=True, exist_ok=False)
        for n in ARCHIVOS:
            (respaldo/n).write_bytes((fw/n).read_bytes())
        m = dict(repo=str(repo), creado_utc=datetime.now(timezone.utc).isoformat(),
                 original_sha256=actuales, ultimo_sha256=actuales)
        ruta.write_text(json.dumps(m, indent=2)+"\n", encoding="utf-8")

    if perfil == "restaurar":
        datos = {n: (respaldo/n).read_bytes() for n in ARCHIVOS}
    else:
        flags = dict(MODO_INGENIERIA=1, ENSAYO_WOKWI_TX_USB=0, ENSAYO_UART_SOFTWARE=1,
                     ENSAYO_EQUIPO=0, ENSAYO_COM_PROCESAMIENTO=0, ENSAYO_TIEMPOS_MCU=0,
                     ENSAYO_DIAGNOSTICO_USB=0, ENSAYO_DIAGNOSTICO_CONTROL=0,
                     ENSAYO_DIAGNOSTICO_RECURSOS=0, MODO_CONTROL_VENTILACION=1,
                     ENSAYO_CALIBRACION_MEZCLADOR=0, ENSAYO_O2_ADC_AIRE=0,
                     ENSAYO_CALIBRACION_JERINGA=0, ENSAYO_FALLO_SECUENCIADOR=0)
        for n, v in flags.items():
            h = sustituir(h, r"^#define "+n+r" \d+[ \t]*$", f"#define {n} {v}")
        h = sustituir(h, r"const bool ENSAYO_BLOQUEO_WATCHDOG = (?:true|false);",
                      "const bool ENSAYO_BLOQUEO_WATCHDOG = "+("true" if perfil == "watchdog" else "false")+";")
        cpp = (fw / ARCHIVOS[1]).read_text(encoding="utf-8-sig")
        valores = CASOS["sano" if perfil == "watchdog" else caso]
        for n, v in zip(PARAMETROS, valores):
            cpp = sustituir(cpp, r"^(int "+n+r"\s*=\s*)\d+(\s*;)",
                            lambda match, v=v: match[1]+str(v)+match[2])
        datos = {ARCHIVOS[0]: h.encode("utf-8"), ARCHIVOS[1]: cpp.encode("utf-8")}
    for n, contenido in datos.items():
        (fw/n).write_bytes(contenido)
    m.update(ultimo_sha256={n: sha(v) for n, v in datos.items()}, perfil=perfil,
             caso="sano" if perfil == "watchdog" else caso,
             actualizado_utc=datetime.now(timezone.utc).isoformat())
    ruta.write_text(json.dumps(m, indent=2)+"\n", encoding="utf-8")
    return m


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--respaldo", type=Path, required=True)
    p.add_argument("--perfil", choices=("banco", "watchdog", "restaurar"), required=True)
    p.add_argument("--escenario", choices=CASOS, default="sano")
    a = p.parse_args()
    try:
        m = preparar(a.repo, a.respaldo, a.perfil, a.escenario)
    except Exception as exc:
        p.exit(1, "NO PREPARADO: "+str(exc)+"\n")
    print("OK: perfil", a.perfil, "caso", m["caso"], "; constantes sin cambios.")
    print("Respaldo:", a.respaldo.resolve())
    print("Sketch:", (a.repo/"firmware/firmware_base/firmware_base.ino").resolve())
    if a.perfil != "restaurar":
        print("MODO_INGENIERIA=1; WOKWI_TX_USB=0; UART=1; bloqueo watchdog="+str(a.perfil=="watchdog"))
        print("Compilar/cargar con Arduino Uno (OBL2 compacto). Guardar flash/SRAM y cerrar Monitor Serie.")
    else:
        print("Restaurados los dos archivos originales. Esto NO vuelve a cargar la placa.")


if __name__ == "__main__":
    main()
