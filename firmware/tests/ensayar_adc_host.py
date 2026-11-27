"""Banco docente contra el sketch C++ real: calibracion O2 o ventilacion."""
import argparse
from pathlib import Path
import os
import queue
import subprocess
import sys
import threading


class TransporteHost:
    descripcion = "firmware ADC C++ real, transporte de escritorio"
    def __init__(self,exe,parametros=()):
        self.p = subprocess.Popen([str(exe.resolve()),*[str(v) for v in parametros]],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.q = queue.Queue()
        threading.Thread(target=self.recibir,daemon=True).start()
    def recibir(self):
        while True:
            b = os.read(self.p.stdout.fileno(),4096)
            if not b:
                break
            self.q.put(b)
    def escribir(self,b):
        self.p.stdin.write(b);self.p.stdin.flush()
    def leer(self,espera):
        try:
            partes = [self.q.get(timeout=max(espera,0))]
        except queue.Empty:
            if self.p.poll() is not None:
                raise RuntimeError(f"El firmware de escritorio termino con codigo {self.p.returncode}; comprobar PATH de MSYS2")
            return b""
        while True:
            try:
                partes.append(self.q.get_nowait())
            except queue.Empty:
                return b"".join(partes)
    def cerrar(self):
        self.p.stdin.close();self.p.wait(timeout=5)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path("."))
    p.add_argument("--firmware",type=Path,required=True)
    p.add_argument("--salida",type=Path,required=True)
    p.add_argument("--juego",choices=("prueba02","lote01"),default="prueba02")
    p.add_argument("--semilla",type=int,default=1)
    p.add_argument("--modo",choices=("calibracion_o2","jeringa","prueba"),default="calibracion_o2")
    p.add_argument("--duracion",type=float,default=30)
    a = p.parse_args()
    if a.salida.exists() and any(a.salida.iterdir()):
        p.error("La salida debe estar vacia o ser nueva")
    sys.path.insert(0,str(a.repo.resolve()/"banco_pruebas_estudiantes/banco_pruebas"))
    from banco_lib.nucleo import Prueba
    from banco_lib.simulacion import Equipo
    from banco_lib.escenarios import PUBLICADOS
    from banco_lib.sensores import JuegoSensores
    from banco_lib import informe
    prueba = Prueba(TransporteHost(a.firmware),Equipo.desde_archivo(a.repo/"equipo.json"),
                   PUBLICADOS["sano"],JuegoSensores(a.juego,a.semilla),a.modo,a.duracion,[],a.salida,
                   rapido=True,sin_procesamiento=True,mostrar=lambda s:None)
    res = prueba.ejecutar()
    informe.generar(res,prueba.ruta_informe,prueba.ruta_ciclos)
    print("FIN",res.motivo_fin,"invalidas",res.tramas_invalidas,"atrasadas",res.a_atrasadas,"plazos",res.plazos_vencidos)
    print("Captura",prueba.ruta_log)
    print("Informe",prueba.ruta_informe)
    if res.motivo_fin!="FIN" or res.tramas_invalidas or res.a_atrasadas or res.plazos_vencidos or res.reinicios:
        raise SystemExit("Ensayo incompleto o comunicacion fallida")


if __name__=="__main__":
    main()
