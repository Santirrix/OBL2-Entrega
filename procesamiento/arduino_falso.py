"""Arduino falso: repite una corrida grabada del firmware de Agustina por un socket, hablando UART3 como el Uno.

La interfaz se conecta con enlace.tramas("socket://127.0.0.1:7000"), igual que a un Uno real.
La corrida se lee de la rama de firmware con git: no se copia ni se modifica nada de ella.
Como el firmware (protocolo-procesamiento-v3.txt), manda las T, R, L, E y P dentro de tramas D y un S cada
500 ms con los parámetros y las alarmas vigentes, y lee lo que le contesta la RPi.

    python arduino_falso.py                      # corrida "sano" de la fase 4, puerto 7000
    python arduino_falso.py --corrida RUTA       # otro JSONL: archivo local o rama:ruta de git
    python arduino_falso.py --velocidad 5        # 5 veces más rápido que el tiempo real
    python arduino_falso.py --interruptor-abierto-en 20   # a los 20 s abren el interruptor (apagado suave)

En el puerto siguiente (7001) escucha al "banco": una línea ABRIR abre el interruptor (como la mano del operador)
y ENCENDER vuelve a encender el control después de un corte. Lo usa la interfaz en la PC para simular Detener e
Iniciar; el Uno real no tiene nada de esto.
"""

import argparse
import json
import select
import socket
import subprocess
import threading
import time
from collections.abc import Iterable
from pathlib import Path

from parametros import PARAMETROS, es_valido
from protocolo import armar
from uart3 import (
    ALARMAS,
    ALIMENTACION_LIBERADA,
    APAGADO_SOLICITADO,
    DE_LA_RPI,
    ESPERA_FIN,
    Decodificador,
    armar_d,
    armar_estado,
)

# Corrida "sano" del firmware 0.9-control-aj4 (fase 4), en resultados/ del repo desde que se integró en main.
# In the delivery ZIP the run sits next to this file; in the repo, under resultados/.
_JUNTO = Path(__file__).resolve().parent / "corrida_sano.jsonl"
CORRIDA = str(
    _JUNTO
    if _JUNTO.is_file()
    else Path(__file__).resolve().parents[1]
    / "resultados"
    / "wokwi09_ajuste4_sano_300s"
    / "banco_2026-11-20_102450_sano.jsonl"
)
PUERTO = 7000
BANCO = 1  # el banco (ABRIR / ENCENDER) escucha en el puerto del enlace + 1
TICK_S = 0.010
TICKS_ENTRE_S = 50  # un S cada 500 ms
# Lo que el firmware reenvía a la RPi (transmitirDatosProcesamiento): ni las A del banco ni la H.
VAN_A_LA_RPI = {"T", "R", "L", "E", "P"}

Corrida = list[tuple[int, str, dict[str, object]]]  # (tick del banco, tipo, campos), en orden


def leer_corrida(corrida: str) -> list[str]:
    """Líneas JSONL de un archivo local o de una ruta de git (rama:ruta)."""
    if Path(corrida).is_file():
        return Path(corrida).read_text(encoding="utf-8").splitlines()
    git = subprocess.run(["git", "show", corrida], capture_output=True, encoding="utf-8", check=True)
    return git.stdout.splitlines()


def tramas_de_corrida(lineas: Iterable[str]) -> Corrida:
    """Cada trama que el control le mandó a la RPi, con el tick del banco en que salió."""
    salida = []
    for linea in lineas:
        r = json.loads(linea)
        if r.get("tipo") == "rx" and r["trama"] in VAN_A_LA_RPI:
            salida.append((r["k"], r["trama"], r["campos"]))
    return salida


def cuerpo(tipo: str, campos: dict[str, object]) -> str:
    """La trama del banco sin $, checksum ni salto de línea: lo que viaja dentro de una D."""
    return armar(tipo, *campos.values()).decode()[1:-4]


