"""Pruebas del transporte PC: no abre ningún puerto físico ni ejecuta firmware."""
import argparse
import contextlib
import csv
import gc
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import banco_pc_ajustado as ajuste
from pc_usb_runtime import (Buzon, EsperaWindows, PrioridadProceso, RegistroAsync,
                            TransporteUSB)

REPO = None
pr = None


class Reloj:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class EsperaFalsa:
    def __init__(self, reloj=None):
        self.reloj = reloj
        self.al_esperar = None
        self.esperas = []
        self.cerrada = False

    def avisar(self):
        pass

    def limpiar(self):
        pass

    def esperar(self, s):
        self.esperas.append(s)
        self.reloj.t += s
        if self.al_esperar:
            self.al_esperar()

    def close(self):
        self.cerrada = True


class SerialFalso:
    """Mismo encuadre USB; las respuestas son inventadas SOLO por este doble."""
    def __init__(self, *args, **kw):
        self.args, self.kw = args, kw
        self.cv = threading.Condition()
        self.rx = bytearray(b"resto anterior*35\n$H,1,GRUPO-A-C-O,0.12.4-vol*35\n")
        self.tx = []
        self.closed = False
        self.cancelado = False
        self.purgas = 0
        self.cierres = 0
        self.parcial = False
        self.mala_crc_tick = None
        self.habilitar_p = True

    @property
    def in_waiting(self):
        with self.cv:
            return len(self.rx)

    def inyectar(self, b):
        with self.cv:
            self.rx.extend(b)
            self.cv.notify_all()

    def read(self, n):
        with self.cv:
            limite = time.perf_counter()+self.kw.get("timeout", .05)
            while not self.rx and not self.cancelado and not self.closed:
                rem = limite-time.perf_counter()
                if rem <= 0:
                    break
                self.cv.wait(rem)
            if self.cancelado or self.closed:
                return b""
            b = bytes(self.rx[:n])
            del self.rx[:n]
            return b

    def reset_input_buffer(self):
        with self.cv:
            self.purgas += 1
            self.rx.clear()
        self.inyectar(pr.armar("H", 1, "GRUPO-A-C-O", "0.12.4-vol"))

    def write(self, b):
        self.tx.append(b)
        if self.parcial:
            return len(b)-1
        t, c = pr.parsear(b.decode("ascii"))
        if t == "K" and self.habilitar_p:
            self.inyectar(pr.armar("P", 0, *ajuste.CASOS["epoc"]))
        elif t == "S":
            k = c["tick"]
            datos = pr.armar("A", k, 0, 0, 0, 0, 0)
            if k == self.mala_crc_tick:
                datos = datos[:-3]+b"ZZ\n"
            if k % 4 == 0:
                datos += pr.armar("T", k, 0, 0, 0, "E")
            self.inyectar(datos)
        return len(b)

    def cancel_read(self):
        with self.cv:
            self.cancelado = True
            self.cv.notify_all()

    def close(self):
        with self.cv:
            self.closed = True
            self.cierres += 1
            self.cv.notify_all()


class BuzonTests(unittest.TestCase):
    def setUp(self):
        self.reloj = Reloj()
        self.espera = EsperaFalsa(self.reloj)
        self.b = Buzon(self.espera, self.reloj)

    def test_bytes_ordenados_sin_filtrar(self):
        self.b.poner(b"$A,1")
        self.b.poner(b"mala CRC\n\xff")
        self.assertEqual(self.b.tomar(.01), b"$A,1mala CRC\n\xff")

    def test_timeout_no_inventa_respuesta(self):
        self.assertEqual(self.b.tomar(.01), b"")
        self.assertEqual(self.reloj.t, .01)

    def test_dato_recibido_al_despertar_tarde_queda_para_siguiente_tick(self):
        def tardia():
            self.reloj.t += .001
            self.b.poner(b"A-tardia")
        self.espera.al_esperar = tardia
        self.assertEqual(self.b.tomar(.01), b"")
        self.assertEqual(self.b.tomar(.01), b"A-tardia")

    def test_limite_absoluto_no_se_reinicia_con_cada_lectura(self):
        self.b.poner(b"pendiente")
        self.reloj.t = .012
        self.assertEqual(self.b.tomar(.01, .010), b"")
        self.assertEqual(self.b.tomar(.01, .020), b"pendiente")

    def test_error_rx_se_propaga(self):
        self.b.fallar(IOError("cable desconectado"))
        with self.assertRaisesRegex(IOError, "cable desconectado"):
            self.b.tomar(.01)


