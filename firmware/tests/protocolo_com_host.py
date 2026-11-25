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
from ensayo_com import CASOS, probar
from ensayo_alimentacion import comparar
from banco_lib.protocolo import armar, parsear
if a.caso != "todas" and a.caso not in CASOS: p.error("Caso desconocido")
resultados = []
for caso in CASOS if a.caso == "todas" else [a.caso]:
  pares=[]
  for referencia in (True,False):
    proc = subprocess.Popen([str(a.firmware.resolve()), "400", "200", "20", "150", "350", "100"],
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
    dest = a.salida / caso / ("referencia" if referencia else "falla")
    try: pares.append(probar(Enlace(leer, escribir, parsear, raw, rows), armar, fw, dest, caso, terminar, lambda e,k,c: (e.escribir(b"@T,7500\n"),e.hasta(lambda t,x:t=="L" and x["codigo"]=="COM_FALLA" and x["estado"]==1)) if c=="sin_ticks" and k==501 and not referencia else None, referencia=referencia))
    finally:
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "transporte_recibido.txt").write_bytes(raw)
        if proc.poll() is None: proc.terminate(); proc.wait(timeout=5)
  resultados.append({"caso":caso,"ok":True,"referencia":pares[0],"falla":pares[1],"control":comparar(pares[1],pares[0])})
a.salida.mkdir(parents=True, exist_ok=True)
(a.salida / "verificacion_com_host.json").write_text(json.dumps({"ok": True, "firmware": "0.9.11-com", "casos": resultados}, indent=2) + "\n", encoding="utf-8")
