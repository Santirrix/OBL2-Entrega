"""ALIM_FALLA con la regresion compacta, fixtures y evento del banco."""
import runpy
import sys
from pathlib import Path
if "--incluir-alimentacion" not in sys.argv:sys.argv.append("--incluir-alimentacion")
if "--salida" not in sys.argv and not any(x.startswith("--salida=") for x in sys.argv):
    sys.argv.extend(["--salida","resultados/fase5_alimentacion"])
runpy.run_path(str(Path(__file__).with_name("probar_fio2.py")),run_name="__main__")
