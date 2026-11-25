"""COM_FALLA y regresion compacta de las diez alarmas anteriores."""
import runpy,sys
from pathlib import Path
sys.argv.extend(["--incluir-com","--incluir-alimentacion"])
if "--salida" not in sys.argv and not any(x.startswith("--salida=") for x in sys.argv):sys.argv.extend(["--salida","resultados/fase5_com"])
runpy.run_path(str(Path(__file__).with_name("probar_fio2.py")),run_name="__main__")
