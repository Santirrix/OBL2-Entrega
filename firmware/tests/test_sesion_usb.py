"""Parser y sesion USB del sketch real (firmware_host.cpp) frente al protocolo del banco, version 1.

Reemplaza a sesion.cpp (fases 1-2), que esperaba la trama de ensayo SoftwareSerial A5, una D
"ram=-1 control_us=0" y los parametros de entonces. Mismos casos, contra el firmware actual:
saludo H, K validas e invalidas, S con campos de mas, de menos, vacios, desbordados o checksum no
hexadecimal, linea de 65 caracteres, X sin FIN, FIN y nueva sesion, CRLF y recepcion fragmentada,
A siempre primera, tramas <= 64 caracteres y <= 250 bytes por tick.

Compila con g++ (msys64 ucrt64 delante en el PATH). Uso: python -m pytest test_sesion_usb.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
REPO = FW.parent
sys.path.insert(0, str(REPO / "banco_pruebas_estudiantes" / "banco_pruebas"))
from banco_lib.protocolo import armar, parsear  # noqa: E402

MSYS = Path(r"C:\msys64\ucrt64\bin")


def entorno():
    env = dict(os.environ)
    if MSYS.is_dir():  # con las DLL de Git mingw64 delante, ld sale con codigo 1/5 sin mensaje
        env["PATH"] = str(MSYS) + os.pathsep + env["PATH"]
    return env


def parametros():
    t = (FW / "firmware_base" / "configuracion.cpp").read_text(encoding="utf-8")
    return [int(re.search(r"int %s\s*=\s*(-?\d+)" % n, t)[1])
            for n in ("vt_ml", "fr_x10", "ie_x10", "peep_x10", "plim_x10", "fio2_pct")]


def version():
    return re.search(r'VERSION_CLINICA "([^"]+)"', (FW / "firmware_base" / "configuracion.h").read_text())[1]


def t(*campos):
    return armar(*campos).decode("ascii").rstrip("\n")


def s(k, *resto):
    return t("S", k, *(resto or (-25, 100, 200, 300, 1)))


def frag(texto):
    """Bytes sin LF final, para entradas parciales (@B del host)."""
    return "@B," + texto.encode("ascii").hex()


class SesionUsb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which("g++", path=entorno()["PATH"]):
            raise unittest.SkipTest("sin g++")
        cls.dir = tempfile.mkdtemp(prefix="sesion_usb_")
        cls.exe = str(Path(cls.dir) / "host.exe")
        subprocess.run(["g++", "-std=c++11", "-Wall", "-Wextra", "-Werror", "-DGASES_DIAGNOSTICO=0",
                        "-DMODO_INGENIERIA=1", "-I" + str(FW / "tests"), str(FW / "tests" / "firmware_host.cpp"),
                        *map(str, sorted((FW / "firmware_base").glob("*.cpp"))), "-o", cls.exe],
                       check=True, env=entorno())
        cls.h = t("H", 1, "GRUPO-A-C-O", version())
        cls.p = t("P", 0, *parametros())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def correr(self, lineas):
        """Devuelve las tramas USB emitidas (sin D de depuracion), validando formato y largo."""
        r = subprocess.run([self.exe], input=("\n".join(lineas) + "\n").encode("ascii"), capture_output=True,
                           check=True, env=entorno())
        salida = r.stdout.decode("ascii").splitlines()
        for l in salida:
            self.assertLessEqual(len(l) + 1, 64, l)
            parsear(l + "\n")  # checksum y campos validos segun el banco
        return [l for l in salida if not l.startswith("$D,")]

    def test_saludo_y_s_antes_de_k(self):
        self.assertEqual(self.correr([s(0)]), [self.h])

    def test_k_invalidas_y_valida(self):
        k_mal_cs = t("K", 1, 10, 60)[:-2] + "00"
        out = self.correr([t("K", 1, 10), k_mal_cs, t("K", 1, 10, 60)])
        self.assertEqual(out, [self.h, self.p])

    def test_k_repetida_en_sesion_se_ignora(self):
        out = self.correr([t("K", 1, 10, 60), t("K", 1, 20, 70), s(0)])
        self.assertEqual(out[:2], [self.h, self.p])
        self.assertEqual(sum(l.startswith("$P,") for l in out), 1)
        self.assertTrue(out[2].startswith("$A,0,"), out)

    def test_s_malformadas_no_responden_y_se_cuentan(self):
        malas = [t("S", 3, -25, 100, 200, 300), t("S", 3, -25, "", 200, 300, 1),
                 t("S", 3, -25, 100, 200, 300, 1, 0), t("S", 3, -2147483649, 100, 200, 300, 1),
                 "$S,3,-25,100,200,300,1*GG", "a" * 65 + s(3)]
        out = self.correr([t("K", 1, 10, 60), s(1), s(2), *malas, s(4)])
        ticks_a = [parsear(l + "\n")[1]["tick"] for l in out if l.startswith("$A,")]
        self.assertEqual(ticks_a, [1, 2, 4], "ninguna S mala recibe A")
        self.assertIn(t("E", 4, "TRAMA_INVALIDA", "cantidad=6"), out)

    def test_a_es_la_primera_respuesta_de_cada_tick(self):
        out = self.correr([t("K", 1, 10, 60)] + [s(k) for k in range(1, 400)])
        ticks = [parsear(l + "\n")[1]["tick"] for l in out[2:]]
        vistos = set()
        for l, k in zip(out[2:], ticks):
            if k not in vistos:
                self.assertTrue(l.startswith("$A,"), l)
                vistos.add(k)
        self.assertEqual(sorted(vistos), list(range(1, 400)))
        self.assertGreaterEqual(sum(l.startswith("$T,") for l in out), 399 // 4)

    def test_x_sin_fin_es_invalida_y_fin_cierra(self):
        out = self.correr([t("K", 1, 10, 60), s(4), t("X", 4), s(5), t("X", 5, "FIN"), s(6), "@T,1500", "@T,2000"])
        self.assertIn(t("E", 5, "TRAMA_INVALIDA", "cantidad=1"), out)
        self.assertFalse(any(l.startswith("$A,6,") for l in out), "tras FIN no se responde S")
        self.assertEqual(out[-2:], [self.h, self.h], "vuelve a presentarse cada 500 ms")

    def test_nueva_sesion_tras_fin(self):
        out = self.correr([t("K", 1, 10, 60), s(1), t("X", 1, "FIN"), "@T,1500", t("K", 1, 10, 42), s(1)])
        self.assertEqual(sum(l.startswith("$P,") for l in out), 2)
        segunda = out[out.index(self.h, 1):]
        self.assertEqual(segunda[1], self.p)
        self.assertTrue(segunda[2].startswith("$A,1,"), segunda)

    def test_k_con_dt_distinto_de_10_se_rechaza(self):
        # Toda la temporizacion de ingenieria esta en ticks de 10 ms (protocolo_sesion.cpp).
        out = self.correr([t("K", 1, 20, 60), s(1), t("K", 1, 10, 60), s(1), s(2)])
        self.assertEqual(out[:2], [self.h, self.p], "la K con dt=20 no abre sesion")
        self.assertIn(t("E", 2, "TRAMA_INVALIDA", "cantidad=1"), out)

    def test_crlf_y_fragmentada(self):
        trama = s(8) + "\r\n"
        out = self.correr([t("K", 1, 10, 60), frag(trama[:10]), frag(trama[10:])])
        self.assertTrue(out[2].startswith("$A,8,"), out)

    def test_carga_por_tick(self):
        r = subprocess.run([self.exe], input=("\n".join([t("K", 1, 10, 60)] + [s(k) for k in range(1, 3000)]) + "\n")
                           .encode("ascii"), capture_output=True, check=True, env=entorno())
        por_tick = {}
        for l in r.stdout.decode("ascii").splitlines():
            tipo, c = parsear(l + "\n")
            if "tick" in c and tipo != "P":
                por_tick[c["tick"]] = por_tick.get(c["tick"], 0) + len(l) + 1
        self.assertLessEqual(max(por_tick.values()), 250)


if __name__ == "__main__":
    unittest.main()