class RegistroTests(unittest.TestCase):
    def test_archivos_completos_y_ordenados(self):
        with tempfile.TemporaryDirectory() as td:
            r = RegistroAsync()
            f = r.envolver((Path(td)/"prueba.csv").open("w", encoding="utf-8", newline=""))
            w = csv.writer(f)
            for n in range(1000):
                w.writerow([n, "dato"])
            f.close()
            r.close()
            with (Path(td)/"prueba.csv").open(newline="") as archivo:
                filas = list(csv.reader(archivo))
            self.assertEqual(filas, [[str(n), "dato"] for n in range(1000)])
            self.assertFalse(r.hilo.is_alive())

    def test_error_escritura_no_puede_aprobar(self):
        class Fallido:
            def write(self, _):
                raise OSError("disco lleno")
            def close(self):
                pass
        r = RegistroAsync()
        f = r.envolver(Fallido())
        f.write("evidencia")
        with self.assertRaisesRegex(IOError, "disco lleno"):
            f.close()
        with self.assertRaisesRegex(IOError, "disco lleno"):
            r.close()
        self.assertFalse(r.hilo.is_alive())


class WindowsTests(unittest.TestCase):
    def test_timer_y_evento_privados(self):
        w = EsperaWindows()
        try:
            w.esperar(.001)
            w.avisar()
            w.esperar(.1)
            w.limpiar()
            w.esperar(.001)
        finally:
            w.close()
        self.assertIsNone(w.evento)
        self.assertIsNone(w.timer)

    def test_prioridad_restaurada_tras_excepcion(self):
        prioridad = PrioridadProceso()
        with self.assertRaisesRegex(ValueError, "aborto"):
            with prioridad:
                self.assertEqual(prioridad.k.GetPriorityClass(prioridad.proceso), 0x8000)
                raise ValueError("aborto")
        self.assertTrue(prioridad.restaurada)
        self.assertEqual(prioridad.k.GetPriorityClass(prioridad.proceso), prioridad.anterior)


