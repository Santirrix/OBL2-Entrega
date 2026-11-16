# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
"""
Protocolo de comunicación USB (sección 4 del manual).

Trama:  $TIPO,campo1,...,campoN*CC\\n
CC = XOR de los bytes entre '$' y '*', en hexadecimal (2 dígitos, mayúscula).
"""

from __future__ import annotations

VERSION_PROTOCOLO = 1
LARGO_MAXIMO = 64

# Cantidad de campos de cada trama. None = cantidad variable (el último campo es texto).
CAMPOS = {
    # banco -> control
    "K": 3, "S": 6, "X": 2,
    # control -> banco
    "H": 3, "P": 7, "A": 6, "T": 5, "R": 8, "L": 6, "E": 3, "D": None,
}
DE_CONTROL = {"H", "P", "A", "T", "R", "L", "E", "D"}

CODIGOS_ALARMA = {
    "PAW_ALTA", "PAW_BAJA", "PEEP_BAJA", "APNEA", "VT_ALTO", "VT_BAJO",
    "FIO2_ALTA", "FIO2_BAJA", "GAS_FALLA", "ALIM_FALLA", "COM_FALLA",
}
CODIGOS_EVENTO = {"REINICIO", "WATCHDOG", "TRAMA_INVALIDA", "SENSOR_FALLA", "OTRO"}


class ErrorTrama(Exception):
    pass


def checksum(cuerpo: str) -> str:
    x = 0
    for b in cuerpo.encode("ascii", errors="replace"):
        x ^= b
    return f"{x:02X}"


def armar(tipo: str, *campos) -> bytes:
    cuerpo = ",".join([tipo] + ["" if c is None else str(c) for c in campos])
    return f"${cuerpo}*{checksum(cuerpo)}\n".encode("ascii")


def _entero(texto: str, nombre: str, vacio_ok: bool = False):
    if texto == "":
        if vacio_ok:
            return None
        raise ErrorTrama(f"campo {nombre} vacío")
    try:
        return int(texto)
    except ValueError:
        raise ErrorTrama(f"campo {nombre} no es entero: {texto!r}")


def parsear(linea: str):
    """
    Valida una línea y devuelve (tipo, campos) con los campos ya convertidos.
    Lanza ErrorTrama si el formato o el checksum son inválidos.
    """
    linea = linea.strip()
    if len(linea) > LARGO_MAXIMO:
        raise ErrorTrama(f"trama de {len(linea)} caracteres (máximo {LARGO_MAXIMO})")
    if not linea.startswith("$") or "*" not in linea:
        raise ErrorTrama("falta '$' o '*'")
    cuerpo, _, cc = linea[1:].rpartition("*")
    if cc.upper() != checksum(cuerpo):
        raise ErrorTrama(f"checksum incorrecto (recibido {cc}, calculado {checksum(cuerpo)})")
    partes = cuerpo.split(",")
    tipo, campos = partes[0], partes[1:]
    if tipo not in CAMPOS:
        raise ErrorTrama(f"tipo de trama desconocido: {tipo!r}")
    esperado = CAMPOS[tipo]
    if esperado is None:
        if len(campos) < 1:
            raise ErrorTrama(f"trama {tipo} sin campos")
        campos = [campos[0], ",".join(campos[1:])]
    elif len(campos) != esperado:
        raise ErrorTrama(f"trama {tipo} con {len(campos)} campos (se esperaban {esperado})")
    return tipo, _convertir(tipo, campos)


def _convertir(tipo: str, c: list):
    e = _entero
    if tipo == "H":
        return {"proto": e(c[0], "proto"), "grupo": c[1], "fw": c[2]}
    if tipo == "K":
        return {"proto": e(c[0], "proto"), "dt_ms": e(c[1], "dt_ms"), "escala_dp": e(c[2], "escala_dp")}
    if tipo == "S":
        return {"tick": e(c[0], "tick"), "dp": e(c[1], "dp"), "paw_mv": e(c[2], "paw_mv"),
                "pres_mv": e(c[3], "pres_mv"), "o2_uv": e(c[4], "o2_uv"), "din": e(c[5], "din")}
    if tipo == "X":
        return {"tick": e(c[0], "tick"), "motivo": c[1]}
    if tipo == "P":
        nombres = ["tick", "vt_ml", "fr_x10", "ie_x10", "peep_x10", "plim_x10", "fio2_pct"]
        return {n: e(v, n) for n, v in zip(nombres, c)}
    if tipo == "A":
        d = {n: e(v, n) for n, v in zip(["tick", "vo2", "vaire", "vinsp", "piloto", "buzzer"], c)}
        for n in ("vo2", "vaire", "vinsp", "buzzer"):
            if d[n] not in (0, 1):
                raise ErrorTrama(f"A: {n} debe ser 0 o 1")
        if not 0 <= d["piloto"] <= 255:
            raise ErrorTrama("A: piloto debe estar entre 0 y 255")
        return d
    if tipo == "T":
        if c[4] not in ("I", "P", "E"):
            raise ErrorTrama("T: fase debe ser I, P o E")
        return {"tick": e(c[0], "tick"), "paw_x10": e(c[1], "paw_x10", True),
                "flujo_x10": e(c[2], "flujo_x10", True), "vol_ml": e(c[3], "vol_ml", True),
                "fase": c[4]}
    if tipo == "R":
        nombres = ["tick", "ppico_x10", "pmeseta_x10", "peep_x10", "vti_ml", "vte_ml", "fr_x10", "fio2_pct"]
        d = {n: e(v, n, n != "tick") for n, v in zip(nombres, c)}
        return d
    if tipo == "L":
        if c[1] not in CODIGOS_ALARMA:
            raise ErrorTrama(f"L: código de alarma desconocido {c[1]!r}")
        if c[2] not in ("A", "M", "B"):
            raise ErrorTrama("L: prioridad debe ser A, M o B")
        estado = e(c[3], "estado")
        if estado not in (0, 1, 2):
            raise ErrorTrama("L: estado debe ser 0, 1 o 2")
        return {"tick": e(c[0], "tick"), "codigo": c[1], "prioridad": c[2], "estado": estado,
                "valor": e(c[4], "valor", True), "limite": e(c[5], "limite", True)}
    if tipo == "E":
        return {"tick": e(c[0], "tick"), "codigo": c[1], "texto": c[2]}
    if tipo == "D":
        return {"tick": e(c[0], "tick"), "texto": c[1]}
    raise ErrorTrama(f"tipo {tipo}")


class LectorLineas:
    """Acumula bytes y devuelve líneas completas, descartando basura y excesos."""

    def __init__(self):
        self.buffer = bytearray()

    def alimentar(self, datos: bytes):
        self.buffer.extend(datos)
        lineas = []
        while True:
            i = self.buffer.find(b"\n")
            if i < 0:
                if len(self.buffer) > 256:        # línea sin fin: se descarta
                    lineas.append(self.buffer.decode("ascii", "replace"))
                    self.buffer.clear()
                break
            linea = self.buffer[:i].decode("ascii", "replace").strip("\r")
            del self.buffer[:i + 1]
            j = linea.find("$")
            if j > 0:
                linea = linea[j:]                 # basura antes de '$' (por ejemplo, tras un reinicio)
            if linea:
                lineas.append(linea)
        return lineas
