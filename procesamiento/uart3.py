"""Tramas del enlace con el control: el contrato UART3 de Agustina (protocolo-procesamiento-v3.txt).

Todas empiezan A6 03 TIPO, con enteros sin signo little endian y al final un CRC16 CCITT-FALSE
de todos los bytes anteriores (también little endian).

    control -> RPi:  S (estado cada 500 ms), K / N (cambio aceptado / rechazado), 28 bytes:
                     id, revisión, máscara de alarmas, los seis parámetros y estado del equipo.
                     D: el cuerpo de una trama T, R, L, E o P del banco, sin $, checksum ni \\n.
    RPi -> control:  B (latido), Q / F (apagado), 11 bytes: el id y el CRC del S que contestan.
                     C (cambio de parámetros), 23 bytes: lo mismo y los seis parámetros.

Las tramas D se convierten con el parser del banco, así que llegan con los mismos campos de siempre.
"""

import struct
from collections.abc import Callable

from parametros import PARAMETROS
from protocolo import ErrorTrama, checksum, parsear

CABECERA = b"\xa6\x03"
ORDEN = tuple(PARAMETROS)  # vt, fr, ie, peep, plim, fio2: el mismo orden que la trama P
ESTADO = struct.Struct("<IIH6HB")  # id, revisión, alarmas, seis parámetros, estado del equipo
TOKEN = struct.Struct("<IH")  # id y CRC del S que se contesta
SEIS = struct.Struct("<6H")
# Largo total de cada trama según quién la manda. D: 6 + el largo del cuerpo, que viene en el byte 3.
DEL_CONTROL = {"S": 3 + ESTADO.size + 2, "K": 3 + ESTADO.size + 2, "N": 3 + ESTADO.size + 2, "D": 0}
DE_LA_RPI = {"B": 3 + TOKEN.size + 2, "Q": 3 + TOKEN.size + 2, "F": 3 + TOKEN.size + 2, "C": 3 + TOKEN.size + SEIS.size + 2}  # fmt: skip
MAX_D = 63
DEL_CONTROL_EN_D = {"T", "R", "L", "E", "P"}
# Bits 0..10 de la máscara de alarmas del S/K/N, en este orden.
ALARMAS = ("PAW_ALTA", "PAW_BAJA", "PEEP_BAJA", "APNEA", "VT_ALTO", "VT_BAJO", "FIO2_ALTA", "FIO2_BAJA", "GAS_FALLA", "ALIM_FALLA", "COM_FALLA")  # fmt: skip
MASCARA_ALARMAS = (1 << len(ALARMAS)) - 1
# Bits 0..7 del estado del equipo del S/K/N (protecciones_equipo.h y capturarEstadoProcesamiento() del firmware).
EQUIPO = ("watchdog", "VINSP trabada", "sin 24 V en las válvulas", "apagado solicitado", "espera el fin de la ventilación", "alimentación liberada", "fallo temporal enclavado", "el control perdió tramas")  # fmt: skip
APAGADO_SOLICITADO, ESPERA_FIN, ALIMENTACION_LIBERADA = 1 << 3, 1 << 4, 1 << 5
MOSTRAR_BYTES = 64  # en el log, lo descartado se guarda en hexadecimal hasta este largo


def crc16(datos: bytes) -> int:
    """CRC16 CCITT-FALSE: polinomio 1021, inicial FFFF, sin reflexión ni XOR final."""
    crc = 0xFFFF
    for b in datos:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return crc


def _con_crc(cuerpo: bytes) -> bytes:
    return cuerpo + crc16(cuerpo).to_bytes(2, "little")


def armar_estado(tipo: str, id_: int, revision: int, parametros: dict[str, int], alarmas: int, equipo: int) -> bytes:
    """S, K o N. Lo manda el control (acá, para el Arduino falso y las pruebas)."""
    valores = (parametros[c] for c in ORDEN)
    return _con_crc(CABECERA + tipo.encode() + ESTADO.pack(id_, revision, alarmas, *valores, equipo))


def armar_d(cuerpo: str) -> bytes:
    """Una trama del banco sin $ ni checksum, por ejemplo "T,4,-1,3,0,E"."""
    datos = cuerpo.encode("ascii")
    if len(datos) > MAX_D:
        raise ValueError(f"cuerpo de {len(datos)} bytes (máximo {MAX_D})")
    return _con_crc(CABECERA + b"D" + bytes([len(datos)]) + datos)


def _token(snapshot: dict[str, object]) -> bytes:
    """Lo que identifica al S que se contesta: su id y su CRC."""
    return TOKEN.pack(snapshot["id"], snapshot["crc"])


def armar_latido(tipo: str, snapshot: dict[str, object]) -> bytes:
    """B (latido), Q (apagado seguro) o F (fin de ventilación), contestando a un S."""
    return _con_crc(CABECERA + tipo.encode() + _token(snapshot))


