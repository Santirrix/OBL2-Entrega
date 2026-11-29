import pytest

from calculos import (
    consumo_o2_lmin,
    detalle_vt,
    driving_pressure_cmh2o,
    peso_predicho_kg,
    volumen_minuto_lmin,
    vt_sugerido_ml,
)

# Basada en una trama R real (firmware 0.9-control-aj4, corrida sano); vte_ml cambiado de 0 a 390.
R = {
    "tick": 364,
    "ppico_x10": 148,
    "pmeseta_x10": 79,
    "peep_x10": 78,
    "vti_ml": 397,
    "vte_ml": 390,
    "fr_x10": 200,
    "fio2_pct": 24,
}


def test_peso_predicho() -> None:
    assert peso_predicho_kg(170, "hombre") == pytest.approx(66.016)
    assert peso_predicho_kg(160, "mujer") == pytest.approx(52.416)


@pytest.mark.parametrize(
    ("talla", "sexo", "vt"),
    [(170, "hombre", 400), (160, "mujer", 310), (100, "mujer", 100), (250, "hombre", 600)],
)
def test_vt_sugerido_redondea_y_acota(talla: float, sexo: str, vt: int) -> None:
    assert vt_sugerido_ml(talla, sexo) == vt


def test_sexo_invalido() -> None:
    with pytest.raises(ValueError):
        vt_sugerido_ml(170, "x")


def test_detalle_vt() -> None:
    assert detalle_vt(170, "hombre", 420) == {
        "talla_cm": 170,
        "sexo": "hombre",
        "peso_predicho_kg": 66.0,
        "vt_sugerido_ml": 400,
        "vt_aceptado_ml": 420,
    }


def test_driving_pressure() -> None:
    assert driving_pressure_cmh2o(R | {"pmeseta_x10": 250, "peep_x10": 50}) == 20.0
    assert driving_pressure_cmh2o(R | {"pmeseta_x10": None}) is None


def test_volumen_minuto() -> None:
    # 390 mL · 20 rpm = 7,8 L/min
    assert volumen_minuto_lmin(R) == pytest.approx(7.8)
    assert volumen_minuto_lmin(R | {"vte_ml": None}) is None
    assert volumen_minuto_lmin(R | {"fr_x10": None}) is None


def test_consumo_o2() -> None:
    # (400 + 1,5·20)·20·(1 − 0,21)/0,79 = 8600 mL/min
    r = R | {"vti_ml": 400, "ppico_x10": 250, "peep_x10": 50, "fio2_pct": 100}
    assert consumo_o2_lmin(r) == pytest.approx(8.6)
    assert consumo_o2_lmin(R | {"fio2_pct": 21}) == pytest.approx(0)
    assert consumo_o2_lmin(R | {"vti_ml": None}) is None