class TransporteTests(unittest.TestCase):
    def abrir(self, carpeta):
        self.registro = RegistroAsync()
        self.serie = SerialFalso("SIMULADO", timeout=.05)
        self.t = TransporteUSB("SIMULADO", parsear=pr.parsear, registro=self.registro,
                              salida=carpeta, serial_factory=lambda *a, **kw: self.serie,
                              dormir=lambda _: None)

    def cerrar(self):
        self.t.cerrar()
        self.registro.close()

    def leer_linea(self):
        datos = b""
        limite = time.perf_counter()+.3
        while b"\n" not in datos and time.perf_counter()<limite:
            datos += self.t.leer(limite-time.perf_counter())
        return datos

    def test_arranque_purga_una_vez_y_bytes_invalidos_no_ocultos(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            self.abrir(p)
            try:
                h = self.leer_linea()
                self.assertIn(b"$H,1,GRUPO-A-C-O,0.12.4-vol", h)
                self.assertIn(b"resto anterior", (p/"arranque_descartado.bin").read_bytes())
                self.serie.inyectar(b"$A,7,0,0,0,0,0*ZZ\n")
                self.assertEqual(self.leer_linea(), b"$A,7,0,0,0,0,0*ZZ\n")
                self.assertNotIn(7, self.t.a_llegadas)
                self.t.escribir(pr.armar("S", 8, 0, 0, 0, 0, 0))
                self.assertIn(b"$A,8,", self.leer_linea())
                self.assertIn(8, self.t.a_llegadas)
                self.assertEqual(self.serie.purgas, 1)
            finally:
                self.cerrar()
            raw = (p/"rx_usb.bin").read_bytes()
            self.assertIn(b"*ZZ\n", raw)
            self.assertEqual(self.serie.cierres, 1)
            self.assertFalse(self.t.hilo.is_alive())

    def test_escritura_parcial_no_reintenta(self):
        with tempfile.TemporaryDirectory() as td:
            self.abrir(Path(td))
            self.serie.parcial = True
            try:
                with self.assertRaisesRegex(IOError, "parcial"):
                    self.t.escribir(pr.armar("K", 1, 10, 60))
                self.assertEqual(len(self.serie.tx), 1)
            finally:
                self.cerrar()


class CriteriosTests(unittest.TestCase):
    def evaluar(self, *, pico=1, vt=400, atraso=False, invalidas=0, reinicios=0, alarmas=(), eventos=()):
        r = SimpleNamespace(motivo_fin="FIN", ticks=[{"paw": pico}]*500,
            tramas_invalidas=invalidas, reinicios=reinicios, plazos_vencidos=0,
            tramas=[(k, "T", {}) for k in range(125)]+
                   [(0, "L", a) for a in alarmas]+[(0, "E", e) for e in eventos])
        t = SimpleNamespace(a_llegadas={0: {"pc": .011 if atraso else .009}},
            _traza=SimpleNamespace(esperas={0: (.01,)}), fallos_cierre=[],
            buzon=SimpleNamespace(error=None), duplicadas=0)
        return ajuste.evaluar(r, {"conteos_coinciden": True},
            [{"tick": 0, "recibida_segun_banco": 1}], [t],
            [{"n": "6", "vt_real_ml": str(vt), "vt_ajustado": "400"}], 5, "epoc")

    def test_limpio_y_limites_inclusivos(self):
        self.assertTrue(self.evaluar(pico=35, vt=410)["limpio"])

    def test_a_recibida_tarde_no_aprueba_aunque_banco_la_aplique(self):
        r = self.evaluar(atraso=True)
        self.assertFalse(r["limpio"])
        self.assertEqual(r["a_aplicadas_con_llegada_pc_tardia"][0]["tick"], 0)

    def test_presion_y_vt_no_relajados(self):
        for kw in (dict(pico=35.001), dict(vt=410.01), dict(vt=389.99)):
            with self.subTest(kw=kw):
                self.assertFalse(self.evaluar(**kw)["limpio"])

    def test_invalidez_reinicio_gas_y_rechazo_firmware_bloquean(self):
        for kw in (dict(invalidas=1), dict(reinicios=1),
                   dict(alarmas=[{"tick": 100, "codigo": "GAS_FALLA", "estado": 1}]),
                   dict(eventos=[{"codigo": "TRAMA_INVALIDA"}])):
            with self.subTest(kw=kw):
                self.assertFalse(self.evaluar(**kw)["limpio"])


class IntegracionTests(unittest.TestCase):
    def test_sin_p_no_inicia_s_y_restaura_prioridad_y_gc(self):
        serie = []
        def crear(*a, **kw):
            x = SerialFalso(*a, **kw)
            x.habilitar_p = False
            serie.append(x)
            return x
        previo_gc = gc.isenabled()
        with tempfile.TemporaryDirectory() as td:
            salida = Path(td)/"sin_p"
            with patch("serial.Serial", crear), contextlib.redirect_stdout(io.StringIO()):
                codigo = ajuste.main(["--repo", str(REPO), "--puerto", "SIMULADO",
                    "--escenario", "epoc", "--duracion", "5", "--salida", str(salida)])
            r = json.loads((salida/"verificacion_ajuste_pc.json").read_text())
            self.assertEqual(codigo, 1)
            self.assertTrue(any("No se recibió P" in e for e in r["errores"]))
            self.assertTrue(r["prioridad"]["restaurada"])
            self.assertTrue(r["gc_restaurado"])
            self.assertFalse(any(b.startswith(b"$S,") for b in serie[0].tx))
            self.assertTrue(serie[0].closed)
        self.assertEqual(gc.isenabled(), previo_gc)

    def test_banco_real_500_ticks_con_serial_simulado(self):
        fuentes = ajuste.verificar_fuentes(REPO)
        ajuste.validar_perfil(REPO, "epoc")
        serie = []
        def crear(*a, **kw):
            x = SerialFalso(*a, **kw)
            serie.append(x)
            return x
        previo_gc = gc.isenabled()
        with tempfile.TemporaryDirectory() as td:
            salida = Path(td)/"corrida"
            with patch("serial.Serial", crear), contextlib.redirect_stdout(io.StringIO()):
                codigo = ajuste.main(["--repo", str(REPO), "--puerto", "SIMULADO",
                    "--escenario", "epoc", "--duracion", "5", "--salida", str(salida)])
            r = json.loads((salida/"verificacion_ajuste_pc.json").read_text())
            self.assertIn(codigo, (0, 2), r)
            self.assertTrue(r["conteos_coinciden"])
            self.assertEqual(r["banco"]["ticks"], 500)
            self.assertEqual(r["banco"]["invalidas"], 0)
            self.assertEqual(r["banco"]["reinicios"], 0)
            self.assertTrue(r["prioridad"]["restaurada"])
            self.assertTrue(r["gc_restaurado"])
            self.assertFalse(r["modo_rapido"])
            self.assertEqual(r["periodo_ms"], 10)
            self.assertEqual(r["arranque"][0]["purgas_pre_sesion"], 1)
            self.assertEqual(r["arranque"][0]["purgas_durante_sesion"], 0)
            self.assertEqual(len(serie), 1)
            self.assertEqual(serie[0].args[1], 250000)
            self.assertEqual([serie[0].kw[k] for k in ("bytesize", "parity", "stopbits")], [8,"N",1])
            self.assertTrue(serie[0].closed)
            self.assertEqual(serie[0].cierres, 1)
            tx = [pr.parsear(b.decode("ascii")) for b in serie[0].tx]
            self.assertEqual([c["tick"] for t,c in tx if t=="S"], list(range(500)))
            self.assertEqual([t for t,c in tx if t in ("K", "X")], ["K", "X"])
            self.assertIn(b"$A,499,", (salida/"rx_usb.bin").read_bytes())
            logs = list(salida.glob("banco_*.jsonl"))
            registros = [json.loads(l) for l in logs[0].read_text(encoding="utf-8").splitlines()]
            self.assertEqual(registros[0]["tipo"], "inicio")
            self.assertEqual(registros[-1]["tipo"], "fin")
            self.assertEqual([r["k"] for r in registros if r["tipo"]=="tick"], list(range(500)))
            self.assertEqual(len(list(salida.glob("informe_*.txt"))), 1)
            with next(salida.glob("muestras_*.csv")).open(newline="") as archivo:
                muestras = list(csv.DictReader(archivo))
            self.assertEqual([int(m["tick"]) for m in muestras], list(range(500)))
            # El doble no es un firmware: este test no demuestra tiempos ni control del Uno.
        self.assertEqual(ajuste.verificar_fuentes(REPO), fuentes)
        self.assertEqual(gc.isenabled(), previo_gc)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    a, resto = p.parse_known_args()
    REPO = a.repo.resolve()
    sys.path.insert(0, str(REPO/"banco_pruebas_estudiantes/banco_pruebas"))
    from banco_lib import protocolo as pr
    unittest.main(argv=[sys.argv[0]]+resto, verbosity=2)
