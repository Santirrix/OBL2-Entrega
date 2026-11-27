"""Enlace con el módulo de control: lo único que la interfaz usa para hablar con el Uno.

Habla el contrato UART3 de Agustina (uart3.py, protocolo-procesamiento-v3.txt): recibe S, K, N y las tramas
T, R, L, E y P dentro de D, contesta cada S con su latido B y manda los cambios de parámetros (C).

El origen se elige solo con el puerto, el resto del código es igual:
    Uno real en la RPi:     /dev/serial0      (en la PC: COM3, etc.)
    Arduino falso:          socket://127.0.0.1:7000   (no 'localhost': en Windows tarda ~2 s en conectar)

    python enlace.py socket://127.0.0.1:7000      # imprime las tramas que llegan
"""

import queue
import sys
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass

import serial

from parametros import PARAMETROS
from uart3 import APAGADO_SOLICITADO, ESPERA_FIN, Decodificador, armar_cambio, armar_latido

BAUDIOS = 19200  # contrato UART3 desde el firmware 0.12.5 (antes 38400)
PLAZO_CAMBIO_S = 3.0  # el plazo del contrato para que el control conteste un cambio
# El control solo acepta una C después de 3 latidos válidos seguidos; si pasan más de 750 ms entre dos, vuelve a
# contar desde cero (enlace_procesamiento.cpp). Antes de eso contesta N, así que la C espera.
LATIDOS_PARA_ORDENAR = 3
MAX_ENTRE_LATIDOS_S = 0.75

# Cómo termina una orden de cambio de parámetros:
ACEPTADO = "aceptado"  # K con los valores pedidos
RECHAZADO = "rechazado"  # N: no se aplicó y siguen los parámetros anteriores
DESCONOCIDO = "desconocido"  # ni K ni N en 3 s, o una K con otros valores: no es un rechazo, hay que mirar lo aplicado
NO_ENVIADO = "no enviado"  # en 3 s no hubo un S con 3 latidos seguidos: la orden no salió y no se aplicó


@dataclass(frozen=True)
class Resultado:
    estado: str
    pedidos: dict[str, int]
    aplicados: dict[str, int] | None  # lo que el control dice tener aplicado (K o N); None si no contestó
    # La C salió más de una vez. Una N a una C reenviada no dice que el control rechazó los valores: si la primera
    # se perdió, la reenviada ya no es vigente y el control contesta N sin aplicarla.
    reenviada: bool = False


@dataclass
class _Orden:
    pedidos: dict[str, int]
    inicio: float
    trama: bytes | None = None  # la C, una vez armada contra un S; se reenvía igual hasta que haya respuesta
    id_s: int | None = None
    envios: int = 0


class Cambios:
    """Las órdenes de cambio de parámetros: de a una, cada una contra el S que acaba de llegar.

    pedir() se llama desde la pantalla y solo deja el pedido en una cola. Todo lo demás lo hace el hilo del
    enlace, que es el único que escribe al puerto. Cada orden termina en un Resultado, que se entrega a
    al_resolver. Si falta la respuesta, con cada S se reenvía la MISMA C: el control no la vuelve a aplicar,
    solo contesta K o N.
    """

    def __init__(self, al_resolver: Callable[[Resultado], None], reloj: Callable[[], float] = time.monotonic) -> None:
        self.al_resolver = al_resolver
        self.reloj = reloj
        self._entrada: queue.SimpleQueue[tuple[dict[str, int], float]] = queue.SimpleQueue()
        self._orden: _Orden | None = None
        self._latidos = 0  # S seguidos contestados con su B
        self._ultimo_s: float | None = None

    def pedir(self, parametros: dict[str, int]) -> None:
        """Los seis parámetros a aplicar juntos. El plazo de 3 s corre desde acá."""
        self._entrada.put(({c: parametros[c] for c in PARAMETROS}, self.reloj()))

    def al_recibir_s(self, snapshot: dict[str, object]) -> bytes | None:
        """La C que hay que mandar después del latido de este S, si hay una orden en curso.

        Cuenta este S como un latido más (su B sale antes que la C). Una C nueva espera a juntar 3 seguidos;
        una que ya salió se reenvía igual, porque el control contesta las repetidas sin mirar los latidos.
        """
        ahora = self.reloj()
        if self._ultimo_s is not None and ahora - self._ultimo_s > MAX_ENTRE_LATIDOS_S:
            self._latidos = 0
        self._latidos, self._ultimo_s = min(self._latidos + 1, LATIDOS_PARA_ORDENAR), ahora
        self.vencer()
        if self._orden is None:
            return None
        if self._orden.trama is None:
            if self._latidos < LATIDOS_PARA_ORDENAR:
                return None
            self._orden.trama, self._orden.id_s = armar_cambio(snapshot, self._orden.pedidos), int(snapshot["id"])
        self._orden.envios += 1
        return self._orden.trama

    def al_recibir_respuesta(self, tipo: str, campos: dict[str, object]) -> None:
        """Una K o una N. Solo cuenta si contesta a la orden en curso (lleva el id de su S)."""
        if self._orden is None or campos["id"] != self._orden.id_s:
            return
        aplicados = {c: int(campos[c]) for c in PARAMETROS}
        if tipo == "N":
            self._resolver(RECHAZADO, aplicados)
        else:
            self._resolver(ACEPTADO if aplicados == self._orden.pedidos else DESCONOCIDO, aplicados)

    def vencer(self) -> None:
        """Toma el pedido nuevo, si lo hay, y cierra la orden si pasaron 3 s sin respuesta."""
        if self._orden is None:
            try:
                self._orden = _Orden(*self._entrada.get_nowait())
            except queue.Empty:
                return
        if self.reloj() - self._orden.inicio >= PLAZO_CAMBIO_S:
            self._resolver(DESCONOCIDO if self._orden.trama else NO_ENVIADO, None)

    def _resolver(self, estado: str, aplicados: dict[str, int] | None) -> None:
        orden, self._orden = self._orden, None
        self.al_resolver(Resultado(estado, orden.pedidos, aplicados, reenviada=orden.envios > 1))


