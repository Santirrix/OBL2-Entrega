"""Sketch real con los mismos siete perfiles de la prueba Wokwi."""
import argparse
import json
import queue
import subprocess
import sys
import threading
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--repo", type=Path, required=True)
p.add_argument("--firmware", type=Path, required=True)
p.add_argument("--salida", type=Path, required=True)
p.add_argument("--caso", default="todas")
a = p.parse_args()
fw = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(fw / "simulacion"))
sys.path.insert(0, str(a.repo.resolve() / "banco_pruebas_estudiantes/banco_pruebas"))
from ensayo_gases import Enlace
from ensayo_fio2 import CASOS, probar
from banco_lib.protocolo import armar, parsear
if a.caso != "todas" and a.caso not in CASOS: p.error("Caso desconocido")
resultados = []
for caso in CASOS if a.caso == "todas" else [a.caso]:
    proc = subprocess.Popen([str(a.firmware.resolve()), "400", "200", "20", "150", "350", "50"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    cola = queue.Queue()
    def recibir():
        for l in iter(proc.stdout.readline, b""): cola.put(l)
        cola.put(None)
    threading.Thread(target=recibir, daemon=True).start()
    def leer():
        try:
            l = cola.get(timeout=.1)
            if l is None: raise RuntimeError("Host termino antes de completar el ensayo")
            return l
        except queue.Empty: return b""
    def escribir(datos): proc.stdin.write(datos); proc.stdin.flush()
    def terminar(e):
        proc.stdin.close()
        proc.wait(timeout=5)
        if proc.returncode: raise RuntimeError("Error del host: " + proc.stderr.read().decode(errors="replace"))
        while True:
            l = cola.get(timeout=5)
            if l is None: break
            e.raw.extend(l)
            t, c = parsear(l.decode())
            e.rows.append({"tipo": "rx", "trama": t, "campos": c})
    raw, rows = bytearray(), []
    dest = a.salida / caso
    try: resultados.append(probar(Enlace(leer, escribir, parsear, raw, rows), armar, fw, dest, caso, terminar))
    finally:
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "transporte_recibido.txt").write_bytes(raw)
        if proc.poll() is None: proc.terminate(); proc.wait(timeout=5)
a.salida.mkdir(parents=True, exist_ok=True)
(a.salida / "verificacion_fio2_host.json").write_text(json.dumps({"ok": True, "firmware": "0.9.11-com", "casos": resultados}, indent=2) + "\n", encoding="utf-8")
