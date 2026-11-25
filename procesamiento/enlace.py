"""Enlace con el módulo de control: lo único que la interfaz usa para hablar con el Uno.

Habla el contrato UART3 de Agustina (uart3.py, protocolo-procesamiento-v3.txt): recibe S, K, N y las tramas
T, R, L, E y P dentro de D, y contesta cada S con su latido B.

El origen se elige solo con el puerto, el resto del código es igual:
    Uno real en la RPi:     /dev/serial0      (en la PC: COM3, etc.)
    Arduino falso:          socket://127.0.0.1:7000   (no 'localhost': en Windows tarda ~2 s en conectar)

    python enlace.py socket://127.0.0.1:7000      # imprime las tramas que llegan
"""

import sys
import threading
from collections.abc import Callable, Iterator

import serial

from uart3 import Decodificador, armar_latido

BAUDIOS = 38400  # UART3: D8/D9 del Uno, 8N1


def tramas(
    puerto: str,
    baudios: int = BAUDIOS,
    al_descartar: Callable[[str, str], None] | None = None,
    parar: threading.Event | None = None,
) -> Iterator[tuple[str, dict[str, object]]]:
    """Devuelve (tipo, campos) por cada trama válida, en orden de llegada, y contesta cada S con su latido.

    Sin latidos por 1,5 s, el control da COM_FALLA y no acepta cambios de parámetros: por eso el latido sale
    acá, apenas llega el S, y no depende de la pantalla.

    Lo que no forma una trama válida se descarta y el enlace sigue; si se pasa al_descartar, se llama con
    (datos, motivo) por cada descarte, para registrarlo. Si el puerto no se puede abrir, lanza
    serial.SerialException; si el enlace se corta después, el iterador termina sin error.
    En los dos casos la interfaz debe mostrar "sin datos" y reintentar.
    Si se pasa parar, el iterador termina apenas se lo activa, aunque no lleguen tramas.
    """
    # Lee en bloques: vuelve con lo que llegó en 20 ms (menos que los 40 ms entre tramas T).
    with serial.serial_for_url(puerto, baudrate=baudios, timeout=0.02) as s:
        decodificador = Decodificador(al_descartar)
        while parar is None or not parar.is_set():
            try:
                datos = s.read(4096)
                for tipo, campos in decodificador.alimentar(datos):
                    if tipo == "S":
                        s.write(armar_latido("B", campos))
                    yield tipo, campos
            except serial.SerialException:  # el otro extremo cerró (fin de la corrida o cable desconectado)
                return


if __name__ == "__main__":
    for tipo, campos in tramas(sys.argv[1]):
        print(tipo, campos)
