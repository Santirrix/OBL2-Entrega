"""Runs the processing app against the fake Arduino, from the top folder of the delivery (or from the repo root).

    python correr_interfaz.py

Starts arduino_falso.py (a recorded run served on socket://127.0.0.1:7000) and interfaz.py connected to it, and
stops the fake Arduino when the window is closed. Extra arguments go to interfaz.py (e.g. --pantalla-completa).
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
# Where the app lives: the delivery folders, the repo layout, or this same folder.
CANDIDATAS = ("Interfaz", "05_procesamiento", "procesamiento", ".")
PUERTO = "socket://127.0.0.1:7000"


def carpeta_app() -> Path:
    for nombre in CANDIDATAS:
        carpeta = (AQUI / nombre).resolve()
        if (carpeta / "interfaz.py").is_file() and (carpeta / "arduino_falso.py").is_file():
            return carpeta
    sys.exit(f"No encuentro interfaz.py y arduino_falso.py en {', '.join(CANDIDATAS)} (dentro de {AQUI}).")


def main() -> int:
    app = carpeta_app()
    falso = subprocess.Popen([sys.executable, "arduino_falso.py"], cwd=app)
    try:
        time.sleep(2)  # let the fake Arduino open its port
        if falso.poll() is not None:
            print("arduino_falso.py terminó al arrancar; revisá el mensaje de arriba.")
            return 1
        return subprocess.call([sys.executable, "interfaz.py", "--puerto", PUERTO, *sys.argv[1:]], cwd=app)
    finally:
        falso.terminate()


if __name__ == "__main__":
    sys.exit(main())
