"""Integration run on a PC: the original test bench, the real firmware compiled for the PC and this app, live.

    banco (banco_lib, real time, 10 ms ticks)  <-- USB lines -->  firmware_host.exe  <-- UART3 bytes -->  interfaz
                                                                  (stdin protocol of        (socket://, same code
                                                                   firmware/tests/          as on the Raspberry Pi)
                                                                   firmware_host.cpp)

The bridge runs the bench in this process and talks to the firmware through its stdin commands (@H, @T, @R, @U).
The app runs in its own process, connected by socket://, with Qt's offscreen platform. Optional scripted operator
actions (--acciones) drive the real dialogs of the app and save screenshots of them.

Nothing here edits a log: the bench writes banco_*.jsonl, the app writes log_procesamiento_*.jsonl and
comparar_logs.py (from the bench) writes comparar.txt.

Usage (from the repo root):
    python procesamiento/integracion_pc.py --firmware fw.exe --salida resultados/integracion_pc_20261128/sano \
        --escenario sano --evento desconexion@100 --evento fin_evento@130 --acciones plim
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import select
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BANCO = REPO / "banco_pruebas_estudiantes" / "banco_pruebas"
PASO_MS = 25  # firmware clock step while there are no bench samples yet


class Uno:
    """firmware_host.exe behind its stdin protocol. pedir() is called from two threads, so it takes a lock."""

    def __init__(self, exe: Path, parametros: list[int]) -> None:
        self.proc = subprocess.Popen(
            [str(exe), *map(str, parametros)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1
        )
        self.lock = threading.Lock()
        self.ms = 500  # firmware_host.cpp starts its clock at 500 ms

    def pedir(self, comando: str) -> tuple[list[bytes], list[str]]:
        """Sends one command plus @U. Returns (UART3 frames, USB lines) that the firmware produced."""
        with self.lock:
            self.proc.stdin.write(comando + "\n@U\n")
            self.proc.stdin.flush()
            uart, usb = [], []
            while (linea := self.proc.stdout.readline().rstrip("\n")) != "!FIN":
                if not linea and self.proc.poll() is not None:
                    raise RuntimeError(f"firmware exited with {self.proc.returncode}")
                if linea.startswith("!"):
                    uart.append(bytes.fromhex(linea[1:]))
                elif linea.startswith("$"):
                    usb.append(linea)
            return uart, usb

    def cerrar(self) -> None:
        self.proc.stdin.close()
        self.proc.kill()
        self.proc.wait()


class Transporte:
    """Bench transport: bench lines go to the firmware, its USB lines come back, its UART3 frames go to the app."""

    descripcion = "sketch C++ real compilado para PC; UART3 por socket hacia la aplicacion de procesamiento"

    def __init__(self, uno: Uno, cliente: socket.socket) -> None:
        self.uno, self.cliente = uno, cliente
        self.cola: queue.Queue[bytes] = queue.Queue()
        self.parar = threading.Event()
        self.bytes_a_app = self.bytes_de_app = 0
        self.hilo = threading.Thread(target=self._escuchar_app, daemon=True)

    def _salida(self, uart: list[bytes], usb: list[str]) -> None:
        if uart:
            datos = b"".join(uart)
            self.bytes_a_app += len(datos)
            try:
                self.cliente.sendall(datos)
            except OSError:
                pass
        for linea in usb:
            self.cola.put((linea + "\n").encode())

    def _escuchar_app(self) -> None:
        while not self.parar.is_set():
            try:
                if not select.select([self.cliente], [], [], 0.005)[0]:
                    continue
                datos = self.cliente.recv(4096)
            except OSError:
                return
            if not datos:
                return
            self.bytes_de_app += len(datos)
            self._salida(*self.uno.pedir("@R," + datos.hex()))

    def escribir(self, datos: bytes) -> None:
        for linea in datos.decode("ascii").splitlines():
            if linea:
                self._salida(*self.uno.pedir(linea))

    def leer(self, espera: float) -> bytes:
        """Same waiting as the bench's serial transport (TransporteSerie.leer): poll every 0.2 ms against
        perf_counter. queue.get(timeout) waits in ~15 ms steps on Windows and overruns the 10 ms tick."""
        limite = time.perf_counter() + max(0.0, espera)
        while True:
            try:
                partes = [self.cola.get_nowait()]
                break
            except queue.Empty:
                if time.perf_counter() >= limite:
                    return b""
                time.sleep(0.0002)
        while True:
            try:
                partes.append(self.cola.get_nowait())
            except queue.Empty:
                return b"".join(partes)

    def cerrar(self) -> None:
        self.parar.set()


def calentar(uno: Uno, transporte: Transporte, segundos: float) -> None:
    """Advances the firmware clock in real time with no bench samples, so the app sees S frames and answers B."""
    t0, ms0 = time.monotonic(), uno.ms
    while uno.ms - ms0 < segundos * 1000:
        uno.ms += PASO_MS
        espera = t0 + (uno.ms - ms0) / 1000 - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        transporte._salida(*uno.pedir(f"@T,{uno.ms}"))


def puente(a: argparse.Namespace) -> int:
    sys.path.insert(0, str(BANCO))
    from banco_lib import informe
    from banco_lib.escenarios import PUBLICADOS, parsear_evento
    from banco_lib.nucleo import Prueba
    from banco_lib.sensores import JuegoSensores
    from banco_lib.simulacion import Equipo

    salida = a.salida.resolve()
    salida.mkdir(parents=True, exist_ok=False)
    registros = salida / "procesamiento"
    with socket.create_server(("127.0.0.1", a.puerto)) as servidor:
        # offscreen has no font database of its own: without QT_QPA_FONTDIR the screenshots show empty boxes
        fuentes = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen", **({"QT_QPA_FONTDIR": str(fuentes)} if fuentes.is_dir() else {}))
        salida_gui = (salida / "interfaz_stdout.txt").open("w", encoding="utf-8")
        gui = subprocess.Popen(
            [sys.executable, str(Path(__file__)), "--gui", "--puerto-socket", str(a.puerto), "--registros",
             str(registros), "--acciones", a.acciones, "--cerrar-en", str(a.duracion + 90),
             *(["--ocultar-aviso-pwm"] if a.ocultar_aviso_pwm else [])],
            env=env, stdout=salida_gui, stderr=subprocess.STDOUT,
        )  # fmt: skip
        servidor.settimeout(30)
        cliente, _ = servidor.accept()
    uno = Uno(a.firmware, a.parametros)
    tr = Transporte(uno, cliente)
    time.sleep(0.2)  # pyserial drops the input buffer when it opens socket://
    uno.pedir("@H,0")  # no automatic heartbeat: the B frames have to come from the app
    tr.hilo.start()
    calentar(uno, tr, 3.0)
    prueba = Prueba(
        tr, Equipo.desde_archivo(REPO / "equipo.json"), PUBLICADOS[a.escenario], JuegoSensores(a.juego, a.semilla),
        "prueba", a.duracion, [parsear_evento(e) for e in a.evento], salida, rapido=False, sin_procesamiento=False,
        mostrar=lambda texto: print(texto, flush=True),
    )  # fmt: skip
    res = prueba.ejecutar()
    informe.generar(res, prueba.ruta_informe, prueba.ruta_ciclos)
    time.sleep(1.0)  # let the app read the last frames before the link goes away
    tr.cerrar()
    uno.cerrar()
    cliente.close()
    gui.wait(timeout=150)  # the app closes itself duracion + 90 s after it starts, past the bench's end
    salida_gui.close()
    logs = sorted(registros.glob("log_procesamiento_*.jsonl"))
    comparacion = subprocess.run(
        [sys.executable, str(BANCO / "comparar_logs.py"), "--banco", str(prueba.ruta_log), "--procesamiento",
         str(logs[-1])], capture_output=True, text=True, encoding="utf-8", check=False,
        env=dict(os.environ, PYTHONIOENCODING="utf-8"),  # it prints "→"; the Windows console codec is cp1252
    )  # fmt: skip
    (salida / "comparar.txt").write_text(comparacion.stdout + comparacion.stderr, encoding="utf-8")
    resumen = dict(  # noqa: C408 (keyword form reads better for 17 fields)
        escenario=a.escenario, eventos=a.evento, parametros=a.parametros, juego=a.juego, semilla=a.semilla,
        duracion_s=a.duracion, motivo_fin=res.motivo_fin, plazos_vencidos=res.plazos_vencidos,
        tramas_invalidas=res.tramas_invalidas, a_atrasadas=res.a_atrasadas, reinicios=res.reinicios,
        bytes_uart3_a_app=tr.bytes_a_app, bytes_uart3_de_app=tr.bytes_de_app,
        comparar_logs_codigo=comparacion.returncode, banco=prueba.ruta_log.name, procesamiento=logs[-1].name,
        fecha=time.strftime("%Y-%m-%d %H:%M:%S"),
    )  # fmt: skip
    (salida / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(resumen, ensure_ascii=False), flush=True)
    return 0 if res.motivo_fin == "FIN" else 1


# ------------------------------------------------------------------------------------------------ app side
def gui(a: argparse.Namespace) -> int:
    """interfaz.main() with the same objects, plus optional scripted operator actions on the real dialogs."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import interfaz
    from curvas import RegistroCurvas
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QApplication, QMessageBox
    from registro import Registro
    from sonido import Sonido

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(interfaz.ESTILO)
    app.setFont(QFont("Verdana"))  # offscreen picks a font with missing glyphs otherwise (same as the report capture)
    puerto = f"socket://127.0.0.1:{a.puerto_socket}"
    lector = interfaz.Lector(puerto)
    a.registros.mkdir(parents=True, exist_ok=True)
    registro = Registro(a.registros, "operador")
    curvas = RegistroCurvas(a.registros, registro.ruta.stem.removeprefix("log_procesamiento_"))
    ventana = interfaz.Ventana(
        registro, Sonido(interfaz.silencio), puerto, False, enviar_cambio=lector.pedir_cambio,
        apagado=lector.apagado, apagar_sistema=lambda: None, curvas=curvas, analisis=None, simulacion=True,
    )  # fmt: skip
    ventana.resize(800, 480)
    lector.trama.connect(ventana.recibir)
    lector.descartada.connect(ventana.descartada)
    lector.resultado.connect(ventana.resultado_cambio)
    lector.iniciar()
    ventana.show()
    capturas = a.registros / "capturas"
    capturas.mkdir(exist_ok=True)
    acciones: list[str] = []

    def anotar(texto: str) -> None:
        acciones.append(f"{time.strftime('%H:%M:%S')} {texto}")
        (a.registros / "acciones.txt").write_text("\n".join(acciones) + "\n", encoding="utf-8")

    def cambiar_plim(objetivo: int, respuesta: QMessageBox.StandardButton | None, nombre: str) -> None:
        """Opens the real Plím dialog, steps to the target with its + / − buttons and, if the confirmation box
        appears, saves it and answers it. All on the app's own event loop."""

        def en_dialogo() -> None:
            dialogo = QApplication.activeModalWidget()
            boton = dialogo.mas if objetivo > dialogo.valor else dialogo.menos
            for _ in range(100):
                if dialogo.valor == objetivo:
                    break
                boton.click()
            dialogo.grab().save(str(capturas / f"{nombre}_dialogo.png"))
            anotar(f"{nombre}: dialogo Plim en {dialogo.valor / 10:g} cmH2O, se toca Enviar al control")
            if respuesta is not None:
                QTimer.singleShot(400, en_confirmacion)
            dialogo.accept()

        def en_confirmacion() -> None:
            caja = QApplication.activeModalWidget()
            if not isinstance(caja, QMessageBox):
                anotar(f"{nombre}: NO aparecio la confirmacion de Plim")
                return
            caja.grab().save(str(capturas / f"{nombre}_confirmacion.png"))
            anotar(f"{nombre}: confirmacion mostrada: {caja.text()!r}; respuesta {respuesta.name}")
            caja.button(respuesta).click()

        anotar(f"{nombre}: se toca el boton Plim (vigente {ventana.parametros.get('plim_x10', 0) / 10:g} cmH2O)")
        QTimer.singleShot(300, en_dialogo)
        ventana._cambiar("plim_x10")

    def cargar_paciente(talla: int, sexo: str) -> None:
        """Opens the real Paciente dialog, steps the height with its + / − buttons, picks the sex and accepts."""

        def en_dialogo() -> None:
            dialogo = QApplication.activeModalWidget()
            boton = dialogo.mas if talla > dialogo.talla else dialogo.menos
            for _ in range(200):
                if dialogo.talla == talla:
                    break
                boton.click()
            dialogo.botones_sexo[sexo].click()
            dialogo.grab().save(str(capturas / "paciente_dialogo.png"))
            anotar(f"paciente: {dialogo.talla} cm, {dialogo.sexo}; {dialogo.calculo.text()!r}; se toca Aceptar")
            dialogo.accept()

        anotar("paciente: se toca el boton Paciente")
        QTimer.singleShot(300, en_dialogo)
        ventana._paciente()

    def captura(nombre: str) -> None:
        # --ocultar-aviso-pwm: the PC has no RPi PWM, so its warning line is left out of the screenshot only
        texto, visible = ventana.aviso.text(), ventana.aviso.isVisible()
        if a.ocultar_aviso_pwm:
            resto = "\n".join(x for x in texto.split("\n") if not x.startswith("⚠ Sin sonido de alarma"))
            ventana.aviso.setText(resto)
            ventana.aviso.setVisible(bool(resto))
        ventana.grab().save(str(capturas / f"{nombre}.png"))
        if a.ocultar_aviso_pwm:
            ventana.aviso.setText(texto)
            ventana.aviso.setVisible(visible)
        anotar(f"captura de la pantalla: {nombre}.png")

    if a.acciones == "plim":
        no, si = QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes
        QTimer.singleShot(60_000, lambda: cargar_paciente(175, "hombre"))
        QTimer.singleShot(150_000, lambda: cambiar_plim(400, no, "plim40_cancelado"))
        QTimer.singleShot(170_000, lambda: cambiar_plim(400, si, "plim40_confirmado"))
        QTimer.singleShot(200_000, lambda: captura("pantalla_plim40"))
        QTimer.singleShot(215_000, lambda: cambiar_plim(350, None, "plim35_vuelta"))
    QTimer.singleShot(120_000, lambda: captura("pantalla_120s"))
    QTimer.singleShot(int(a.cerrar_en * 1000), ventana.close)
    codigo = app.exec()
    lector.detener()
    return codigo


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gui", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--puerto-socket", type=int, default=7010, help=argparse.SUPPRESS)
    ap.add_argument("--registros", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("--cerrar-en", type=float, default=330, help=argparse.SUPPRESS)
    ap.add_argument("--firmware", type=Path, help="firmware_host.exe compiled from firmware/firmware_base")
    ap.add_argument("--salida", type=Path, help="new folder for this run")
    ap.add_argument("--escenario", default="sano", choices=("sano", "sdra", "epoc"))
    ap.add_argument("--parametros", nargs=6, type=int, default=[400, 200, 20, 150, 350, 100])
    ap.add_argument("--evento", action="append", default=[], help="bench event, e.g. desconexion@100")
    ap.add_argument("--duracion", type=float, default=300)
    ap.add_argument("--juego", default="prueba02")
    ap.add_argument("--semilla", type=int, default=3)
    ap.add_argument("--puerto", type=int, default=7010)
    ap.add_argument("--acciones", default="ninguna", choices=("ninguna", "plim"), help="plim: patient 175 cm at 60 s, then Plim changes")
    ap.add_argument("--ocultar-aviso-pwm", action="store_true", help="leave the no-PWM warning out of the screenshots")
    a = ap.parse_args()
    if a.gui:
        return gui(a)
    if a.firmware is None or a.salida is None:
        ap.error("--firmware and --salida are required")
    a.puerto_socket = a.puerto
    return puente(a)


if __name__ == "__main__":
    sys.exit(main())
