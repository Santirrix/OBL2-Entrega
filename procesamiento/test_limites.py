from limites import reglas
from uart3 import ALARMAS

APLICADOS = {"vt_ml": 400, "fr_x10": 200, "ie_x10": 20, "peep_x10": 150, "plim_x10": 350, "fio2_pct": 60}


def test_una_regla_por_alarma_del_contrato() -> None:
    assert list(reglas(APLICADOS)) == list(ALARMAS)
    assert list(reglas({})) == list(ALARMAS)  # sin S todavía: las reglas sin números


def test_los_numeros_salen_de_los_parametros_aplicados() -> None:
    r = reglas(APLICADOS)
    assert "35 cmH2O" in r["PAW_ALTA"]
    # La misma referencia que usa el firmware: PEEP 15 -> L PAW_BAJA con límite 120 (12 cmH2O).
    assert "12 cmH2O (PEEP − 3)" in r["PAW_BAJA"] and "18 cmH2O (PEEP + 3)" in r["PAW_BAJA"]
    assert "12 cmH2O" in r["PEEP_BAJA"]
    assert "480 mL" in r["VT_ALTO"] and "440 mL" in r["VT_ALTO"]  # 120 % y 110 % del Vt
    assert "320 mL" in r["VT_BAJO"] and "360 mL" in r["VT_BAJO"]  # 80 % y 90 %
    assert "> 65 %" in r["FIO2_ALTA"] and "< 55 %" in r["FIO2_BAJA"]
    assert "50 mL" in r["APNEA"] and "1,5 s" in r["COM_FALLA"]


def test_peep_con_decimales_usa_coma() -> None:
    assert "2,5 cmH2O (PEEP − 3)" in reglas({**APLICADOS, "peep_x10": 55})["PAW_BAJA"]


def test_sin_parametros_quedan_las_reglas() -> None:
    r = reglas({})
    assert "PEEP − 3" in r["PAW_BAJA"] and "120 % del Vt" in r["VT_ALTO"] and "ajustada + 5" in r["FIO2_ALTA"]
