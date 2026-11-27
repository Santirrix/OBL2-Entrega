import pytest

from parametros import (
    AVISO_PLIM,
    PARAMETROS,
    FaltaConfirmacion,
    a_pantalla,
    a_trama,
    aviso_plim,
    es_valido,
    pide_confirmacion,
    validar_cambio,
)

VIGENTES = {"vt_ml": 400, "fr_x10": 200, "ie_x10": 20, "peep_x10": 150, "plim_x10": 350, "fio2_pct": 100}

# (campo, válidos en los bordes, inválidos: fuera de rango o de paso)
CASOS = [
    ("vt_ml", [100, 600], [90, 610, 405]),
    ("fr_x10", [60, 300], [50, 310, 205]),
    ("ie_x10", [10, 15, 30], [5, 35, 12]),
    ("peep_x10", [50, 200], [40, 210, 155]),
    ("plim_x10", [150, 700], [140, 710, 355]),
    ("fio2_pct", [21, 100], [20, 101]),
]


@pytest.mark.parametrize(("campo", "validos", "invalidos"), CASOS)
def test_rango_y_paso(campo: str, validos: list[int], invalidos: list[int]) -> None:
    assert all(es_valido(campo, v) for v in validos)
    assert not any(es_valido(campo, v) for v in invalidos)


def test_trama_p_real_del_firmware_es_valida() -> None:
    # Por defecto del firmware 0.9-control-aj4 = columna "Por defecto" del PDF.
    p = {"vt_ml": 400, "fr_x10": 200, "ie_x10": 20, "peep_x10": 150, "plim_x10": 350, "fio2_pct": 100}
    assert set(p) == set(PARAMETROS)
    assert all(es_valido(c, v) for c, v in p.items())


@pytest.mark.parametrize(("ie_x10", "texto"), [(10, "1:1"), (15, "1:1,5"), (20, "1:2"), (25, "1:2,5"), (30, "1:3")])
def test_ie_en_pantalla(ie_x10: int, texto: str) -> None:
    assert a_pantalla("ie_x10", ie_x10) == texto


def test_unidades_en_pantalla() -> None:
    assert a_pantalla("vt_ml", 400) == "400 mL"
    assert a_pantalla("fr_x10", 200) == "20 rpm"
    assert a_pantalla("peep_x10", 150) == "15 cmH2O"
    assert a_pantalla("fio2_pct", 21) == "21 %"


def test_ida_y_vuelta_pantalla_trama() -> None:
    assert a_trama("ie_x10", 2.5) == 25
    assert a_trama("fr_x10", 20) == 200
    assert a_trama("peep_x10", 0.1 * 3 * 50) == 150  # 15.000000000000002 por flotantes
    assert a_trama("vt_ml", 400) == 400


def test_confirmacion_plim_por_encima_de_35() -> None:
    assert not pide_confirmacion(350)
    assert pide_confirmacion(360)


def test_cambio_valido_registra_solo_lo_que_cambio() -> None:
    assert validar_cambio(VIGENTES, {"vt_ml": 450, "fr_x10": 200}) == {"vt_ml": [400, 450]}


def test_cambio_con_valor_invalido_se_rechaza() -> None:
    with pytest.raises(ValueError, match="vt_ml"):
        validar_cambio(VIGENTES, {"vt_ml": 455})


def test_plim_mayor_a_35_sin_confirmar_se_rechaza() -> None:
    with pytest.raises(FaltaConfirmacion, match="confirmación"):
        validar_cambio(VIGENTES, {"plim_x10": 400})


def test_plim_mayor_a_35_confirmado_queda_en_el_detalle() -> None:
    detalle = validar_cambio(VIGENTES, {"plim_x10": 400}, plim_confirmado=True)
    assert detalle == {"plim_x10": [350, 400], "plim_confirmado": True}


def test_plim_ya_vigente_mayor_a_35_no_pide_confirmar_otra_vez() -> None:
    vigentes = VIGENTES | {"plim_x10": 400}
    assert validar_cambio(vigentes, {"vt_ml": 450, "plim_x10": 400}) == {"vt_ml": [400, 450]}


def test_aviso_plim_solo_con_paw_alta() -> None:
    assert aviso_plim({"PAW_ALTA", "VT_BAJO"}) == AVISO_PLIM
    assert aviso_plim({"PAW_BAJA"}) is None
