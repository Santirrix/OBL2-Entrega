"""Comprueba la configuracion del runner con la implementacion real de pySerial.

No abre sockets: solo se simulan las confirmaciones remotas de configuracion.
"""
import ast
import socket
import sys
import struct
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import serial
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'simulacion'))
from recepcion_com_wokwi import configurar_tcp


class AperturaRFC2217(unittest.TestCase):
    def test_nodelay_en_socket_tcp_real(self):
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
            self.assertTrue(configurar_tcp(SimpleNamespace(_socket=sock)))
            self.assertEqual(sock.getsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY),1)
    def puerto(self, **kwargs):
        return serial.serial_for_url(
            'rfc2217://localhost:4000', do_not_open=True, **kwargs)

    def test_parametros_reales_del_runner_son_admitidos(self):
        fuente = Path(__file__).resolve().parents[1] / 'simulacion/probar_com_wokwi.py'
        arbol = ast.parse(fuente.read_text(encoding='utf-8'))
        llamadas = [n for n in ast.walk(arbol) if isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute)
                    and n.func.attr == 'serial_for_url']
        self.assertEqual(len(llamadas), 1)
        kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in llamadas[0].keywords}
        puerto = self.puerto(**kwargs)
        self.assertIsNone(puerto.write_timeout)
        self.assertEqual(puerto.timeout, .02)
        self.assertEqual(puerto.baudrate, 250000)
        # _reconfigure_port es el metodo real que produjo el traceback.
        ajustes = {n: SimpleNamespace(set=Mock(), active=True)
                   for n in ('baudrate', 'datasize', 'parity', 'stopsize')}
        puerto._socket = object()
        puerto._rfc2217_port_settings = ajustes
        puerto.rfc2217_set_control = Mock()
        try:
            puerto._reconfigure_port()
            ajustes['baudrate'].set.assert_called_once_with(struct.pack(b'!I', 250000))
            puerto.rfc2217_set_control.assert_called_once()
        finally:
            puerto._socket = None
            puerto.close()

    def test_reproduce_rechazo_del_argumento_anterior(self):
        puerto = self.puerto(baudrate=250000, timeout=.02, write_timeout=2)
        puerto._socket = object()
        try:
            with self.assertRaisesRegex(NotImplementedError, 'write_timeout'):
                puerto._reconfigure_port()
        finally:
            puerto._socket = None
            puerto.close()


if __name__ == '__main__':
    unittest.main()
