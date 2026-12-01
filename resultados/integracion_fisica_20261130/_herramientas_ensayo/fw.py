"""Compila una variante del firmware 0.12.9 (perfil de paciente y bloqueo de watchdog) desde una COPIA del sketch
y la graba en el Uno, reintentando hasta que avrdude verifique el flash completo.

El repo no se modifica: la copia vive en el scratchpad. Escribe fw_<nombre>.json con el hash del HEX, el uso de
memoria, los cambios aplicados y cada intento de grabación.
"""
import argparse, hashlib, json, re, shutil, subprocess, sys, time
from pathlib import Path

REPO = Path(r"D:\Biomed\OBL2-Biomed\OBL2-Entrega")
AQUI = Path(__file__).resolve().parent
TRABAJO = AQUI.parent / "fw"
SKETCHBOOK = AQUI.parent / "sketchbook"
CLI = Path(r"C:\Users\sacos\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe")
AVR = Path(r"C:\Users\sacos\AppData\Local\Arduino15\packages\arduino\tools\avrdude\6.0.1-arduino5")
# Los mismos perfiles que herramientas/uno_fisico/preparar_uno.py (vt, fr_x10, ie_x10, peep_x10, plim_x10, fio2)
CASOS = dict(sano=(400, 200, 20, 150, 350, 100), sdra=(300, 200, 20, 100, 350, 60), epoc=(400, 120, 30, 50, 350, 40))
CAMPOS = ("vt_ml", "fr_x10", "ie_x10", "peep_x10", "plim_x10", "fio2_pct")


def preparar(nombre, caso, watchdog, fuente):
    dst = TRABAJO / nombre / "firmware_base"
    if dst.parent.exists():
        shutil.rmtree(dst.parent)
    shutil.copytree(fuente, dst, ignore=shutil.ignore_patterns("firmware", "arduino_build_*"))
    cpp = dst / "configuracion.cpp"
    t = cpp.read_text(encoding="utf-8")
    for campo, valor in zip(CAMPOS, CASOS[caso]):
        t, n = re.subn(rf"^int {campo}\s*=\s*\d+;", f"int {campo} = {valor};", t, flags=re.M)
        assert n == 1, campo
    cpp.write_text(t, encoding="utf-8")
    h = dst / "configuracion.h"
    t = h.read_text(encoding="utf-8")
    t, n = re.subn(r"const bool ENSAYO_BLOQUEO_WATCHDOG = (true|false);",
                   f"const bool ENSAYO_BLOQUEO_WATCHDOG = {'true' if watchdog else 'false'};", t)
    assert n == 1
    h.write_bytes(t.encode("utf-8"))
    return dst


def compilar(sketch, build, fqbn, sketchbook):
    if build.exists():
        shutil.rmtree(build)
    env = dict(__import__("os").environ)
    if sketchbook:
        env["ARDUINO_DIRECTORIES_USER"] = str(sketchbook)
    r = subprocess.run([str(CLI), "compile", "--fqbn", fqbn, "--build-path", str(build), str(sketch)],
                       capture_output=True, text=True, env=env)
    salida = r.stdout + r.stderr
    if r.returncode:
        sys.exit("compilación fallida:\n" + salida)
    flash = re.search(r"usa (\d+) bytes", salida)
    sram = re.search(r"usan (\d+) bytes", salida)
    return int(flash.group(1)), int(sram.group(1))


def grabar(hexf, puerto, intentos=8):
    log = []
    for i in range(1, intentos + 1):
        r = subprocess.run([str(AVR / "bin/avrdude.exe"), f"-C{AVR / 'etc/avrdude.conf'}", "-patmega328p", "-carduino",
                            f"-P{puerto}", "-b115200", "-D", f"-Uflash:w:{hexf}:i"], capture_output=True, text=True)
        out = r.stdout + r.stderr
        ok = "bytes of flash verified" in out
        error = next((l.strip() for l in out.splitlines() if "mismatch" in l or "not in sync" in l), None)
        log.append(dict(intento=i, verificado=ok, error=error))
        print(f"  grabación {i}: {'VERIFICADA' if ok else error}")
        if ok:
            return log
        time.sleep(1)
    sys.exit("no se pudo grabar con verificación")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--caso", choices=CASOS, required=True)
    ap.add_argument("--watchdog", action="store_true")
    ap.add_argument("--puerto", default="COM7")
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--fuente", type=Path, default=REPO / "firmware" / "firmware_base")
    ap.add_argument("--fqbn", default="arduino:avr:uno")
    ap.add_argument("--sketchbook", type=Path)
    ap.add_argument("--version", default="0.12.9-vol")
    ap.add_argument("--sufijo", default="")
    a = ap.parse_args()
    nombre = a.caso + ("_watchdog" if a.watchdog else "") + a.sufijo
    sketch = preparar(nombre, a.caso, a.watchdog, a.fuente)
    build = TRABAJO / nombre / "build"
    flash, sram = compilar(sketch, build, a.fqbn, a.sketchbook)
    hexf = build / "firmware_base.ino.hex"
    print(f"{nombre}: flash {flash} B, SRAM {sram} B")
    intentos = grabar(hexf, a.puerto)
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    sucio = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "firmware"], capture_output=True, text=True).stdout
    info = dict(variante=nombre, commit_repo=commit, fuentes_firmware_modificadas_en_repo=bool(sucio.strip()),
                version=a.version, fuente=str(a.fuente), parametros_por_defecto=dict(zip(CAMPOS, CASOS[a.caso])),
                ensayo_bloqueo_watchdog=a.watchdog, placa=a.fqbn, flash_bytes=flash, sram_bytes=sram,
                hex_sha256=hashlib.sha256(hexf.read_bytes()).hexdigest(), grabacion=intentos,
                cambios_sobre_repo="solo los seis valores por defecto de configuracion.cpp"
                                   + (" y ENSAYO_BLOQUEO_WATCHDOG=true" if a.watchdog else ""))
    a.salida.mkdir(parents=True, exist_ok=True)
    (a.salida / f"fw_{nombre}.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
