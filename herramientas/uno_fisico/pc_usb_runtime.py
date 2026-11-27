"""Transporte local de Windows: RX bloqueante, espera precisa y registro asíncrono."""
from collections import deque
import ctypes
from ctypes import wintypes
import queue
import threading
import time


def kernel():
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    for nombre, argumentos, retorno in (
        ("CreateEventW", [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR], wintypes.HANDLE),
        ("CreateWaitableTimerExW", [ctypes.c_void_p, wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD], wintypes.HANDLE),
        ("SetWaitableTimer", [wintypes.HANDLE, ctypes.POINTER(ctypes.c_longlong), wintypes.LONG,
                              ctypes.c_void_p, ctypes.c_void_p, wintypes.BOOL], wintypes.BOOL),
        ("WaitForMultipleObjects", [wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE), wintypes.BOOL,
                                    wintypes.DWORD], wintypes.DWORD),
        ("SetEvent", [wintypes.HANDLE], wintypes.BOOL),
        ("ResetEvent", [wintypes.HANDLE], wintypes.BOOL),
        ("CancelWaitableTimer", [wintypes.HANDLE], wintypes.BOOL),
        ("CloseHandle", [wintypes.HANDLE], wintypes.BOOL),
        ("GetCurrentProcess", [], wintypes.HANDLE),
        ("GetPriorityClass", [wintypes.HANDLE], wintypes.DWORD),
        ("SetPriorityClass", [wintypes.HANDLE, wintypes.DWORD], wintypes.BOOL),
    ):
        f = getattr(k, nombre)
        f.argtypes, f.restype = argumentos, retorno
    return k


class EsperaWindows:
    """Un evento RX y un timer privado HIGH_RESOLUTION; no cambia el reloj global."""
    def __init__(self):
        self.k = kernel()
        self.evento = self.k.CreateEventW(None, True, False, None)
        self.timer = None
        try:
            if not self.evento:
                raise ctypes.WinError(ctypes.get_last_error())
            self.timer = self.k.CreateWaitableTimerExW(None, None, 0x2, 0x1f0003)
            if not self.timer:
                raise ctypes.WinError(ctypes.get_last_error())
        except BaseException:
            self.close()
            raise

    def avisar(self):
        if not self.k.SetEvent(self.evento):
            raise ctypes.WinError(ctypes.get_last_error())

    def limpiar(self):
        if not self.k.ResetEvent(self.evento):
            raise ctypes.WinError(ctypes.get_last_error())

    def esperar(self, segundos):
        if segundos <= 0:
            return
        debido = ctypes.c_longlong(-max(1, int(segundos*10_000_000)))
        if not self.k.SetWaitableTimer(self.timer, ctypes.byref(debido), 0, None, None, False):
            raise ctypes.WinError(ctypes.get_last_error())
        objetos = (wintypes.HANDLE*2)(self.evento, self.timer)
        r = self.k.WaitForMultipleObjects(2, objetos, False, 0xffffffff)
        self.k.CancelWaitableTimer(self.timer)
        if r not in (0, 1):
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        for nombre in ("timer", "evento"):
            h = getattr(self, nombre, None)
            if h:
                self.k.CloseHandle(h)
                setattr(self, nombre, None)


class PrioridadProceso:
    def __enter__(self):
        self.restaurada = False
        self.k = kernel()
        self.proceso = self.k.GetCurrentProcess()
        self.anterior = self.k.GetPriorityClass(self.proceso)
        if not self.anterior or not self.k.SetPriorityClass(self.proceso, 0x8000):
            raise ctypes.WinError(ctypes.get_last_error())
        return self

    def __exit__(self, *_):
        if not self.k.SetPriorityClass(self.proceso, self.anterior):
            raise ctypes.WinError(ctypes.get_last_error())
        self.restaurada = True


class Buzon:
    def __init__(self, espera, reloj=time.perf_counter):
        self.espera, self.reloj = espera, reloj
        self.lock = threading.Lock()
        self.partes = deque()
        self.error = None

    def poner(self, datos):
        with self.lock:
            self.partes.append(datos)
            self.espera.avisar()

    def fallar(self, exc):
        with self.lock:
            self.error = str(exc)
            self.espera.avisar()

    def tomar(self, segundos, limite_absoluto=None):
        limite = self.reloj()+max(0, segundos)
        if limite_absoluto is not None:
            limite = min(limite, limite_absoluto)
        while True:
            with self.lock:
                if self.error:
                    raise IOError("Recepción USB: "+self.error)
                # Si el consumidor despertó tarde, mantener bytes para el tick
                # siguiente; no hacer pasar una respuesta tardía por puntual.
                restante = limite-self.reloj()
                if restante <= 0:
                    return b""
                if self.partes:
                    datos = b"".join(self.partes)
                    self.partes.clear()
                    self.espera.limpiar()
                    return datos
                self.espera.limpiar()
            self.espera.esperar(restante)


