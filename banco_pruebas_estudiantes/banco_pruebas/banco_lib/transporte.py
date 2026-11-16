# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
"""Transportes: puerto serie real (pyserial) o conexión en memoria (controlador de referencia)."""

from __future__ import annotations

import queue
import threading
import time


class TransporteSerie:
    def __init__(self, puerto: str, baudios: int = 250000):
        try:
            import serial  # pyserial
        except ImportError:
            raise SystemExit("Falta pyserial. Instalalo con:  pip install pyserial")
        try:
            self.ser = serial.Serial(puerto, baudios, bytesize=8, parity="N", stopbits=1,
                                     timeout=0, write_timeout=1)
        except serial.SerialException as e:
            raise SystemExit(f"No se pudo abrir el puerto {puerto}: {e}")
        self.descripcion = f"{puerto} @ {baudios}"

    def escribir(self, datos: bytes) -> None:
        self.ser.write(datos)

    def leer(self, espera: float) -> bytes:
        """Devuelve lo disponible; si no hay nada, espera hasta `espera` segundos."""
        limite = time.perf_counter() + max(0.0, espera)
        while True:
            n = self.ser.in_waiting
            if n:
                return self.ser.read(n)
            if time.perf_counter() >= limite:
                return b""
            time.sleep(0.0002)

    def cerrar(self) -> None:
        self.ser.close()


class _Extremo:
    def __init__(self, entrada: "queue.Queue", salida: "queue.Queue"):
        self.entrada, self.salida = entrada, salida

    def escribir(self, datos: bytes) -> None:
        self.salida.put(datos)

    def leer(self, espera: float) -> bytes:
        try:
            datos = self.entrada.get(timeout=max(0.0, espera)) if espera > 0 else self.entrada.get_nowait()
        except queue.Empty:
            return b""
        partes = [datos]
        while True:
            try:
                partes.append(self.entrada.get_nowait())
            except queue.Empty:
                return b"".join(partes)

    def cerrar(self) -> None:
        pass


class TransporteMemoria(_Extremo):
    """Conecta el banco con un controlador en Python que corre en otro hilo."""

    def __init__(self, controlador):
        a_banco, a_control = queue.Queue(), queue.Queue()
        super().__init__(a_banco, a_control)
        self.descripcion = "controlador de referencia (en memoria)"
        extremo_control = _Extremo(a_control, a_banco)
        self._hilo = threading.Thread(target=controlador.correr, args=(extremo_control,), daemon=True)
        self._hilo.start()