class Control:
    """Lo que cuenta el S: los parámetros aplicados y las alarmas activas, según las P y L que va mandando.

    Contesta las C como enlace_procesamiento.cpp: pide 3 latidos seguidos (a menos de 750 ms uno de otro), solo
    acepta contra el último S, y una C repetida recibe la misma respuesta sin volver a aplicarse. No da COM_FALLA.
    El apagado sigue a protecciones_equipo.cpp: al abrir el interruptor ventilando hay que confirmar el fin (F) y
    después la Q libera la alimentación; no simula el plazo de 30 s sin Q.
    """

    def __init__(self) -> None:
        self.id = 0
        self.revision = 0
        self.parametros: dict[str, int] | None = None
        self.alarmas = 0
        self.tick = 0
        self.ultima_orden: tuple[int, dict[str, int]] | None = None  # id del S y valores de la última C vigente
        self.aceptada = False
        self.latidos = 0
        self._ultimo_latido: tuple[int, float] | None = None  # id del S que contestó y cuándo
        self.equipo = 0  # bits del estado del equipo que van en el S

    def abrir_interruptor(self, ventilando: bool) -> None:
        self.equipo |= APAGADO_SOLICITADO | (ESPERA_FIN if ventilando else 0)

    def confirmar(self, tipo: str, orden: dict[str, object]) -> bool:
        """Una F o una Q contra el último S. True si con eso se libera la alimentación (hay que cortar)."""
        if orden["id"] != self.id or not self.equipo & APAGADO_SOLICITADO:
            return False
        if tipo == "F" and self.equipo & ESPERA_FIN:
            self.equipo &= ~ESPERA_FIN
        elif tipo == "Q" and not self.equipo & ESPERA_FIN:
            self.equipo |= ALIMENTACION_LIBERADA
        return bool(self.equipo & ALIMENTACION_LIBERADA)

    def latido(self, b: dict[str, object], ahora: float) -> None:
        """Un B: cuenta si contesta al último S y es el primero para ese S."""
        if b["id"] != self.id or (self._ultimo_latido and self._ultimo_latido[0] == self.id):
            return
        if self._ultimo_latido and ahora - self._ultimo_latido[1] > 0.75:
            self.latidos = 0
        self.latidos, self._ultimo_latido = min(self.latidos + 1, 3), (self.id, ahora)

    def ver(self, tipo: str, campos: dict[str, object]) -> None:
        self.tick = int(campos["tick"])
        if tipo == "P":
            self.parametros = {c: int(campos[c]) for c in PARAMETROS}
        elif tipo == "L":
            bit = 1 << ALARMAS.index(str(campos["codigo"]))
            self.alarmas = self.alarmas | bit if campos["estado"] == 1 else self.alarmas & ~bit

    def snapshot(self) -> bytes:
        self.id += 1
        return self._estado("S", self.id)

    def ordenar(self, c: dict[str, object]) -> bytes:
        """La respuesta a una C: K o N con lo aplicado y, si cambió algo, la P nueva (como el firmware)."""
        pedidos, id_ = {p: int(c[p]) for p in PARAMETROS}, int(c["id"])
        if self.ultima_orden and id_ == self.ultima_orden[0]:  # repetida: misma respuesta, sin volver a aplicar
            acepta, aplicar = self.aceptada and pedidos == self.ultima_orden[1], False
        else:
            vigente = id_ == self.id  # contra el último S: una C vieja se rechaza
            acepta = vigente and self.latidos >= 3 and all(es_valido(p, v) for p, v in pedidos.items())
            aplicar = acepta and pedidos != self.parametros
            if vigente:
                self.ultima_orden, self.aceptada = (id_, pedidos), acepta
        if aplicar:
            self.parametros, self.revision = pedidos, self.revision + 1
        respuesta = self._estado("K" if acepta else "N", id_)
        return respuesta + (armar_d(cuerpo("P", {"tick": self.tick, **self.parametros})) if aplicar else b"")

    def _estado(self, tipo: str, id_: int) -> bytes:
        return armar_estado(tipo, id_, self.revision, self.parametros, self.alarmas, self.equipo)


def servir(
    corrida: Corrida,
    servidor: socket.socket,
    velocidad: float = 1.0,
    repetir: bool = False,
    de_la_rpi: list[tuple[str, dict[str, object]]] | None = None,
    interruptor_en: float | None = None,
    ventilando: bool = True,
    abrir: threading.Event | None = None,
) -> bool:
    """Espera una conexión y manda la corrida respetando los ticks, con un S cada 500 ms.

    Lo que contesta la RPi se agrega a de_la_rpi, si se pasa. Con repetir, al terminar la corrida vuelve a
    empezar (como si el control se reiniciara: tick 0, P y REINICIO). Con interruptor_en, a esos segundos de la
    corrida abren el interruptor; abrir hace lo mismo cuando se activa (lo pide el banco). Cuando una Q libera
    la alimentación, manda un último S y corta el enlace. True si terminó así, por el corte.
    """
    cliente, _ = servidor.accept()
    control, lector = Control(), Decodificador(largos=DE_LA_RPI)
    cortada = False

    def cortar() -> None:
        """Corta después del último S, sin que se pierda: pyserial descarta lo que leyó en una lectura que termina
        en desconexión, y Windows manda un RST (que descarta lo pendiente) si se cierra con bytes sin leer."""
        time.sleep(0.1)
        cliente.shutdown(socket.SHUT_WR)
        cliente.settimeout(0.5)
        try:
            while cliente.recv(1024):
                pass
        except OSError:
            pass

    def esperar(hasta: float) -> None:
        """Espera hasta ese instante leyendo lo que mande la RPi. ConnectionError si se desconectó."""
        nonlocal cortada
        while True:
            falta = hasta - time.monotonic()
            if select.select([cliente], [], [], max(falta, 0))[0]:
                datos = cliente.recv(1024)
                if not datos:
                    raise ConnectionError("la interfaz se desconectó")
                for tipo, campos in lector.alimentar(datos):
                    if de_la_rpi is not None:
                        de_la_rpi.append((tipo, campos))
                    if tipo == "B":
                        control.latido(campos, time.monotonic())
                    elif tipo in ("F", "Q") and control.confirmar(tipo, campos):
                        cortada = True
                        cliente.sendall(control.snapshot())
                        cortar()
                        raise ConnectionError("el control cortó la alimentación")
                    elif tipo == "C":
                        cliente.sendall(control.ordenar(campos))
            if falta <= 0:
                return

    with cliente:
        try:
            time.sleep(0.2)  # pyserial vacía el buffer al abrir socket://: sin esta espera se pierde la P inicial
            while True:
                t0, k0 = time.monotonic(), corrida[0][0]
                proximo_s = k0
                for k, tipo, campos in corrida:
                    while control.parametros and proximo_s <= k:
                        esperar(t0 + (proximo_s - k0) * TICK_S / velocidad)
                        a_tiempo = interruptor_en is not None and (proximo_s - k0) * TICK_S >= interruptor_en
                        pedido = a_tiempo or (abrir is not None and abrir.is_set())
                        if pedido and not control.equipo & APAGADO_SOLICITADO:
                            control.abrir_interruptor(ventilando)
                        cliente.sendall(control.snapshot())
                        proximo_s += TICKS_ENTRE_S
                    esperar(t0 + (k - k0) * TICK_S / velocidad)
                    cliente.sendall(armar_d(cuerpo(tipo, campos)))
                    control.ver(tipo, campos)
                if not repetir:
                    break
            while True:  # como un Uno real, no corta el enlace al terminar: espera a que la interfaz se desconecte
                esperar(time.monotonic() + 1)
        except OSError:  # la interfaz se desconectó o el control cortó la alimentación
            return cortada


