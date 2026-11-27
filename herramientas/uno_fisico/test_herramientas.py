"""Pruebas sin placa: UART3 y secuencia de watchdog con USB/reloj simulados."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from preparar_uno import ARCHIVOS, CASOS, normalizado, preparar
from receptor_pc import Receptor
from uart3 import armar, crc16, parsear
from watchdog_fisico import Usb, ensayar, muestra_cero, protocolo_usb
import watchdog_usb

REPO = None


class Reloj:
    def __init__(self):
        self.t = 0.0
    def __call__(self):
        return self.t
    def dormir(self, segundos):
        self.t += max(segundos, .00001)


def estado(ident=1, equipo=0, alarmas=0):
    return armar("S", ident, 0, *CASOS["sano"], alarmas, equipo)


class SerieUart:
    port = "UART_SIMULADA"
    def __init__(self):
        self.salida = bytearray()
    def write(self, raw):
        self.salida.extend(raw)
        return len(raw)


class TestReceptor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.reloj = Reloj()
        self.serie = SerieUart()
        self.r = Receptor(self.serie, Path(self.tmp.name)/"rx", reloj=self.reloj)
    def tearDown(self):
        self.r.cerrar()
        self.tmp.cleanup()

    def test_snapshot_fragmentado_y_crc_del_echo(self):
        raw = estado(123)
        for b in raw:
            self.r.procesar(bytes([b]))
        b = parsear(bytes(self.serie.salida))
        self.assertEqual(b.tipo, "B")
        self.assertEqual(b.campos, dict(id=123, eco_crc=parsear(raw).crc))

    def test_duplicado_no_es_otro_heartbeat(self):
        self.r.procesar(estado(1)*4+estado(2))
        self.assertEqual(len(self.serie.salida), 22)
        self.assertEqual(self.r.estado()["contadores"]["S_duplicadas"], 3)

    def test_crc_corrupto_no_genera_heartbeat_y_recupera(self):
        corrupto = bytearray(estado(1)); corrupto[-1] ^= 1
        self.r.procesar(corrupto)
        self.assertFalse(self.serie.salida)
        self.r.procesar(estado(2))
        self.assertEqual(len(self.serie.salida), 11)
        self.assertGreater(self.r.decoder.invalidas, 0)

    def test_incompleto_no_genera_heartbeat(self):
        self.r.procesar(estado(1)[:-1])
        self.assertFalse(self.serie.salida)
        self.assertEqual(self.r.estado()["parcial_bytes"], 27)

    def test_campos_vacios_y_alarmas_del_snapshot(self):
        self.r.procesar(estado(alarmas=1 << 10)+armar("D", "R,10,300,,150,400,,200,100"))
        self.assertTrue(self.r.estado()["alarmas"]["COM_FALLA"])
        self.assertEqual(self.r.contadores["R"], 1)
        self.r.log.flush()
        filas = [json.loads(l) for l in (self.r.salida/"tramas.jsonl").read_text().splitlines()]
        resumen = next(x for x in filas if x.get("tipo") == "R")
        self.assertIsNone(resumen["campos"]["vte_ml"])
        self.assertIsNone(resumen["campos"]["meseta_x10"])

    def test_pausa_omite_y_luego_reanuda_sin_ordenes(self):
        self.r.pausas = [(1, 2)]
        self.r.procesar(estado(1))
        self.reloj.t = 1.5
        self.r.procesar(estado(2))
        self.reloj.t = 3.1
        self.r.procesar(estado(3))
        self.assertEqual(self.r.contadores["B"], 2)
        self.assertEqual(self.r.contadores["B_omitidas_ensayo"], 1)
        self.assertEqual([parsear(bytes(self.serie.salida[i:i+11])).tipo
                          for i in range(0, len(self.serie.salida), 11)], ["B", "B"])

    def test_reinicio_y_rollover(self):
        self.r.procesar(estado(0xfffffffe)+estado(0xffffffff)+estado(0)+estado(50)+estado(1))
        self.assertEqual(self.r.contadores["B"], 5)
        self.assertEqual(self.r.contadores["cambios_epoca"], 1)

    def test_escritura_parcial_conservada_y_no_contada(self):
        self.serie.write = lambda raw: len(raw)-1
        with self.assertRaisesRegex(IOError, "parcial"):
            self.r.procesar(estado(1))
        self.r.tx.flush()
        self.assertEqual((self.r.salida/"tx.bin").stat().st_size, 10)
        self.assertEqual(self.r.contadores["B"], 0)

    def test_vector_crc_conocido(self):
        self.assertEqual(crc16(b"123456789"), 0x29b1)


class PlacaSimulada:
    """Respuestas de USB; el reset se agenda por reloj, sin cerrar el puerto."""
    def __init__(self, reloj, proto, fallo=None):
        self.reloj, self.proto, self.fallo = reloj, proto, fallo
        version = "0.12.1-twi" if fallo == "version_incorrecta" else "0.12.4-vol"
        self.rx = bytearray(proto.armar("H", 1, "SIMULADO", version))
        self.wd = False
        self.reinicio_pendiente = None
        self.evento_boot = True
        self.k = 0
        self.escritas = []
        self.cerrada = False
    def _eventos(self):
        if self.reinicio_pendiente is not None and self.reloj() >= self.reinicio_pendiente:
            self.reinicio_pendiente = None
            if self.fallo == "sin_reinicio":
                return
            self.wd = self.fallo not in ("wd_ausente", "reinicio_normal_com")
            self.evento_boot = True
            prefix = b"\xc0" if self.fallo == "ruido_boot" else b""
            if self.fallo == "evento_antes_de_h":
                self.rx.extend(self.proto.armar("E", 50, "WATCHDOG", "previo_a_H"))
            self.rx.extend(prefix+self.proto.armar("H", 1, "SIMULADO", "0.12.4-vol"))
    @property
    def in_waiting(self):
        self._eventos()
        return len(self.rx)
    def read(self, n):
        self._eventos()
        if not self.rx:
            self.reloj.dormir(.005)
            return b""
        datos = bytes(self.rx[:min(n, 7)])
        del self.rx[:len(datos)]
        return datos
    def write(self, raw):
        self.escritas.append(raw)
        tipo, c = self.proto.parsear(raw.decode())
        if tipo == "K":
            self.k += 1
            valores = list(CASOS["sano"])
            if self.fallo == "p_incorrecta":
                valores[0] = 410
            self.rx.extend(self.proto.armar("P", 0, *valores))
        elif tipo == "X":
            prefix = b"\xc0" if self.fallo == "ruido_sesion" else b""
            self.rx.extend(prefix+self.proto.armar("H", 1, "SIMULADO", "0.12.4-vol"))
        elif tipo == "S":
            tick = c["tick"]
            buzzer = int(self.wd)
            if self.fallo in ("com_falla", "reinicio_normal_com"):
                buzzer = 1
            if self.fallo == "buzzer_ausente" and self.wd:
                buzzer = 0
            if self.fallo == "buzzer_segunda_ausente" and self.k >= 3:
                buzzer = 0
            if self.fallo == "tick_incorrecto" and tick == 5:
                tick += 1
            a = self.proto.armar("A", tick, 0, 0, 0, 0, buzzer)
            if self.fallo == "h_inesperada" and tick == 5:
                a = self.proto.armar("H", 1, "SIMULADO", "0.12.4-vol")
            if self.fallo == "xor_malo" and tick == 5:
                a = a[:-3]+b"00\n"
            self.rx.extend(a)
            if self.evento_boot:
                self.evento_boot = False
                codigo = "WATCHDOG" if self.wd else "REINICIO"
                if self.fallo == "watchdog_previo" and self.k == 1:
                    codigo = "WATCHDOG"
                if not ((self.wd and self.fallo in ("evento_ausente", "evento_antes_de_h")) or
                        (self.k == 1 and self.fallo == "sin_reinicio_inicial")):
                    self.rx.extend(self.proto.armar("E", tick, codigo, "simulado"))
            if self.fallo in ("com_falla", "reinicio_normal_com") and self.k == 1 and tick == 5:
                self.rx.extend(self.proto.armar("L", tick, "COM_FALLA", "A", 1, 1500, 1500))
            if self.wd and self.fallo == "evento_duplicado" and self.k == 2 and tick == 2:
                self.rx.extend(self.proto.armar("E", tick, "WATCHDOG", "duplicado"))
            if tick == 50 and not self.wd:
                self.reinicio_pendiente = self.reloj()+2
        return len(raw)

    def close(self):
        self.cerrada = True


class PeerSimulado:
    def __init__(self, placa):
        self.placa = placa
    def estado(self):
        t = self.placa.reloj()
        alarmas = (1 << 10) if self.placa.fallo == "sin_heartbeat" else 0
        estados = [(t, dict(id=i, equipo=int(self.placa.wd), alarmas=alarmas)) for i in range(3)]
        return dict(error=None, invalidas=0, ultimos_s=estados, edad_s=0)


class TestWatchdog(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.reloj = Reloj()
        self.proto = protocolo_usb(REPO)
        self.usb = None
    def tearDown(self):
        if self.usb:
            self.usb.cerrar()
        self.tmp.cleanup()
    def ejecutar(self, fallo=None):
        placa = PlacaSimulada(self.reloj, self.proto, fallo)
        self.usb = Usb(placa, Path(self.tmp.name)/"usb", self.proto.parsear,
                       reloj=self.reloj, dormir=self.reloj.dormir)
        return ensayar(self.usb, PeerSimulado(placa), self.proto.armar,
                       (0, 200, 200, 10000, 1), reloj=self.reloj, dormir=self.reloj.dormir)
    def test_secuencia_completa(self):
        r = self.ejecutar()
        self.assertTrue(r["ok_automatico"])
        self.assertEqual(r["muestras_buzzer1"], 20)
        self.assertGreaterEqual(r["demora_pc_a50_hasta_p_post_reinicio_s"], 1.9)
    def test_sin_reinicio_no_aprueba(self):
        with self.assertRaises(TimeoutError):
            self.ejecutar("sin_reinicio")
    def test_sin_bit_watchdog_no_aprueba(self):
        with self.assertRaisesRegex(ValueError, "Bit watchdog"):
            self.ejecutar("wd_ausente")
    def test_sin_buzzer_no_aprueba(self):
        with self.assertRaisesRegex(ValueError, "buzzer"):
            self.ejecutar("buzzer_ausente")
    def test_sin_evento_no_aprueba(self):
        with self.assertRaisesRegex(ValueError, "exactamente un evento"):
            self.ejecutar("evento_ausente")
    def test_sin_heartbeat_no_aprueba(self):
        with self.assertRaisesRegex(TimeoutError, "UART"):
            self.ejecutar("sin_heartbeat")
    def test_parametros_incorrectos_no_aprueba(self):
        with self.assertRaisesRegex(ValueError, "P no coincide"):
            self.ejecutar("p_incorrecta")
    def test_tick_incorrecto_no_aprueba(self):
        with self.assertRaisesRegex(ValueError, "Tick"):
            self.ejecutar("tick_incorrecto")
    def test_xor_malo_no_aprueba(self):
        with self.assertRaisesRegex(ValueError, "USB inválida"):
            self.ejecutar("xor_malo")
    def test_ruido_boot_acotado_y_conservado(self):
        self.assertEqual(self.ejecutar("ruido_boot")["ruido_boot"][0]["hex"], "c0")
    def test_ruido_sin_reinicio_no_se_disimula(self):
        with self.assertRaisesRegex(ValueError, "USB inválida"):
            self.ejecutar("ruido_sesion")
    def test_evento_watchdog_duplicado_no_aprueba(self):
        with self.assertRaisesRegex(ValueError, "exactamente un evento"):
            self.ejecutar("evento_duplicado")


class TestPreparacion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)/"repo"
        self.backup = Path(self.tmp.name)/"backup"
        self.fw = self.repo/"firmware/firmware_base"
        self.fw.mkdir(parents=True)
        for n in ARCHIVOS:
            (self.fw/n).write_bytes((REPO/"firmware/firmware_base"/n).read_bytes())
        (self.fw/"marcador.cpp").write_bytes(b"// fuente congelada\n")
        self.original = {n: (self.fw/n).read_bytes() for n in ARCHIVOS}
        manifest = self.repo/"docs/evidencias/congelamiento0124/fuentes_mcu.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(json.dumps(dict(fuentes_normalizadas_sha256={
            "firmware/firmware_base/"+f.name: normalizado(f) for f in self.fw.iterdir()})))
    def tearDown(self):
        self.tmp.cleanup()
    def test_banco_watchdog_y_restauracion_exacta(self):
        preparar(self.repo, self.backup, "banco", "sdra")
        h = (self.fw/"configuracion.h").read_text()
        self.assertIn("#define ENSAYO_WOKWI_TX_USB 0", h)
        self.assertIn("#define MODO_INGENIERIA 1", h)
        preparar(self.repo, self.backup, "watchdog")
        self.assertIn("ENSAYO_BLOQUEO_WATCHDOG = true;", (self.fw/"configuracion.h").read_text())
        preparar(self.repo, self.backup, "restaurar")
        self.assertEqual({n: (self.fw/n).read_bytes() for n in ARCHIVOS}, self.original)
    def test_no_descarta_ediciones_manuales(self):
        preparar(self.repo, self.backup, "banco")
        with (self.fw/"configuracion.cpp").open("ab") as f:
            f.write(b"// trabajo del equipo\n")
        with self.assertRaisesRegex(ValueError, "editada"):
            preparar(self.repo, self.backup, "watchdog")
    def test_fuente_cambiada_no_prepara(self):
        (self.fw/"marcador.cpp").write_text("// cambio\n")
        with self.assertRaisesRegex(ValueError, "Fuentes distintas"):
            preparar(self.repo, self.backup, "banco")
        self.assertFalse(self.backup.exists())
    def test_respaldo_alterado_no_restaurar(self):
        preparar(self.repo, self.backup, "banco")
        (self.backup/"configuracion.h").write_text("alterado")
        with self.assertRaisesRegex(ValueError, "Respaldo alterado"):
            preparar(self.repo, self.backup, "restaurar")
    def test_calibracion_se_convierte_a_muestra_usb(self):
        s = muestra_cero(REPO/"firmware/firmware_base")
        self.assertEqual(len(s), 5)
        self.assertTrue(all(isinstance(x, int) for x in s))
        self.assertTrue(0 < s[3] < 100000)


class TestWatchdogUsb(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.reloj = Reloj()
        self.proto = protocolo_usb(REPO)
        self.usb = None

    def tearDown(self):
        if self.usb:
            self.usb.cerrar()
        self.tmp.cleanup()

    def ejecutar(self, fallo=None):
        placa = PlacaSimulada(self.reloj, self.proto, fallo)
        self.usb = Usb(placa, Path(self.tmp.name)/(fallo or "usb"), self.proto.parsear,
                       reloj=self.reloj, dormir=self.reloj.dormir)
        return watchdog_usb.ensayar_usb(self.usb, self.proto.armar,
            (0, 200, 200, 10000, 1), reloj=self.reloj, dormir=self.reloj.dormir)

    def test_completo_usb_con_pendientes_explicitos(self):
        r = self.ejecutar()
        self.assertTrue(r["ok_usb"])
        self.assertEqual(r["sesiones_buzzer_persistente"], 2)
        self.assertEqual(r["muestras_buzzer1_despues"], 20)
        self.assertIsNone(r["watchdog_uart_persistente"])
        self.assertIn("NO EVALUADA", r["causalidad_exclusiva_buzzer_watchdog"])

    def test_com_falla_permitida_y_registrada(self):
        r = self.ejecutar("com_falla")
        self.assertTrue(r["ok_usb"])
        self.assertEqual(r["buzzer_antes"], {"1": 51})
        self.assertEqual(len(r["com_falla_observada"]), 1)

    def test_reset_normal_y_buzzer_com_no_suplen_watchdog(self):
        with self.assertRaisesRegex(ValueError, "evento WATCHDOG"):
            self.ejecutar("reinicio_normal_com")

    def test_sin_reset_no_aprueba(self):
        with self.assertRaises(TimeoutError):
            self.ejecutar("sin_reinicio")

    def test_watchdog_ausente_y_duplicado_no_aprueban(self):
        for fallo in ("evento_ausente", "evento_duplicado"):
            with self.subTest(fallo=fallo):
                if self.usb:
                    self.usb.cerrar()
                    self.usb = None
                self.reloj = Reloj()
                with self.assertRaisesRegex(ValueError, "evento WATCHDOG"):
                    self.ejecutar(fallo)

    def test_watchdog_previo_no_aprueba(self):
        with self.assertRaisesRegex(ValueError, "antes del bloqueo"):
            self.ejecutar("watchdog_previo")

    def test_watchdog_antes_de_nueva_h_no_suple_causa_del_arranque(self):
        with self.assertRaisesRegex(ValueError, "evento WATCHDOG"):
            self.ejecutar("evento_antes_de_h")

    def test_falta_arranque_limpio_no_aprueba(self):
        with self.assertRaisesRegex(ValueError, "REINICIO inicial"):
            self.ejecutar("sin_reinicio_inicial")

    def test_buzzer_debe_persistir_en_segunda_sesion(self):
        with self.assertRaisesRegex(ValueError, "Buzzer"):
            self.ejecutar("buzzer_segunda_ausente")

    def test_respuestas_incorrectas_no_aprueban(self):
        for fallo in ("buzzer_ausente", "xor_malo", "tick_incorrecto", "p_incorrecta", "version_incorrecta", "h_inesperada"):
            with self.subTest(fallo=fallo):
                if self.usb:
                    self.usb.cerrar()
                    self.usb = None
                self.reloj = Reloj()
                # Usar una salida nueva para cada caso negativo.
                placa = PlacaSimulada(self.reloj, self.proto, fallo)
                self.usb = Usb(placa, Path(self.tmp.name)/fallo, self.proto.parsear,
                               reloj=self.reloj, dormir=self.reloj.dormir)
                with self.assertRaises(ValueError):
                    watchdog_usb.ensayar_usb(self.usb, self.proto.armar,
                        (0, 200, 200, 10000, 1), reloj=self.reloj, dormir=self.reloj.dormir)

    def test_ruido_boot_se_conserva(self):
        self.assertEqual(self.ejecutar("ruido_boot")["ruido_boot"][0]["hex"], "c0")

    def test_ruido_sin_reset_no_se_oculta(self):
        with self.assertRaisesRegex(ValueError, "USB inválida"):
            self.ejecutar("ruido_sesion")

    def test_cli_abre_solo_un_com_y_lo_cierra(self):
        placa = PlacaSimulada(self.reloj, self.proto, "com_falla")
        original = watchdog_usb.ensayar_usb
        def correr(usb, armar, muestra, plazo):
            return original(usb, armar, muestra, plazo, self.reloj, self.reloj.dormir)
        def transporte(serie, salida, parsear):
            return Usb(serie, salida, parsear, self.reloj, self.reloj.dormir)
        salida = Path(self.tmp.name)/"cli"
        with patch("serial.Serial", return_value=placa) as serial_mock, \
             patch.object(watchdog_usb, "comprobar_perfil", return_value=REPO/"firmware/firmware_base"), \
             patch.object(watchdog_usb, "ensayar_usb", side_effect=correr), \
             patch.object(watchdog_usb, "Usb", side_effect=transporte):
            codigo = watchdog_usb.main(["--repo", str(REPO), "--puerto", "COM99", "--salida", str(salida)])
        self.assertEqual(codigo, 0)
        serial_mock.assert_called_once_with("COM99", baudrate=250000, timeout=.01, write_timeout=.3)
        self.assertTrue(placa.cerrada)
        r = json.loads((salida/"verificacion_watchdog_usb.json").read_text())
        self.assertTrue(r["ok_usb"])
        self.assertTrue((salida/"usb/rx.bin").is_file())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    args = parser.parse_args()
    REPO = args.repo.resolve()
    unittest.main(argv=[__file__], verbosity=2)