def armar_cambio(snapshot: dict[str, object], parametros: dict[str, int]) -> bytes:
    """C: pide aplicar los seis parámetros juntos. Va contra un S reciente (menos de 400 ms)."""
    return _con_crc(CABECERA + b"C" + _token(snapshot) + SEIS.pack(*(parametros[c] for c in ORDEN)))


def _largo(buffer: bytearray, largos: dict[str, int]) -> int:
    """Largo total de la trama que empieza en el buffer (de al menos 4 bytes); 0 si no es de las esperadas."""
    tipo = chr(buffer[2])
    if tipo == "D" and tipo in largos:
        return buffer[3] + 6 if buffer[3] <= MAX_D else 0
    return largos.get(tipo, 0)


def _convertir(marco: bytes) -> tuple[str, dict[str, object]]:
    tipo, crc = chr(marco[2]), int.from_bytes(marco[-2:], "little")
    if tipo == "D":
        try:
            cuerpo = marco[4:-2].decode("ascii")
        except UnicodeDecodeError as e:
            raise ErrorTrama("cuerpo D no es ASCII") from e
        if cuerpo.split(",")[0] not in DEL_CONTROL_EN_D:
            raise ErrorTrama(f"trama D con {cuerpo[:1]!r}: el control solo manda T, R, L, E y P")
        return parsear(f"${cuerpo}*{checksum(cuerpo)}")
    if tipo in DE_LA_RPI:
        id_, crc_s = TOKEN.unpack(marco[3:9])
        return tipo, {"id": id_, "crc_s": crc_s, **dict(zip(ORDEN, SEIS.unpack(marco[9:-2]) if tipo == "C" else ()))}
    id_, revision, alarmas, *valores, equipo = ESTADO.unpack(marco[3:-2])
    if alarmas & ~MASCARA_ALARMAS:
        raise ErrorTrama(f"máscara de alarmas inválida: {alarmas:#06x}")
    return tipo, {"id": id_, "revision": revision, "alarmas": alarmas, "equipo": equipo, **dict(zip(ORDEN, valores)), "crc": crc}  # fmt: skip


class Decodificador:
    """Junta los bytes que llegan y devuelve (tipo, campos) de cada trama válida, en orden.

    Lo que no forma una trama válida se descarta y se avisa con al_descartar(datos, motivo): una vez por cada
    tramo de bytes perdidos (en hexadecimal, con la cantidad al principio del motivo) y una por cada trama D
    con CRC bueno pero contenido inválido (con su texto).

    Por defecto lee lo que manda el control; con largos=DE_LA_RPI, lo que manda la RPi (para el Arduino falso).
    """

    def __init__(
        self, al_descartar: Callable[[str, str], None] | None = None, largos: dict[str, int] = DEL_CONTROL
    ) -> None:
        self.al_descartar = al_descartar
        self.largos = largos
        self._buffer = bytearray()
        self._perdidos = bytearray()
        self._motivo: str | None = None

    def alimentar(self, datos: bytes) -> list[tuple[str, dict[str, object]]]:
        self._buffer.extend(datos)
        tramas = []
        while self._buffer:
            inicio = self._buffer.find(CABECERA)
            if inicio != 0:  # basura antes de la cabecera; un A6 al final puede ser el comienzo de una
                hasta = inicio if inicio > 0 else len(self._buffer) - (self._buffer[-1] == CABECERA[0])
                if hasta == 0:
                    break
                self._perder(hasta)
                continue
            if len(self._buffer) < 4:
                break
            largo = _largo(self._buffer, self.largos)
            if not largo:
                self._perder(1, f"tipo {chr(self._buffer[2])!r} desconocido")
                continue
            if len(self._buffer) < largo:
                break
            marco = bytes(self._buffer[:largo])
            if crc16(marco[:-2]) != int.from_bytes(marco[-2:], "little"):
                self._perder(1, "CRC incorrecto")  # se sigue buscando desde el byte siguiente
                continue
            del self._buffer[:largo]
            self._avisar_perdidos()
            try:
                tramas.append(_convertir(marco))
            except ErrorTrama as e:
                self._avisar(marco[4:-2].decode("ascii", "replace") if marco[2:3] == b"D" else marco.hex(" "), str(e))
        self._avisar_perdidos()
        return tramas

    def _perder(self, n: int, motivo: str | None = None) -> None:
        self._perdidos.extend(self._buffer[:n])
        del self._buffer[:n]
        self._motivo = self._motivo or motivo

    def _avisar_perdidos(self) -> None:
        if not self._perdidos:
            return
        n, motivo = len(self._perdidos), self._motivo
        hexa = self._perdidos[:MOSTRAR_BYTES].hex(" ") + (" …" if n > MOSTRAR_BYTES else "")
        self._avisar(hexa, f"{n} bytes descartados: {motivo}" if motivo else f"{n} bytes fuera de trama")
        self._perdidos.clear()
        self._motivo = None

    def _avisar(self, datos: str, motivo: str) -> None:
        if self.al_descartar:
            self.al_descartar(datos, motivo)