class Banco:
    """Lo que el operador le hace al equipo, pedido por la interfaz en la PC: abrir el interruptor y encender."""

    def __init__(self) -> None:
        self.abrir = threading.Event()
        self.encendido = threading.Event()
        self.encendido.set()

    def orden(self, orden: str) -> bytes:
        """ABRIR solo vale con el control encendido; ENCENDER, siempre. Devuelve la respuesta: OK o NO."""
        if orden == "ABRIR" and self.encendido.is_set():
            self.abrir.set()
        elif orden == "ENCENDER":
            self.encendido.set()
        else:
            return b"NO\n"
        return b"OK\n"

    def atender(self, servidor: socket.socket) -> None:
        """Una línea por conexión (ABRIR o ENCENDER); contesta OK o NO. Corre en un hilo aparte."""
        while True:
            try:
                cliente, _ = servidor.accept()
            except OSError:  # cerraron el servidor del banco
                return
            with cliente:
                cliente.settimeout(1)
                try:
                    orden = cliente.recv(64).decode("ascii", "replace").strip()
                    cliente.sendall(self.orden(orden))
                except OSError:
                    pass


def esperar_encendido(servidor: socket.socket, banco: Banco) -> None:
    """Apagado (cortó la alimentación): no hay control que conteste, así que cierra cada conexión de la interfaz."""
    servidor.settimeout(0.2)
    while not banco.encendido.is_set():
        try:
            cliente, _ = servidor.accept()
            cliente.close()
        except TimeoutError:
            pass
    servidor.settimeout(None)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Arduino falso: repite una corrida del firmware por un socket.")
    ap.add_argument("--corrida", default=CORRIDA, help="JSONL del banco: archivo local o rama:ruta de git")
    ap.add_argument("--puerto", type=int, default=PUERTO)
    ap.add_argument("--velocidad", type=float, default=1.0)
    ap.add_argument("--una-vez", action="store_true", help="no repetir la corrida al terminar")
    ap.add_argument("--interruptor-abierto-en", type=float, metavar="S", help="segundos hasta abrir el interruptor")
    ap.add_argument("--sin-ventilar", action="store_true", help="al abrir el interruptor no estaba ventilando")
    args = ap.parse_args()

    tramas = tramas_de_corrida(leer_corrida(args.corrida))
    duracion = (tramas[-1][0] - tramas[0][0]) * TICK_S / args.velocidad
    banco = Banco()
    servidor_banco = socket.create_server(("127.0.0.1", args.puerto + BANCO))
    threading.Thread(target=banco.atender, args=(servidor_banco,), daemon=True).start()
    with socket.create_server(("127.0.0.1", args.puerto)) as servidor:
        repite = "una vez" if args.una_vez else "en bucle"
        print(f"Arduino falso en socket://127.0.0.1:{args.puerto}: {len(tramas)} tramas, {duracion:.0f} s, {repite}")
        print(f"Banco (ABRIR / ENCENDER) en 127.0.0.1:{args.puerto + BANCO}")
        while True:  # como un Uno real: si la interfaz se desconecta, la vuelve a esperar (Ctrl+C para terminar)
            esperar_encendido(servidor, banco)
            banco.abrir.clear()
            cortada = servir(
                tramas,
                servidor,
                args.velocidad,
                repetir=not args.una_vez,
                interruptor_en=args.interruptor_abierto_en,
                ventilando=not args.sin_ventilar,
                abrir=banco.abrir,
            )
            if cortada:  # cortó la alimentación: queda apagado hasta que el banco lo vuelva a encender
                banco.encendido.clear()
