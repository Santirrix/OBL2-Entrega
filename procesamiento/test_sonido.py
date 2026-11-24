import time

import pytest

from alarmas import Alarmas
from protocolo import armar, parsear
from sonido import F0_HZ, PATRONES, Sonido, prioridad_sonora


def l_(codigo: str, prioridad: str, estado: int) -> dict[str, object]:
    return parsear(armar("L", 1, codigo, prioridad, estado, None, None).decode())[1]


def entre(x: float, minimo: float, maximo: float) -> bool:
    return minimo - 1e-9 <= x <= maximo + 1e-9


def test_alta_10_pulsos_en_rangos_de_la_norma() -> None:
    p = PATRONES["A"]
    td = [s for s, _ in p]
    pausas = [q for _, q in p]
    assert len(p) == 10 and all(entre(x, 0.075, 0.200) for x in td)
    assert all(entre(pausas[i], 0.050, 0.125) for i in (0, 1, 3, 5, 6, 8))  # dentro de cada grupo
    assert pausas[2] == pausas[7] == pytest.approx(2 * pausas[0] + td[0])  # entre el 3.º y el 4.º pulso
    assert entre(pausas[4], 0.35, 1.30)  # entre el 5.º y el 6.º
    assert entre(sum(s + q for s, q in p), 2.5, 15)  # de ráfaga a ráfaga


@pytest.mark.parametrize(("prioridad", "n", "cada_min", "cada_max"), [("M", 3, 2.5, 30), ("B", 2, 15, 1e9)])
def test_media_y_baja(prioridad: str, n: int, cada_min: float, cada_max: float) -> None:
    p = PATRONES[prioridad]
    assert len(p) == n
    assert all(entre(s, 0.125, 0.250) for s, _ in p) and all(entre(q, 0.125, 0.250) for _, q in p[:-1])
    assert entre(sum(s + q for s, q in p), cada_min, cada_max)


def test_frecuencia_y_armonicos() -> None:
    assert 150 <= F0_HZ <= 1000
    assert sum(300 <= k * F0_HZ <= 4000 for k in range(1, 20, 2)) >= 4  # onda cuadrada: armónicos impares


def test_suena_la_mas_alta_y_no_las_silenciadas() -> None:
    a = Alarmas()
    assert prioridad_sonora(a) is None
    a.procesar(l_("VT_BAJO", "B", 1))
    a.procesar(l_("GAS_FALLA", "M", 1))
    assert prioridad_sonora(a) == "M"
    a.procesar(l_("PAW_ALTA", "A", 2))  # alta pero silenciada
    assert prioridad_sonora(a) == "M"
    a.procesar(l_("PAW_BAJA", "A", 1))
    assert prioridad_sonora(a) == "A"


def test_reproductor_prende_y_corta_al_resolverse() -> None:
    eventos: list[tuple[float, bool]] = []

    def salida(encendido: bool) -> None:
        eventos.append((time.monotonic(), encendido))

    s = Sonido(salida)
    s.actualizar("A")
    time.sleep(0.05)
    assert eventos[-1][1] is True  # el primer pulso arranca enseguida
    time.sleep(0.4)
    assert [e for _, e in eventos].count(True) >= 2  # siguió con el patrón
    s.actualizar(None)
    time.sleep(0.05)
    assert eventos[-1][1] is False  # se apaga apenas se resuelve
    s.cerrar()
