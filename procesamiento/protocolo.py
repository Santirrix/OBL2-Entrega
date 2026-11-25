"""Tramas del módulo de control (manual del banco, §4).

Por el enlace UART3 (uart3.py), el control le manda a la RPi el cuerpo de las mismas tramas T, R, L, E y P
que al banco, así que se usa el parser del banco tal cual: mismas validaciones y "campo vacío -> None".
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "banco_pruebas_estudiantes" / "banco_pruebas"))

from banco_lib.protocolo import CODIGOS_ALARMA, ErrorTrama, LectorLineas, armar, checksum, parsear

__all__ = ["CODIGOS_ALARMA", "ErrorTrama", "LectorLineas", "armar", "checksum", "parsear"]