class Apagado:
    """Las confirmaciones del apagado suave (F y Q), que la pantalla pide y el enlace manda.

    Se abre el interruptor: el S trae el bit 3 (apagado solicitado) y, si se estaba ventilando, el 4 (espera el fin
    de la ventilación). La F confirma el fin y solo vale con el bit 4; la Q confirma que la RPi ya cerró su registro
    y solo vale con el 3 sin el 4: después, el control corta la alimentación. Las dos se repiten con cada S que
    corresponda, porque el control solo toma la que contesta a su último S. Si un S llega sin el bit 3 (volvieron a
    cerrar el interruptor), se cancela todo. pedir_*() se llaman desde la pantalla; al_recibir_s(), desde el enlace.
    """

    def __init__(self) -> None:
        self._fin = threading.Event()
        self._apagado = threading.Event()

    def pedir_fin(self) -> None:
        """El operador confirmó el fin de la ventilación."""
        self._fin.set()

    def pedir_apagado(self) -> None:
        """La RPi ya cerró su registro: el control puede cortar la alimentación."""
        self._apagado.set()

    def al_recibir_s(self, snapshot: dict[str, object]) -> bytes:
        """Lo que hay que mandar después del latido de este S: la F, la Q o nada."""
        equipo = int(snapshot["equipo"])
        if not equipo & APAGADO_SOLICITADO:
            self._fin.clear()
            self._apagado.clear()
            return b""
        if equipo & ESPERA_FIN:
            return armar_latido("F", snapshot) if self._fin.is_set() else b""
        return armar_latido("Q", snapshot) if self._apagado.is_set() else b""


def tramas(
    puerto: str,
    baudios: int = BAUDIOS,
    al_descartar: Callable[[str, str], None] | None = None,
    parar: threading.Event | None = None,
    cambios: Cambios | None = None,
    apagado: Apagado | None = None,
) -> Iterator[tuple[str, dict[str, object]]]:
    """Devuelve (tipo, campos) por cada trama válida, en orden de llegada, y contesta cada S con su latido.

    Sin latidos por 1,5 s, el control da COM_FALLA y no acepta cambios de parámetros: por eso el latido sale
    acá, apenas llega el S, y no depende de la pantalla. Si se pasa cambios, después del latido sale la C de
    la orden en curso, y las K/N la resuelven. Si se pasa apagado, después del latido salen la F o la Q.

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
                        orden = cambios.al_recibir_s(campos) if cambios else None
                        confirmacion = apagado.al_recibir_s(campos) if apagado else b""
                        s.write(armar_latido("B", campos) + (orden or b"") + confirmacion)
                    elif tipo in ("K", "N") and cambios:
                        cambios.al_recibir_respuesta(tipo, campos)
                    yield tipo, campos
                if cambios:
                    cambios.vencer()
            except serial.SerialException:  # el otro extremo cerró (fin de la corrida o cable desconectado)
                return


if __name__ == "__main__":
    for tipo, campos in tramas(sys.argv[1]):
        print(tipo, campos)
