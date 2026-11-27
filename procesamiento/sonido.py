"""Alarma sonora de la RPi (PDF de procesamiento, sección 8): PWM por hardware en GPIO18 -> AO3400A -> parlante.

Patrones de prioridad de IEC 60601-1-8. Los tiempos elegidos están dentro de los rangos de la norma;
el PDF pide confirmarlos con el texto de la norma antes de la entrega.
Suena la alarma vigente de mayor prioridad; una silenciada (desde la pantalla o con estado 2 en la L) no suena.
"""

import threading
import time
from collections.abc import Callable
from pathlib import Path

from alarmas import ORDEN_PRIORIDAD, Alarmas

# Onda cuadrada de 400 Hz (la norma pide 150–1000 Hz): con los armónicos impares 3.º a 9.º (1,2–3,6 kHz)
# quedan 5 componentes entre 300 y 4000 Hz (la norma pide al menos 4).
F0_HZ = 400

TD_ALTA, TS_ALTA = 0.150, 0.100  # alta: pulso de 75–200 ms, separación de 50–125 ms
TD_MB, TS_MB = 0.200, 0.200  # media y baja: pulso de 125–250 ms, separación de 125–250 ms


def _grupo(n: int, td: float, ts: float, despues: float) -> list[tuple[float, float]]:
    """n pulsos de td separados por ts; después del último, un silencio de 'despues'."""
    return [(td, ts)] * (n - 1) + [(td, despues)]


_MITAD_ALTA = _grupo(3, TD_ALTA, TS_ALTA, 2 * TS_ALTA + TD_ALTA) + _grupo(2, TD_ALTA, TS_ALTA, 0)

# Cada patrón: (sonando_s, silencio_s) por pulso; se repite mientras la alarma siga.
PATRONES: dict[str, list[tuple[float, float]]] = {
    # 10 pulsos: 3 + 2, pausa de 0,5 s (0,35–1,3 s), 3 + 2, y 5 s hasta la próxima ráfaga (2,5–15 s).
    "A": _MITAD_ALTA[:-1] + [(TD_ALTA, 0.5)] + _MITAD_ALTA[:-1] + [(TD_ALTA, 5.0)],
    "M": _grupo(3, TD_MB, TS_MB, 8.0),  # 3 pulsos, ráfaga cada 2,5–30 s
    "B": _grupo(2, TD_MB, TS_MB, 20.0),  # 1 o 2 pulsos, ráfaga cada más de 15 s
}
# shortcut: pulsos sin envolvente (la norma pide subida y bajada del 10–20 % del pulso); si el ensayo lo exige,
# agregarla con rampas de duty en PwmSysfs.


def prioridad_sonora(alarmas: Alarmas, ahora: float | None = None) -> str | None:
    """La prioridad que tiene que sonar: la más alta entre las vigentes no silenciadas."""
    ahora = time.monotonic() if ahora is None else ahora
    sonando = [str(a["prioridad"]) for c, a in alarmas.vigentes.items() if not alarmas.silenciada(c, ahora)]
    return min(sonando, key=ORDEN_PRIORIDAD.index, default=None)


class Sonido:
    """Toca en un hilo el patrón de la prioridad actual. salida(True/False) prende o apaga el tono."""

    def __init__(self, salida: Callable[[bool], None]) -> None:
        self._salida = salida
        self._prioridad: str | None = None
        self._cambio = threading.Event()
        self._fin = False
        self._hilo = threading.Thread(target=self._correr, daemon=True)
        self._hilo.start()

    def actualizar(self, prioridad: str | None) -> None:
        if prioridad != self._prioridad:
            self._prioridad = prioridad
            self._cambio.set()

    def cerrar(self) -> None:
        self._fin = True
        self._cambio.set()
        self._hilo.join(timeout=1)
        self._salida(False)

    def _esperar(self, segundos: float) -> bool:
        """Espera; True si la cortó un cambio de prioridad (hay que volver a empezar)."""
        if self._cambio.wait(segundos):
            self._cambio.clear()
            return True
        return False

    def _correr(self) -> None:
        while not self._fin:
            prioridad = self._prioridad
            if prioridad is None:
                self._salida(False)
                self._esperar(3600)
                continue
            for sonando, silencio in PATRONES[prioridad]:
                self._salida(True)
                if self._esperar(sonando):
                    break
                self._salida(False)
                if self._esperar(silencio):
                    break


class PwmSysfs:
    """PWM por hardware de la RPi por /sys/class/pwm. Requiere 'dtoverlay=pwm,pin=18,func=2' en config.txt."""

    def __init__(self, chip: Path = Path("/sys/class/pwm/pwmchip0"), canal: int = 0) -> None:
        self.pwm = chip / f"pwm{canal}"
        if not self.pwm.exists():
            (chip / "export").write_text(str(canal))
        periodo_ns = round(1e9 / F0_HZ)
        (self.pwm / "period").write_text(str(periodo_ns))
        (self.pwm / "duty_cycle").write_text(str(periodo_ns // 2))  # onda cuadrada

    def __call__(self, encendido: bool) -> None:
        (self.pwm / "enable").write_text("1" if encendido else "0")
