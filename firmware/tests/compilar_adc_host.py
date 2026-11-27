"""Compila el sketch ADC para escritorio sin cambiar configuracion.h."""
import argparse
from pathlib import Path
import shutil
import subprocess


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--modo",choices=("Calibracion","Control","Jeringa","Mezclador"),default="Calibracion")
    p.add_argument("--destino",type=Path,required=True)
    a=p.parse_args();fw=Path(__file__).resolve().parents[1]
    if not shutil.which("g++"):
        p.error("No se encuentra g++; agregar C:\\msys64\\ucrt64\\bin al PATH de esta terminal")
    a.destino.parent.mkdir(parents=True,exist_ok=True)
    ctrl=a.modo=="Control"
    cmd=["g++","-std=c++11","-Wall","-Wextra","-Werror",
         f"-DMODO_CONTROL_VENTILACION={int(ctrl)}",f"-DENSAYO_O2_ADC_AIRE={int(a.modo=='Calibracion')}",
         f"-DENSAYO_CALIBRACION_JERINGA={int(a.modo=='Jeringa')}",
         f"-DENSAYO_CALIBRACION_MEZCLADOR={int(a.modo=='Mezclador')}",
         "-I"+str(fw/"tests"),str(fw/"tests/firmware_host.cpp"),
         *[str(f) for f in sorted((fw/"firmware_base").glob("*.cpp"))],"-o",str(a.destino)]
    subprocess.run(cmd,check=True)
    print(f"OK: {a.modo} -> {a.destino}")


if __name__=="__main__":main()
