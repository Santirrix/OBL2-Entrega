"""Pruebas del receptor VCD con señales UART sintéticas."""
import tempfile
import unittest
from pathlib import Path
from verificar_uart_vcd import transiciones, decodificar, verificar

def senal(datos):
    bit = 1 / 38400
    t = 0.001
    cambios = [(0, 1)]
    nivel = 1
    for byte in datos:
        bits = [0] + [(byte >> i) & 1 for i in range(8)] + [1]
        for valor in bits:
            if valor != nivel:
                cambios.append((t, valor))
                nivel = valor
            t += bit
    return cambios, t + bit

class ReceptorTest(unittest.TestCase):
    def test_secuencia_y_vcd(self):
        datos = []
        for tick in range(300):
            bajo, alto = tick & 255, tick >> 8
            datos.extend([0xa5, bajo, alto, 0xa5 ^ bajo ^ alto])
        cambios, fin = senal(datos)
        with tempfile.TemporaryDirectory() as carpeta:
            p = Path(carpeta) / "uart.vcd"
            texto = "$timescale\n  1 ns\n$end\n$var wire 1 ! SOFT_TX $end\n$enddefinitions $end\n"
            texto += "".join(f"#{round(t * 1e9)}\n{v}!\n" for t, v in cambios)
            texto += f"#{round(fin * 1e9)}\n"
            p.write_text(texto)
            recibidos = decodificar(*transiciones(p, "SOFT_TX"), 38400)
            self.assertEqual(recibidos, datos)
            verificar(recibidos, 300)

    def test_xor_corrupto(self):
        with self.assertRaises(ValueError):
            verificar([0xa5, 0, 0, 0], 1)

    def test_captura_incompleta(self):
        cambios, fin = senal([0xa5])
        with self.assertRaises(ValueError):
            decodificar(cambios, fin - 5 / 38400, 38400)

    def test_bytes_faltantes(self):
        with self.assertRaises(ValueError):
            verificar([], 1)

if __name__ == "__main__":
    unittest.main()
