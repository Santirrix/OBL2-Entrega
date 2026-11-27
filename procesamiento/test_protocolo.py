import pytest

from protocolo import ErrorTrama, LectorLineas, armar, parsear

# Tramas reales del firmware 0.9-control-aj4 (resultados/wokwi09_ajuste4_sano_300s, rama firmware/fase4-control).
REALES = [
    ("P", {"tick": 0, "vt_ml": 400, "fr_x10": 200, "ie_x10": 20, "peep_x10": 150, "plim_x10": 350, "fio2_pct": 100}),
    ("D", {"tick": 0, "texto": "juego=prueba02"}),
    ("T", {"tick": 0, "paw_x10": -1, "flujo_x10": 3, "vol_ml": 0, "fase": "E"}),
    ("E", {"tick": 0, "codigo": "REINICIO", "texto": "inicio firmware"}),
    (
        "R",
        {
            "tick": 364,
            "ppico_x10": 148,
            "pmeseta_x10": 79,
            "peep_x10": 78,
            "vti_ml": 397,
            "vte_ml": 0,
            "fr_x10": 200,
            "fio2_pct": 24,
        },
    ),
]


@pytest.mark.parametrize(("tipo", "campos"), REALES)
def test_tramas_reales_ida_y_vuelta(tipo: str, campos: dict[str, object]) -> None:
    linea = armar(tipo, *campos.values()).decode()
    assert parsear(linea) == (tipo, campos)


def test_campo_vacio_es_no_disponible() -> None:
    _, r = parsear(armar("R", 500, 250, None, 50, 400, None, 200, 40).decode())
    assert r["pmeseta_x10"] is None and r["vte_ml"] is None


def test_alarma_valida() -> None:
    _, l_ = parsear(armar("L", 1200, "PAW_BAJA", "A", 1, 20, 120).decode())
    assert l_ == {"tick": 1200, "codigo": "PAW_BAJA", "prioridad": "A", "estado": 1, "valor": 20, "limite": 120}


@pytest.mark.parametrize(
    "linea",
    [
        "$T,0,-1,3,0,E*00",  # checksum mal
        armar("L", 1, "INVENTADA", "A", 1, 0, 0).decode(),  # código de alarma desconocido
        armar("D", 0, "x" * 70).decode(),  # más de 64 caracteres
        "T,0,-1,3,0,E",  # sin $ ni *
    ],
)
def test_rechaza_tramas_invalidas(linea: str) -> None:
    with pytest.raises(ErrorTrama):
        parsear(linea)


def test_lector_junta_pedazos_y_descarta_basura() -> None:
    trama = armar("T", 4, 150, 0, 0, "E")
    lector = LectorLineas()
    assert lector.alimentar(b"\x00\xffbasura" + trama[:7]) == []
    assert lector.alimentar(trama[7:]) == [trama.decode().strip()]
