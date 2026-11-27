"""Comprueba reinicio watchdog y buzzer mediante RFC2217, con el banco detenido."""
import argparse
import json
from pathlib import Path
import time
import serial

def trama(cuerpo):
    xor = 0
    for byte in cuerpo.encode("ascii"):
        xor ^= byte
    return f"${cuerpo}*{xor:02X}\n".encode("ascii")

def campos(linea):
    texto = linea.decode("ascii").strip()
    cuerpo, separador, cc = texto[1:].rpartition("*")
    if not texto.startswith("$") or not separador or len(cc) != 2:
        raise ValueError(f"Formato inesperado: {texto!r}")
    if trama(cuerpo).decode().strip() != texto:
        raise ValueError(f"Checksum incorrecto: {texto!r}")
    return cuerpo.split(",")

class Ensayo:
    def __init__(self, puerto, registro, espera):
        self.puerto = puerto
        self.registro = registro
        self.espera = espera
        self.inicio = time.monotonic()

    def anotar(self, direccion, linea):
        self.registro.write(json.dumps({
            "segundos_pc": time.monotonic() - self.inicio,
            "direccion": direccion, "trama": linea.decode("ascii").strip()
        }) + "\n")
        self.registro.flush()

    def enviar(self, cuerpo):
        linea = trama(cuerpo)
        self.puerto.write(linea)
        self.anotar("TX", linea)

    def esperar(self, tipo, tick=None):
        limite = time.monotonic() + self.espera
        while time.monotonic() < limite:
            linea = self.puerto.readline()
            if not linea:
                continue
            self.anotar("RX", linea)
            datos = campos(linea)
            if datos[0] == tipo and (tick is None or datos[1] == str(tick)):
                return datos
        raise TimeoutError(f"No se recibió {tipo}, tick={tick}. Revisar simulación y HEX.")

    def iniciar_sesion(self):
        h = self.esperar("H")
        if len(h) != 4 or h[1] != "1" or h[2] != "GRUPO-A-C-O":
            raise ValueError(f"Identificación inesperada: {h}")
        self.enviar("K,1,10,60")
        self.esperar("P", 0)

    def medir(self, tick):
        self.enviar(f"S,{tick},0,200,200,10000,1")
        return self.esperar("A", tick)

    def ejecutar(self):
        self.iniciar_sesion()
        for tick in range(51):
            a = self.medir(tick)
            if a[2:6] != ["0"] * 4:
                raise ValueError(f"Actuadores inesperados: {a}")
        print("Tick 50 confirmado. Esperando reinicio automático por watchdog...")
        self.iniciar_sesion()
        a = self.medir(1)
        if a[6] != "1":
            raise ValueError("Reinició, pero A no informa buzzer=1. Revisar causa de reinicio.")
        evento = self.esperar("E", 1)
        if evento[2] != "WATCHDOG":
            raise ValueError(f"Causa de reinicio sin confirmar: {evento}")
        if self.medir(2)[6] != "1":
            raise ValueError("El buzzer no permaneció activo.")
        self.enviar("X,2,FIN")
        print("OK: reinicio automático, evento WATCHDOG y buzzer=1 persistente.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--puerto", default="rfc2217://localhost:4000")
    parser.add_argument("--salida", type=Path, default=Path("resultados/watchdog/tramas.jsonl"))
    parser.add_argument("--espera", type=float, default=30)
    args = parser.parse_args()
    if args.espera <= 0:
        parser.error("--espera debe ser positivo")
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    try:
        with serial.serial_for_url(args.puerto, baudrate=250000, timeout=0.5) as puerto:
            with args.salida.open("w", encoding="utf-8") as registro:
                Ensayo(puerto, registro, args.espera).ejecutar()
    except (OSError, ValueError, TimeoutError, serial.SerialException) as error:
        parser.exit(1, f"Ensayo fallido: {error}\n")

if __name__ == "__main__":
    main()
