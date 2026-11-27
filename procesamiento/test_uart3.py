import importlib.util
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

from protocolo import CODIGOS_ALARMA
from uart3 import DE_LA_RPI, Decodificador, armar_cambio, armar_d, armar_estado, armar_latido, crc16

PARAM = {"vt_ml": 400, "fr_x10": 200, "ie_x10": 20, "peep_x10": 150, "plim_x10": 350, "fio2_pct": 100}
# La biblioteca de referencia de Agustina (protocolo-procesamiento-v3.txt): se lee de su rama, no se copia.
REFERENCIA = "origin/firmware/clinico-0121:firmware/simulacion/protocolo_procesamiento.py"


def decodificar(datos: bytes) -> tuple[list[tuple[str, dict[str, object]]], list[tuple[str, str]]]:
    descartes: list[tuple[str, str]] = []
    return Decodificador(lambda d, m: descartes.append((d, m))).alimentar(datos), descartes


def test_crc_del_vector_conocido() -> None:
    assert crc16(b"123456789") == 0x29B1  # CCITT-FALSE: el de referencia del contrato


def test_las_tramas_del_banco_llegan_dentro_de_d_con_los_mismos_campos() -> None:
    tramas, descartes = decodificar(armar_d("R,499,250,,150,400,,200,21") + armar_d("T,4,-1,3,0,E"))
    (tipo, r), (_, t) = tramas
    assert tipo == "R" and r["vti_ml"] == 400 and r["ppico_x10"] == 250
    assert r["pmeseta_x10"] is None and r["vte_ml"] is None  # vacío = no disponible, nunca 0
    assert t == {"tick": 4, "paw_x10": -1, "flujo_x10": 3, "vol_ml": 0, "fase": "E"}
    assert descartes == []


@pytest.mark.parametrize("codigo", sorted(CODIGOS_ALARMA))
def test_las_11_alarmas(codigo: str) -> None:
    ((tipo, campos),) = decodificar(armar_d(f"L,100,{codigo},A,1,,"))[0]
    assert tipo == "L" and campos["codigo"] == codigo and campos["valor"] is None


def test_snapshot_con_parametros_alarmas_y_estado() -> None:
    s = armar_estado("S", 4, 2, PARAM, alarmas=0b101, equipo=8)
    assert len(s) == 28
    ((tipo, campos),), _ = decodificar(s)
    assert tipo == "S"
    assert campos == {"id": 4, "revision": 2, "alarmas": 0b101, "equipo": 8, **PARAM, "crc": int.from_bytes(s[-2:], "little")}  # fmt: skip


def test_el_latido_lleva_el_id_y_el_crc_del_snapshot() -> None:
    """Como codificarHeartbeat() del firmware: copia los bytes 3..6 (id) y 26..27 (CRC) del S."""
    s = armar_estado("S", 0x01020304, 0, PARAM, 0, 0)
    ((_, campos),), _ = decodificar(s)
    b = armar_latido("B", campos)
    assert len(b) == 11 and b[:3] == b"\xa6\x03B"
    assert b[3:7] == s[3:7] and b[7:9] == s[26:28]
    assert crc16(b[:-2]) == int.from_bytes(b[-2:], "little")


def test_el_cambio_lleva_el_token_y_los_seis_parametros_en_orden() -> None:
    ((_, s),), _ = decodificar(armar_estado("S", 7, 0, PARAM, 0, 0))
    c = armar_cambio(s, {**PARAM, "vt_ml": 410})
    assert len(c) == 23 and c[:3] == b"\xa6\x03C" and c[3:9] == armar_latido("B", s)[3:9]
    assert [int.from_bytes(c[i : i + 2], "little") for i in range(9, 21, 2)] == [410, 200, 20, 150, 350, 100]


def test_junta_una_trama_que_llega_de_a_un_byte() -> None:
    s, d = armar_estado("S", 4, 0, PARAM, 0, 0), Decodificador()
    tramas = [t for b in s for t in d.alimentar(bytes([b]))]
    assert [(tipo, c["id"]) for tipo, c in tramas] == [("S", 4)]