class RegistroAsync:
    def __init__(self):
        self.cola = queue.SimpleQueue()
        self.error = None
        self.proxies = []
        self.hilo = threading.Thread(target=self._trabajo, name="registro-banco", daemon=True)
        self.hilo.start()

    def _trabajo(self):
        while True:
            operacion = self.cola.get()
            if operacion is None:
                return
            tipo, f, dato = operacion
            try:
                if tipo == "write":
                    if self.error is None:
                        f.write(dato)
                elif tipo == "close":
                    f.close()
                elif tipo == "flush":
                    f.flush()
            except BaseException as exc:
                self.error = repr(exc)
            finally:
                if tipo in ("close", "flush"):
                    dato.set()

    def envolver(self, archivo):
        p = ArchivoAsync(self, archivo)
        self.proxies.append(p)
        return p

    def comprobar(self):
        if self.error:
            raise IOError("Registro de evidencia: "+self.error)

    def close(self):
        errores = []
        for p in self.proxies:
            if not p.closed:
                try:
                    p.close()
                except Exception as exc:
                    errores.append(str(exc))
        self.cola.put(None)
        self.hilo.join(5)
        if self.hilo.is_alive():
            errores.append("No terminó el escritor de evidencias")
        if self.error:
            errores.append(self.error)
        if errores:
            raise IOError("; ".join(errores))


class ArchivoAsync:
    def __init__(self, gestor, archivo):
        self.gestor, self.archivo = gestor, archivo
        self.closed = False

    def write(self, dato):
        self.gestor.comprobar()
        if self.closed:
            raise ValueError("Archivo cerrado")
        self.gestor.cola.put(("write", self.archivo, dato))
        return len(dato)

    def _sincronizar(self, tipo):
        evento = threading.Event()
        self.gestor.cola.put((tipo, self.archivo, evento))
        if not evento.wait(5):
            raise TimeoutError("No se pudo completar "+tipo+" del registro")
        if tipo == "close":
            self.closed = True
        self.gestor.comprobar()

    def flush(self):
        self._sincronizar("flush")

    def close(self):
        if not self.closed:
            self._sincronizar("close")


class TransporteUSB:
    def __init__(self, puerto, baudios=250000, *, parsear, registro, salida,
                 serial_factory=None, espera_factory=EsperaWindows, dormir=time.sleep,
                 reloj=time.perf_counter):
        self.reloj, self.parsear = reloj, parsear
        self.espera = espera_factory()
        self.buzon = Buzon(self.espera, reloj)
        self.stop = threading.Event()
        self.ser = None
        self.hilo = None
        self.cerrado = False
        self.fallos_cierre = []
        self.a_llegadas = {}
        self.duplicadas = 0
        self.buffer_lineas = bytearray()
        self.arranque = {}
        self.limite_lectura = None
        self.raw = registro.envolver((salida/"rx_usb.bin").open("wb"))
        try:
            if serial_factory is None:
                import serial
                serial_factory = serial.Serial
            self.ser = serial_factory(puerto, baudios, bytesize=8, parity="N", stopbits=1,
                                      timeout=.05, write_timeout=1)
            self.descripcion = f"{puerto} @ {baudios}; transporte PC ajustado r1"
            inicio = reloj()
            dormir(2.5)  # Fuera de la sesión: dejar terminar el reset de apertura.
            n = self.ser.in_waiting
            descartado = self.ser.read(n) if n else b""
            (salida/"arranque_descartado.bin").write_bytes(descartado)
            self.ser.reset_input_buffer()  # Una sola purga ANTES de H/K/S.
            self.arranque = dict(espera_s=reloj()-inicio, bytes_leidos_pre_sesion=len(descartado),
                                 purgas_pre_sesion=1, purgas_durante_sesion=0)
            self.hilo = threading.Thread(target=self._recibir, name="RX-USB", daemon=True)
            self.hilo.start()
        except BaseException:
            self.cerrar()
            raise

    def _anotar(self, datos, instante):
        self.buffer_lineas.extend(datos)
        while b"\n" in self.buffer_lineas:
            linea, _, resto = self.buffer_lineas.partition(b"\n")
            self.buffer_lineas = bytearray(resto)
            if not linea.startswith(b"$A,"):
                continue
            try:
                tipo, c = self.parsear(bytes(linea).decode("ascii"))
            except Exception:
                continue  # La copia cruda SI pasa al banco para que informe el error.
            if tipo == "A":
                if c["tick"] in self.a_llegadas:
                    self.duplicadas += 1
                else:
                    self.a_llegadas[c["tick"]] = dict(pc=instante, campos=c)
        if len(self.buffer_lineas)>4096:
            self.buffer_lineas.clear()  # Solo anotación; nunca modifica los bytes entregados.

    def _recibir(self):
        try:
            while not self.stop.is_set():
                datos = self.ser.read(min(max(self.ser.in_waiting, 1), 4096))
                if datos:
                    instante = self.reloj()
                    self.raw.write(datos)
                    self._anotar(datos, instante)
                    self.buzon.poner(datos)
        except BaseException as exc:
            if not self.stop.is_set():
                self.buzon.fallar(exc)

    def escribir(self, datos):
        if self.ser.write(datos) != len(datos):
            raise IOError("Escritura USB parcial; no se reintenta ni se inventa A")

    def leer(self, espera):
        return self.buzon.tomar(espera, self.limite_lectura)

    def cerrar(self):
        if self.cerrado:
            return
        self.cerrado = True
        self.stop.set()
        try:
            if self.ser and self.hilo:
                self.ser.cancel_read()
        except Exception as exc:
            self.fallos_cierre.append(str(exc))
        if self.hilo:
            self.hilo.join(1)
        if self.ser:
            try:
                self.ser.close()
            except Exception as exc:
                self.fallos_cierre.append(str(exc))
        if self.hilo and self.hilo.is_alive():
            self.hilo.join(1)
            if self.hilo.is_alive():
                self.fallos_cierre.append("RX no terminó")
        if not self.hilo or not self.hilo.is_alive():
            self.espera.close()
