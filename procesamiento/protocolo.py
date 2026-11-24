"""Tramas del módulo de control (manual del banco, §4).

El control le manda a la RPi las mismas tramas que al banco, así que se usa el
parser del banco tal cual: mismas validaciones y "campo vacío -> None".
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "banco_pruebas_estudiantes" / "banco_pruebas"))

# shortcut: solo conoce las tramas del banco; al acordar con firmware las tramas RPi<->control (fase 6), extender CAMPOS acá.
from banco_lib.protocolo import CODIGOS_ALARMA, ErrorTrama, LectorLineas, armar, parsear

__all__ = ["CODIGOS_ALARMA", "ErrorTrama", "LectorLineas", "armar", "parsear"]