def test_una_trama_danada_se_descarta_y_la_siguiente_llega() -> None:
    buena = armar_d("T,4,-1,3,0,E")
    mala = bytearray(buena)
    mala[6] ^= 1
    tramas, descartes = decodificar(b"ruido" + bytes(mala) + buena)
    assert [t for t, _ in tramas] == ["T"]
    ((datos, motivo),) = descartes  # un aviso por tramo perdido, con el motivo y la cantidad de bytes
    assert motivo == f"{len(b'ruido') + len(mala)} bytes descartados: CRC incorrecto"
    assert datos.startswith(b"ruido".hex(" "))


def test_el_control_no_manda_tramas_de_la_rpi() -> None:
    ((_, s),), _ = decodificar(armar_estado("S", 4, 0, PARAM, 0, 0))
    tramas, descartes = decodificar(armar_latido("B", s) + armar_d("H,1,G,0.9") + armar_d("T,4,-1,3,0,E"))
    assert [t for t, _ in tramas] == ["T"]
    assert len(descartes) == 2


def test_lee_tambien_lo_que_manda_la_rpi() -> None:
    """Lo usa el Arduino falso para ver los latidos y los cambios que le llegan."""
    ((_, s),), _ = decodificar(armar_estado("S", 7, 0, PARAM, 0, 0))
    d = Decodificador(largos=DE_LA_RPI)
    b, c = d.alimentar(armar_latido("B", s) + armar_cambio(s, {**PARAM, "vt_ml": 410}))
    assert b == ("B", {"id": 7, "crc_s": s["crc"]})
    assert c == ("C", {"id": 7, "crc_s": s["crc"], **PARAM, "vt_ml": 410})


@pytest.fixture(scope="module")
def referencia(tmp_path_factory: pytest.TempPathFactory) -> ModuleType:
    try:
        codigo = subprocess.run(["git", "show", REFERENCIA], capture_output=True, encoding="utf-8", check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("sin acceso a la rama firmware/clinico-0121 (hacer git fetch)")
    ruta = Path(tmp_path_factory.mktemp("referencia")) / "protocolo_procesamiento.py"
    ruta.write_text(codigo, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("protocolo_procesamiento", ruta)
    assert spec and spec.loader
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_mismos_bytes_que_la_referencia_de_agustina(referencia: ModuleType) -> None:
    v = list(PARAM.values())
    for tipo in ("S", "K", "N"):
        assert armar_estado(tipo, 9, 3, PARAM, alarmas=0x404, equipo=0x81) == referencia.armar(tipo, 9, 3, *v, 0x404, 0x81)  # fmt: skip
    assert armar_d("R,499,250,,150,400,,200,21") == referencia.armar("D", "R,499,250,,150,400,,200,21")
    ((_, s),), _ = decodificar(armar_estado("S", 9, 3, PARAM, 0, 0))
    for tipo in ("B", "Q", "F"):
        assert armar_latido(tipo, s) == referencia.armar(tipo, 9, s["crc"])
    assert armar_cambio(s, PARAM) == referencia.armar("C", 9, s["crc"], *v)


def test_contesta_el_latido_igual_que_el_cliente_de_referencia(referencia: ModuleType) -> None:
    s = referencia.armar("S", 4, 0, *PARAM.values(), 3, 0)
    ((_, campos),), _ = decodificar(s)
    assert armar_latido("B", campos) == referencia.Cliente().observar(s)


def test_acepta_cuerpos_d_de_hasta_63_bytes() -> None:
    """El contrato permite 63; el parser del banco corta en 64 caracteres con $ y checksum (60 de cuerpo)."""
    cuerpo = "E,123456,OTRO,TWI_ERR=" + "9" * 41
    assert len(cuerpo) == 63
    tramas, descartes = decodificar(armar_d(cuerpo))
    assert descartes == [] and tramas == [("E", {"tick": 123456, "codigo": "OTRO", "texto": "TWI_ERR=" + "9" * 41})]
