import json
import urllib.error
import urllib.request
from collections.abc import Iterator

import pytest

from api_analisis import MAX_CUERPO, EstadoAnalisis, ServidorAnalisis, validar_sugerencia


@pytest.fixture
def api() -> Iterator[tuple[ServidorAnalisis, list[dict[str, object]]]]:
    sugerencias: list[dict[str, object]] = []
    servidor = ServidorAnalisis(EstadoAnalisis(), sugerencias.append, puerto=0)  # puerto libre cualquiera
    servidor.iniciar()
    yield servidor, sugerencias
    servidor.detener()


def pedir(servidor: ServidorAnalisis, ruta: str, cuerpo: bytes | None = None) -> tuple[int, dict[str, object]]:
    url = f"http://127.0.0.1:{servidor.puerto}{ruta}"
    pedido = urllib.request.Request(url, data=cuerpo, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=5) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_escucha_solo_en_la_propia_rpi(api: tuple[ServidorAnalisis, list]) -> None:
    servidor, _ = api
    assert servidor._http.server_address[0] == "127.0.0.1"


def test_estado_y_curvas(api: tuple[ServidorAnalisis, list]) -> None:
    servidor, _ = api
    servidor.estado.actualizar(parametros={"vt_ml": 400}, tick=1520, firmware="0.12.4-vol")
    for tick in (1512, 1516, 1520):
        servidor.estado.agregar_muestra({"tick": tick, "t_s": tick / 100, "paw_cmh2o": 15.2, "flujo_lmin": 31.5,
                                         "vol_ml": 210, "fase": "I"})  # fmt: skip
    codigo, estado = pedir(servidor, "/v1/estado")
    assert codigo == 200 and estado["parametros"] == {"vt_ml": 400} and estado["frecuencia_curvas_hz"] == 25
    codigo, curvas = pedir(servidor, "/v1/curvas?desde_tick=1516")
    assert codigo == 200 and curvas["frecuencia_hz"] == 25
    assert [m["tick"] for m in curvas["muestras"]] == [1516, 1520]
    assert pedir(servidor, "/v1/curvas?desde_tick=x")[0] == 400
    assert pedir(servidor, "/v1/nada")[0] == 404


def test_si_el_control_se_reinicia_las_curvas_empiezan_de_nuevo() -> None:
    estado = EstadoAnalisis()
    estado.agregar_muestra({"tick": 5000})
    estado.agregar_muestra({"tick": 4})  # el tick volvió a 0
    assert [m["tick"] for m in estado.curvas()] == [4]


def test_una_sugerencia_valida_solo_se_entrega_a_la_pantalla(api: tuple[ServidorAnalisis, list]) -> None:
    servidor, sugerencias = api
    cuerpo = {"origen": "estimador", "texto": "Complacencia 20 mL/cmH2O", "parametros": {"vt_ml": 350}}
    codigo, respuesta = pedir(servidor, "/v1/sugerencias", json.dumps(cuerpo).encode())
    assert codigo == 202 and "nunca se aplica sola" in str(respuesta["nota"])
    assert sugerencias == [cuerpo]


@pytest.mark.parametrize(
    "cuerpo",
    [
        b"no es json",
        b"[1, 2]",
        json.dumps({"origen": "x"}).encode(),  # sin texto
        json.dumps({"texto": "y" * 301}).encode(),
        json.dumps({"texto": "subir la PEEP", "parametros": {"peep_x10": 205}}).encode(),  # fuera de rango
        json.dumps({"texto": "Vt", "parametros": {"vt_ml": 405}}).encode(),  # fuera de paso
        json.dumps({"texto": "Vt", "parametros": {"vt_ml": True}}).encode(),
        json.dumps({"texto": "talla", "parametros": {"talla_cm": 170}}).encode(),  # no es un parámetro
    ],
)
def test_una_sugerencia_invalida_se_rechaza_y_no_llega(api: tuple[ServidorAnalisis, list], cuerpo: bytes) -> None:
    servidor, sugerencias = api
    assert pedir(servidor, "/v1/sugerencias", cuerpo)[0] == 400
    assert sugerencias == []


def test_cuerpo_demasiado_grande(api: tuple[ServidorAnalisis, list]) -> None:
    servidor, sugerencias = api
    assert pedir(servidor, "/v1/sugerencias", b"x" * (MAX_CUERPO + 1))[0] == 413
    assert sugerencias == []


def test_validar_sugerencia_completa_el_origen() -> None:
    assert validar_sugerencia({"texto": " revisar auto-PEEP "}) == {
        "origen": "análisis externo",
        "texto": "revisar auto-PEEP",
        "parametros": {},
    }
