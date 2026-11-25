"""Enlace con el módulo de control: lo único que la interfaz usa para recibir tramas.

El origen se elige solo con el puerto, el resto del código es igual:
    Uno real en la RPi:     /dev/serial0      (en la PC: COM3, etc.)
    Arduino falso (A o B):  socket://127.0.0.1:7000   (no 'localhost': en Windows tarda ~2 s en conectar)

    python enlace.py socket://127.0.0.1:7000      # imprime las tramas que llegan
"""

import sys
import threading
from collections.abc import Callable, Iterator

import serial

from protocolo import ErrorTrama, LectorLineas, parsear

BAUDIOS = 38400  # provisorio: el que usa hoy el firmware en D8/D9; se acuerda en la fase 6


def tramas(
    puerto: str,
    baudios: int = BAUDIOS,
    al_descartar: Callable[[str, str], None] | None = None,
    parar: threading.Event | None = None,
) -> Iterator[tuple[str, dict[str, object]]]:
    """Devuelve (tipo, campos) por cada trama válida, en orden de llegada.

    Las tramas dañadas se descartan y el enlace sigue; si se pasa al_descartar, se llama con
    (línea, motivo) por cada una, para registrarla. Si el puerto no se puede abrir, lanza
    serial.SerialException; si el enlace se corta después, el iterador termina sin error.
    En los dos casos la interfaz debe mostrar "sin datos" y reintentar.
    Si se pasa parar, el iterador termina apenas se lo activa, aunque no lleguen tramas.
    """
    # Lee en bloques: vuelve con lo que llegó en 20 ms (menos que los 40 ms entre tramas T).
    with serial.serial_for_url(puerto, baudrate=baudios, timeout=0.02) as s:
        lector = LectorLineas()
        while parar is None or not parar.is_set():
            try:
                datos = s.read(4096)
            except serial.SerialException:  # el otro extremo cerró (fin de la corrida o cable desconectado)
                return
            for linea in lector.alimentar(datos):
                try:
                    yield parsear(linea)
                except ErrorTrama as e:
                    if al_descartar:
                        al_descartar(linea, str(e))


if __name__ == "__main__":
    for tipo, campos in tramas(sys.argv[1]):
        print(tipo, campos)
