from alarmas import Alarmas
from parametros import AVISO_PLIM, aviso_plim
from protocolo import armar, parsear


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
