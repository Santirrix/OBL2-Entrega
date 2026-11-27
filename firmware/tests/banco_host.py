"""Ejecuta el banco original contra el sketch real compilado para PC."""
import argparse
from pathlib import Path
import queue
import subprocess
import sys
import threading
import os

p=argparse.ArgumentParser()
p.add_argument("--repo",type=Path,required=True)
p.add_argument("--firmware",type=Path,required=True)
p.add_argument("--salida",type=Path,required=True)
p.add_argument("--escenario",default="sano")
p.add_argument("--duracion",type=float,default=60)
p.add_argument("--parametros",nargs=6,type=int,default=[400,200,20,150,350,100])
p.add_argument("--r",type=float)
p.add_argument("--c",type=float)
p.add_argument("--semilla",type=int,default=2)
p.add_argument("--evento",action="append",default=[])
args=p.parse_args()
sys.path.insert(0,str(args.repo/"banco_pruebas_estudiantes/banco_pruebas"))
from banco_lib.nucleo import Prueba
from banco_lib.simulacion import Equipo,Paciente
from banco_lib.escenarios import PUBLICADOS,Escenario,parsear_evento
from banco_lib.sensores import JuegoSensores
from banco_lib import informe

class TransporteHost:
    def __init__(self):
        self.proceso=subprocess.Popen([str(args.firmware.resolve()),*[str(v) for v in args.parametros]],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.cola=queue.Queue()
        self.descripcion="sketch C++ real con puertos simulados"
        threading.Thread(target=self.recibir,daemon=True).start()

    def recibir(self):
        while True:
            datos = os.read(self.proceso.stdout.fileno(),4096)
            if not datos: break
            self.cola.put(datos)

    def escribir(self,datos):
        self.proceso.stdin.write(datos)
        self.proceso.stdin.flush()

    def leer(self,espera):
        try:
            partes=[self.cola.get(timeout=max(espera,0))]
        except queue.Empty:
            return b""
        while True:
            try: partes.append(self.cola.get_nowait())
            except queue.Empty: return b"".join(partes)

    def cerrar(self):
        self.proceso.stdin.close()
        self.proceso.wait(timeout=5)

eq=Equipo.desde_archivo(args.repo/"equipo.json")
escenario=PUBLICADOS[args.escenario]
if args.r is not None or args.c is not None:
    escenario=Escenario("adicional",Paciente("adicional","M",175,
        args.r if args.r is not None else escenario.paciente.r,
        args.c if args.c is not None else escenario.paciente.c))
prueba=Prueba(TransporteHost(),eq,escenario,JuegoSensores("prueba02",args.semilla),
    "prueba",args.duracion,[parsear_evento(e) for e in args.evento],args.salida,rapido=True,sin_procesamiento=True,
    mostrar=lambda texto:None)
res=prueba.ejecutar()
informe.generar(res,prueba.ruta_informe,prueba.ruta_ciclos)
lista=informe.ciclos(res)[5:]
print("FIN",res.motivo_fin,"invalidas",res.tramas_invalidas,"atrasadas",res.a_atrasadas)
print("Informe",prueba.ruta_informe)
if lista:
    import statistics as st
    print("Ciclos",len(lista),"VT min/media/max",
        min(c["vt_real_ml"] for c in lista),round(st.mean(c["vt_real_ml"] for c in lista),2),
        max(c["vt_real_ml"] for c in lista),
        "Pico",max(c["ppico"] for c in lista),
        "PEEP",round(st.mean(c["peep"] for c in lista),2),
        "FiO2",round(st.mean(c["fio2_real"] for c in lista[-5:]),2))
    print("VTe errores",
          max((abs(c["vte_firmware"]-c["vt_real_ml"]) for c in lista if c["vte_firmware"] is not None), default="no disponible"),
          "R",sum(1 for _,t,_ in res.tramas if t=="R"))
else: print("SIN CICLOS")

if res.motivo_fin != "FIN" or res.tramas_invalidas or res.a_atrasadas:
    raise SystemExit("Ensayo incompleto o con errores de comunicacion; revisar informe.")
