"""Tramas del módulo de control (manual del banco, §4).

Por el enlace UART3 (uart3.py), el control le manda a la RPi el cuerpo de las mismas tramas T, R, L, E y P
que al banco, así que se usa el parser del banco tal cual: mismas validaciones y "campo vacío -> None".
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "banco_pruebas_estudiantes" / "banco_pruebas"))

from banco_lib import protocolo as _banco
from banco_lib.protocolo import CODIGOS_ALARMA, ErrorTrama, LectorLineas, armar, checksum, parsear

__all__ = ["CODIGOS_ALARMA", "ErrorTrama", "LectorLineas", "armar", "checksum", "parsear", "parsear_cuerpo"]


def parsear_cuerpo(cuerpo: str) -> tuple[str, dict[str, object]]:
    """Una trama sin $ ni checksum, como viaja dentro de una D de UART3, con las validaciones del banco.

    El banco corta en 64 caracteres contando $ y checksum (60 de cuerpo), pero el contrato UART3 permite 63.
    Por eso no se usa parsear(): se repite su control de tipo y cantidad de campos y se convierte con
    _convertir() del banco, que es privado (si cambia, fallan las pruebas de uart3).
    """
    tipo, *campos = cuerpo.split(",")
    if tipo not in _banco.CAMPOS:
        raise ErrorTrama(f"tipo de trama desconocido: {tipo!r}")
    if len(campos) != _banco.CAMPOS[tipo]:
        raise ErrorTrama(f"trama {tipo} con {len(campos)} campos (se esperaban {_banco.CAMPOS[tipo]})")
    return tipo, _banco._convertir(tipo, campos)
