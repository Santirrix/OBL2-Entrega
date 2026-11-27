"""Punto de conexión para un módulo de análisis externo (previsión para IA del enunciado).

Un servidor HTTP local, solo en 127.0.0.1, que entrega lo que la pantalla ya tiene y recibe sugerencias:

    GET  /v1/estado                 parámetros aplicados, alarmas vigentes, último ciclo, tick y firmware
    GET  /v1/curvas?desde_tick=N    muestras de los últimos 60 s (25 Hz), en las unidades de curvas.py
    POST /v1/sugerencias            {"origen": "...", "texto": "...", "parametros": {...}} -> 202

Regla de seguridad del enunciado: el módulo externo solo sugiere. Una sugerencia se muestra en pantalla y queda en el
registro, nada más: desde acá no hay ningún camino al enlace con el control. Si sugiere parámetros, el operador los
cambia con los botones de siempre, con sus validaciones y confirmaciones.
"""

import json
import threading
from collections import deque
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from curvas import FRECUENCIA_HZ
from parametros import PARAMETROS

PUERTO = 8765
SEGUNDOS_CURVAS = 60
MAX_CUERPO = 4096  # bytes de una sugerencia
MAX_TEXTO, MAX_ORIGEN = 300, 40


class EstadoAnalisis:
    """Lo que la pantalla comparte con el servidor. La pantalla escribe (hilo de Qt) y el servidor lee (su hilo)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._muestras: deque[dict[str, object]] = deque(maxlen=SEGUNDOS_CURVAS * FRECUENCIA_HZ)
        self._estado: dict[str, object] = {"parametros": {}, "alarmas": [], "ultimo_ciclo": None, "tick": None,
                                           "firmware": None}  # fmt: skip

    def actualizar(self, **campos: object) -> None:
        with self._lock:
            self._estado.update(campos)

    def agregar_muestra(self, fila: dict[str, object]) -> None:
        with self._lock:
            if self._muestras and int(fila["tick"]) < int(self._muestras[-1]["tick"]):  # type: ignore[call-overload]
                self._muestras.clear()  # el control se reinició: el tick volvió a 0
            self._muestras.append(dict(fila))

    def estado(self) -> dict[str, object]:
        with self._lock:
            return {**json.loads(json.dumps(self._estado)), "frecuencia_curvas_hz": FRECUENCIA_HZ}

    def curvas(self, desde_tick: int = 0) -> list[dict[str, object]]:
        with self._lock:
            return [dict(m) for m in self._muestras if int(m["tick"]) >= desde_tick]  # type: ignore[call-overload]


def validar_sugerencia(datos: object) -> dict[str, object]:
    """La sugerencia ya controlada, o ValueError con el motivo. Los parámetros sugeridos tienen que estar en rango
    y en paso, igual que los que se piden desde la pantalla."""
    if not isinstance(datos, dict):
        raise ValueError("se espera un objeto JSON")
    texto, origen = datos.get("texto"), datos.get("origen", "análisis externo")
    if not isinstance(texto, str) or not texto.strip() or len(texto) > MAX_TEXTO:
        raise ValueError(f"texto: obligatorio, de hasta {MAX_TEXTO} caracteres")
    if not isinstance(origen, str) or not origen.strip() or len(origen) > MAX_ORIGEN:
        raise ValueError(f"origen: de hasta {MAX_ORIGEN} caracteres")
    parametros = datos.get("parametros") or {}
    if not isinstance(parametros, dict):
        raise ValueError("parametros: se espera un objeto")
    for campo, valor in parametros.items():
        if campo not in PARAMETROS:
            raise ValueError(f"parametros: {campo} no existe")
        minimo, maximo, paso, _, _ = PARAMETROS[campo]
        if not isinstance(valor, int) or isinstance(valor, bool) or not minimo <= valor <= maximo or (valor - minimo) % paso:  # fmt: skip
            raise ValueError(f"parametros: {campo}={valor!r} fuera de rango o de paso")
    return {"origen": origen.strip(), "texto": texto.strip(), "parametros": parametros}


class ServidorAnalisis:
    def __init__(
        self,
        estado: EstadoAnalisis,
        al_sugerir: Callable[[dict[str, object]], None],
        puerto: int = PUERTO,
        host: str = "127.0.0.1",
    ) -> None:
        """al_sugerir se llama desde el hilo del servidor: la pantalla lo conecta a una señal de Qt."""
        self.estado, self.al_sugerir = estado, al_sugerir
        servidor = self

        class Manejador(BaseHTTPRequestHandler):
            def log_message(self, *_: object) -> None:  # sin ruido en la consola de la RPi
                pass

            def _responder(self, codigo: int, cuerpo: object) -> None:
                datos = json.dumps(cuerpo, ensure_ascii=False).encode()
                self.send_response(codigo)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)

            def do_GET(self) -> None:
                url = urlparse(self.path)
                if url.path == "/v1/estado":
                    self._responder(200, servidor.estado.estado())
                elif url.path == "/v1/curvas":
                    try:
                        desde = int(parse_qs(url.query).get("desde_tick", ["0"])[0])
                    except ValueError:
                        self._responder(400, {"error": "desde_tick tiene que ser un entero"})
                        return
                    muestras = servidor.estado.curvas(desde)
                    self._responder(200, {"frecuencia_hz": FRECUENCIA_HZ, "muestras": muestras})
                else:
                    self._responder(404, {"error": "no existe"})

            def do_POST(self) -> None:
                if urlparse(self.path).path != "/v1/sugerencias":
                    self._responder(404, {"error": "no existe"})
                    return
                largo = int(self.headers.get("Content-Length") or 0)
                if not 0 < largo <= MAX_CUERPO:
                    self.rfile.read(min(largo, 16 * MAX_CUERPO))  # descartarlo: si no, el cliente ve un corte
                    self.close_connection = True
                    self._responder(413 if largo else 400, {"error": f"cuerpo de 1 a {MAX_CUERPO} bytes"})
                    return
                try:
                    sugerencia = validar_sugerencia(json.loads(self.rfile.read(largo)))
                except (ValueError, UnicodeDecodeError) as e:
                    self._responder(400, {"error": str(e)})
                    return
                servidor.al_sugerir(sugerencia)
                self._responder(202, {"aceptada": True, "nota": "se muestra al operador; nunca se aplica sola"})

        self._http = ThreadingHTTPServer((host, puerto), Manejador)
        self._http.daemon_threads = True
        self.puerto = self._http.server_address[1]  # el real, si se pidió el 0
        self._hilo = threading.Thread(target=self._http.serve_forever, daemon=True)

    def iniciar(self) -> None:
        self._hilo.start()

    def detener(self) -> None:
        if self._hilo.is_alive():
            self._http.shutdown()
        self._http.server_close()
