"""Ejecuta el banco docente usando el puerto RFC2217 del Uno en Wokwi."""
from pathlib import Path
import sys

banco_dir = (Path(__file__).resolve().parents[2]
             / "banco_pruebas_estudiantes" / "banco_pruebas")
if not (banco_dir / "banco.py").is_file():
    raise SystemExit("Ubicar este archivo en firmware/simulacion dentro del repositorio.")
sys.path.insert(0, str(banco_dir))

import serial
import banco
from banco_lib.transporte import TransporteSerie

class TransporteWokwi(TransporteSerie):
    def __init__(self, puerto, baudios=250000):
        if not puerto.startswith("rfc2217://"):
            raise SystemExit("Usar --puerto rfc2217://localhost:4000")
        try:
            self.ser = serial.serial_for_url(
                puerto, baudrate=baudios, bytesize=8, parity="N",
                stopbits=1, timeout=0)
        except serial.SerialException as error:
            raise SystemExit(f"No se pudo conectar con Wokwi: {error}")
        self.descripcion = f"Wokwi {puerto} @ {baudios}"

if __name__ == "__main__":
    banco.TransporteSerie = TransporteWokwi
    sys.exit(banco.main())
