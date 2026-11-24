"""Arduino falso, opción A: repite una corrida grabada del firmware de Agustina por un socket.

La interfaz se conecta con enlace.tramas("socket://127.0.0.1:7000"), igual que a un Uno real.
La corrida se lee de la rama de firmware con git: no se copia ni se modifica nada de ella.

    python arduino_falso.py                      # corrida "sano" de la fase 4, puerto 7000
    python arduino_falso.py --corrida RUTA       # otro JSONL: archivo local o rama:ruta de git
    python arduino_falso.py --velocidad 5        # 5 veces más rápido que el tiempo real
"""

import argparse
import json
import socket
import subprocess
import time
from collections.abc import Iterable
from pathlib import Path

from protocolo import armar

CORRIDA = "origin/firmware/fase4-control:resultados/wokwi09_ajuste4_sano_300s/banco_2026-11-20_102450_sano.jsonl"
PUERTO = 7000
TICK_S = 0.010
# A son las órdenes a los actuadores (respuesta a las S del banco): no es telemetría para la RPi.
NO_VAN_A_LA_RPI = {"A"}


def leer_corrida(corrida: str) -> list[str]:
    """Líneas JSONL de un archivo local o de una ruta de git (rama:ruta)."""
    if Path(corrida).is_file():
        return Path(corrida).read_text(encoding="utf-8").splitlines()
    git = subprocess.run(["git", "show", corrida], capture_output=True, encoding="utf-8", check=True)
    return git.stdout.splitlines()


def tramas_de_corrida(lineas: Iterable[str]) -> list[tuple[int, bytes]]:
    """(tick del banco, bytes) de cada trama que mandó el control, en orden."""
    salida = []
    for linea in lineas:
        r = json.loads(linea)
        if r.get("tipo") == "rx" and r["trama"] not in NO_VAN_A_LA_RPI:
            salida.append((r["k"], armar(r["trama"], *r["campos"].values())))
    return salida


def servir(
    tramas: list[tuple[int, bytes]], servidor: socket.socket, velocidad: float = 1.0, repetir: bool = False
) -> None:
    """Espera una conexión y manda las tramas respetando los ticks. A ignora lo que mande la RPi.

    Con repetir, al terminar la corrida vuelve a empezar (como si el control se reiniciara: tick 0, P y REINICIO).
    """
    cliente, _ = servidor.accept()
    with cliente:
        time.sleep(0.2)  # pyserial vacía el buffer al abrir socket://: sin esta espera se pierde la P inicial
        while True:
            t0, k0 = time.monotonic(), tramas[0][0]
            for k, datos in tramas:
                espera = t0 + (k - k0) * TICK_S / velocidad - time.monotonic()
                if espera > 0:
                    time.sleep(espera)
                try:
                    cliente.sendall(datos)
                except OSError:  # la interfaz se desconectó
                    return
            if not repetir:
                break
        # Como un Uno real, no corta el enlace al terminar: espera a que la interfaz se desconecte.
        try:
            while cliente.recv(1024):
                pass
        except OSError:
            pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Arduino falso: repite una corrida del firmware por un socket.")
    ap.add_argument("--corrida", default=CORRIDA, help="JSONL del banco: archivo local o rama:ruta de git")
    ap.add_argument("--puerto", type=int, default=PUERTO)
    ap.add_argument("--velocidad", type=float, default=1.0)
    ap.add_argument("--una-vez", action="store_true", help="no repetir la corrida al terminar")
    args = ap.parse_args()

    tramas = tramas_de_corrida(leer_corrida(args.corrida))
    duracion = (tramas[-1][0] - tramas[0][0]) * TICK_S / args.velocidad
    with socket.create_server(("127.0.0.1", args.puerto)) as servidor:
        repite = "una vez" if args.una_vez else "en bucle"
        print(f"Arduino falso en socket://127.0.0.1:{args.puerto}: {len(tramas)} tramas, {duracion:.0f} s, {repite}")
        while True:  # como un Uno real: si la interfaz se desconecta, la vuelve a esperar (Ctrl+C para terminar)
            servir(tramas, servidor, args.velocidad, repetir=not args.una_vez)
