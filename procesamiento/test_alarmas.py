from alarmas import PRIORIDAD_DEL_CONTROL, S_PARA_CORREGIR, SILENCIO_S, Alarmas
from parametros import AVISO_PLIM, aviso_plim
from protocolo import armar, parsear
from uart3 import ALARMAS


def l_(tick: int, codigo: str, prioridad: str, estado: int) -> dict[str, object]:
    """Trama L armada y parseada como llegaría del control."""
    return parsear(armar("L", tick, codigo, prioridad, estado, None, None).decode())[1]


def test_activa_silencia_y_resuelve() -> None:
    a = Alarmas()
    a.procesar(l_(100, "PAW_BAJA", "A", 1))
    assert a.activas() == {"PAW_BAJA"}
    a.procesar(l_(150, "PAW_BAJA", "A", 2))  # silenciada: sigue vigente
    assert a.activas() == {"PAW_BAJA"} and a.vigentes["PAW_BAJA"]["estado"] == 2
    a.procesar(l_(300, "PAW_BAJA", "A", 0))
    assert a.activas() == set()


def test_resolver_una_que_no_estaba_no_falla() -> None:
    a = Alarmas()
    a.procesar(l_(10, "APNEA", "M", 0))
    assert a.activas() == set()


def test_orden_por_prioridad_y_antiguedad() -> None:
    a = Alarmas()
    for tick, codigo, prioridad in [
        (50, "VT_BAJO", "B"),
        (40, "FIO2_BAJA", "M"),
        (90, "PAW_ALTA", "A"),
        (20, "GAS_FALLA", "M"),
    ]:
        a.procesar(l_(tick, codigo, prioridad, 1))
    assert [x["codigo"] for x in a.por_prioridad()] == ["PAW_ALTA", "GAS_FALLA", "FIO2_BAJA", "VT_BAJO"]


def test_guarda_el_tick_exacto_de_la_trama() -> None:
    a = Alarmas()
    a.procesar(l_(12345, "PAW_ALTA", "A", 1))
    assert a.vigentes["PAW_ALTA"]["tick"] == 12345


def test_aviso_plim_con_paw_alta_silenciada() -> None:
    a = Alarmas()
    a.procesar(l_(1, "PAW_ALTA", "A", 1))
    a.procesar(l_(2, "PAW_ALTA", "A", 2))
    assert aviso_plim(a.activas()) == AVISO_PLIM


# ---------------------------------------------------------------- recuperación desde la máscara del S
def mascara(*codigos: str) -> int:
    return sum(1 << ALARMAS.index(c) for c in codigos)


def test_una_alarma_activa_que_no_llego_por_l_se_recupera_del_s() -> None:
    """La RPi se conectó con la alarma ya activa: su L salió antes y se perdió."""
    a = Alarmas()
    for _ in range(S_PARA_CORREGIR - 1):
        assert a.con_mascara(mascara("GAS_FALLA")) == []
    assert a.activas() == set()  # todavía no: puede ser una L que está por llegar
    assert a.con_mascara(mascara("GAS_FALLA")) == [("GAS_FALLA", "activa")]
    gas = a.vigentes["GAS_FALLA"]
    assert gas["prioridad"] == "A" and gas["tick"] is None and gas["sin_historial"]


def test_la_prioridad_de_una_recuperada_es_la_que_usa_el_firmware() -> None:
    """enviarAlarma() de protocolo_sesion.cpp: media para PEEP_BAJA, VT_BAJO y FIO2_ALTA; alta para las demás."""
    assert {c for c, p in PRIORIDAD_DEL_CONTROL.items() if p == "M"} == {"PEEP_BAJA", "VT_BAJO", "FIO2_ALTA"}
    assert set(PRIORIDAD_DEL_CONTROL) == set(ALARMAS)


def test_si_la_l_llega_a_tiempo_no_se_corrige_nada() -> None:
    a = Alarmas()
    a.con_mascara(mascara("PEEP_BAJA"))  # el S salió antes que la L
    a.procesar(l_(40, "PEEP_BAJA", "M", 1))
    assert [a.con_mascara(mascara("PEEP_BAJA")) for _ in range(S_PARA_CORREGIR)] == [[]] * S_PARA_CORREGIR
    assert a.vigentes["PEEP_BAJA"]["tick"] == 40


def test_una_alarma_que_se_resolvio_sin_que_llegue_su_l_se_saca() -> None:
    a = Alarmas()
    a.procesar(l_(10, "APNEA", "A", 1))
    for _ in range(S_PARA_CORREGIR - 1):
        a.con_mascara(0)
    assert a.activas() == {"APNEA"}
    assert a.con_mascara(0) == [("APNEA", "resuelta")]
    assert a.activas() == set()


def test_la_com_falla_del_arranque_no_aparece() -> None:
    """Al conectarse, el control resuelve COM_FALLA con el tercer latido: no hay que mostrarla."""
    a = Alarmas()
    for _ in range(3):
        a.con_mascara(mascara("COM_FALLA"))
    assert a.con_mascara(0) == [] and a.activas() == set()


def test_una_recuperada_va_primera_dentro_de_su_prioridad() -> None:
    a = Alarmas()
    a.procesar(l_(50, "PAW_ALTA", "A", 1))
    for _ in range(S_PARA_CORREGIR):
        a.con_mascara(mascara("PAW_ALTA", "APNEA"))
    assert [x["codigo"] for x in a.por_prioridad()] == ["APNEA", "PAW_ALTA"]


def test_las_discrepancias_tienen_que_ser_seguidas() -> None:
    a = Alarmas()
    for _ in range(S_PARA_CORREGIR - 1):
        a.con_mascara(mascara("COM_FALLA"))
    a.con_mascara(0)  # vuelve a coincidir: la cuenta empieza de nuevo
    assert a.con_mascara(mascara("COM_FALLA")) == [] and a.activas() == set()


# ---------------------------------------------------------------- silencio local (parlante de la RPi)
def test_silenciar_calla_las_vigentes_por_2_minutos() -> None:
    a = Alarmas()
    a.procesar(l_(1, "PAW_ALTA", "A", 1))
    assert a.silenciar(100.0) == ["PAW_ALTA"]
    assert a.silenciada("PAW_ALTA", 100.0 + SILENCIO_S - 0.1)
    assert not a.silenciada("PAW_ALTA", 100.0 + SILENCIO_S)


def test_una_alarma_nueva_o_una_que_vuelve_no_queda_silenciada() -> None:
    a = Alarmas()
    a.procesar(l_(1, "PAW_ALTA", "A", 1))
    a.silenciar(0.0)
    a.procesar(l_(2, "APNEA", "A", 1))
    assert not a.silenciada("APNEA", 1.0)
    a.procesar(l_(3, "PAW_ALTA", "A", 0))
    a.procesar(l_(4, "PAW_ALTA", "A", 1))
    assert not a.silenciada("PAW_ALTA", 1.0)
