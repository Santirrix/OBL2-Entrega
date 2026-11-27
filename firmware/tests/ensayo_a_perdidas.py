"""Banco original contra el sketch real para PC, descartando tramas A como lo hace un USB cargado.

Si una A no llega a tiempo, el banco mantiene los actuadores anteriores (nucleo.py) y el firmware no se
entera. En el Uno fisico (27/11) eso pasaba en ~0,05 % de los ticks y, cuando caia en el tick en que se
cerraba VINSP y empezaba el relleno, el reservorio se vaciaba un tick mas y GestionGases lo tomaba como
pendiente de relleno: GAS_FALLA espuria. Este ensayo lo reproduce en PC.

Modos de descarte:
  cierre:N   la A de uno de cada N ticks en que VINSP pasa de 1 a 0 (el caso observado)
  azar:P     cada A con probabilidad P (semilla fija)
  ninguno

Uso: python ensayo_a_perdidas.py --repo R --firmware host.exe --salida D [--escenario sano] [--duracion 300]
                                  [--modo cierre:1] [--evento caida_o2@60 ...]
Imprime un JSON con A descartadas, plazos vencidos y las L GAS_FALLA/FIO2 del banco.
"""
import argparse
import json
import os
import queue
import random
import subprocess
import sys
import threading
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--repo", type=Path, required=True)
p.add_argument("--firmware", type=Path, required=True)
p.add_argument("--salida", type=Path, required=True)
p.add_argument("--escenario", default="sano")
p.add_argument("--duracion", type=float, default=300)
p.add_argument("--semilla", type=int, default=3)
p.add_argument("--juego", default="prueba02")
p.add_argument("--modo", default="cierre:1")
p.add_argument("--evento", action="append", default=[])
p.add_argument("--parametros", nargs=6, type=int, help="VT FRx10 IEx10 PEEPx10 Plimx10 FiO2; sin esto, los de configuracion.cpp")
a = p.parse_args()
sys.path.insert(0, str(a.repo / "banco_pruebas_estudiantes" / "banco_pruebas"))
from banco_lib.escenarios import PUBLICADOS, parsear_evento  # noqa: E402
from banco_lib.nucleo import Prueba  # noqa: E402
from banco_lib.sensores import JuegoSensores  # noqa: E402
from banco_lib.simulacion import Equipo  # noqa: E402

tipo, _, arg = a.modo.partition(":")
azar = random.Random(a.semilla)


class TransporteConPerdidas:
    descripcion = "sketch C++ real; A descartadas: " + a.modo

    def __init__(self):
        self.proceso = subprocess.Popen([str(a.firmware.resolve()), *map(str, a.parametros or [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.cola, self.resto, self.vinsp = queue.Queue(), b"", 0
        self.cierres = self.descartadas = 0
        self.ticks_descartados = []
        threading.Thread(target=self._leer_proceso, daemon=True).start()

    def _leer_proceso(self):
        while True:
            d = os.read(self.proceso.stdout.fileno(), 4096)
            if not d:
                break
            self.cola.put(d)

    def _filtrar(self, linea):
        if not linea.startswith(b"$A,"):
            return linea
        campos = linea[1:linea.rindex(b"*")].split(b",")
        vinsp = int(campos[4])
        descartar = False
        if tipo == "cierre" and self.vinsp == 1 and vinsp == 0:
            self.cierres += 1
            descartar = self.cierres % int(arg or 1) == 0
        elif tipo == "azar":
            descartar = azar.random() < float(arg)
        self.vinsp = vinsp
        if descartar:
            self.descartadas += 1
            self.ticks_descartados.append(int(campos[1]))
            return b""
        return linea

    def escribir(self, datos):
        self.proceso.stdin.write(datos)
        self.proceso.stdin.flush()

    def leer(self, espera):
        try:
            partes = [self.cola.get(timeout=max(espera, 0))]
        except queue.Empty:
            return b""
        while True:
            try:
                partes.append(self.cola.get_nowait())
            except queue.Empty:
                break
        datos = self.resto + b"".join(partes)
        *lineas, self.resto = datos.split(b"\n")
        return b"".join(self._filtrar(l + b"\n") if l.startswith(b"$A,") else l + b"\n" for l in lineas)

    def cerrar(self):
        self.proceso.stdin.close()
        self.proceso.wait(timeout=5)


t = TransporteConPerdidas()
prueba = Prueba(t, Equipo.desde_archivo(a.repo / "equipo.json"), PUBLICADOS[a.escenario],
                JuegoSensores(a.juego, a.semilla), "prueba", a.duracion, [parsear_evento(e) for e in a.evento],
                a.salida, rapido=True, sin_procesamiento=True, mostrar=lambda texto: None)
res = prueba.ejecutar()
alarmas = []
for linea in open(prueba.ruta_log, encoding="utf-8"):
    r = json.loads(linea)
    if r.get("tipo") == "rx" and r.get("trama") == "L" and r["campos"]["codigo"] in ("GAS_FALLA", "FIO2_BAJA",
                                                                                     "FIO2_ALTA"):
        c = r["campos"]
        alarmas.append([c["tick"], c["codigo"], c["estado"], c["valor"]])
print(json.dumps(dict(motivo=res.motivo_fin, modo=a.modo, escenario=a.escenario, eventos=a.evento,
                      a_descartadas=t.descartadas, plazos_vencidos=res.plazos_vencidos, alarmas=alarmas)))
