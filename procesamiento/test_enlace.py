import itertools
import json
import socket
import subprocess
import threading
import time

import pytest

from arduino_falso import CORRIDA, leer_corrida, servir, tramas_de_corrida
from enlace import tramas
from protocolo import parsear

# Registros con la forma de los JSONL del banco.
REGISTROS = [
    {
        "tipo": "rx",
        "k": 0,
        "trama": "P",
        "campos": {
            "tick": 0,
            "vt_ml": 400,
            "fr_x10": 200,
            "ie_x10": 20,
            "peep_x10": 150,
            "plim_x10": 350,
            "fio2_pct": 100,
        },
    },
    {"tipo": "tx", "k": 1, "trama": "S", "campos": {}},  # lo que mandó el banco: no es del control
    {
        "tipo": "rx",
        "k": 1,
        "trama": "A",
        "campos": {"tick": 0, "vo2": 0, "vaire": 0, "vinsp": 0, "piloto": 0, "buzzer": 0},
    },
    {
        "tipo": "rx",
        "k": 1,
        "trama": "T",
        "campos": {"tick": 0, "paw_x10": -1, "flujo_x10": 3, "vol_ml": 0, "fase": "E"},
    },
    {
        "tipo": "rx",
        "k": 5,
        "trama": "R",
        "campos": {
            "tick": 4,
            "ppico_x10": 148,
            "pmeseta_x10": None,
            "peep_x10": 78,
            "vti_ml": 397,
            "vte_ml": None,
            "fr_x10": 200,
            "fio2_pct": 24,
        },
    },
]
LINEAS = [json.dumps(r) for r in REGISTROS]
ESPERADAS = [(r["trama"], r["campos"]) for r in REGISTROS if r["tipo"] == "rx" and r["trama"] != "A"]


def test_solo_manda_lo_del_control_y_no_las_a() -> None:
    assert [parsear(b.decode())[0] for _, b in tramas_de_corrida(LINEAS)] == ["P", "T", "R"]
    assert [k for k, _ in tramas_de_corrida(LINEAS)] == [0, 1, 5]


def por_el_puerto(
    falsas: list[tuple[int, bytes]],
    n: int,
    velocidad: float = 100,
    descartadas: list[tuple[str, str]] | None = None,
    repetir: bool = False,
) -> list[tuple[float, object]]:
    """Arduino falso -> socket -> enlace.tramas, como lo usará la interfaz. (instante, trama) de las n primeras.

    Falla en 5 s en vez de colgarse si no llegan las n tramas.
    """
    recibidas: list[tuple[float, object]] = []
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        falso = threading.Thread(target=servir, args=(falsas, servidor, velocidad, repetir), daemon=True)
        falso.start()
        al_descartar = (lambda linea, motivo: descartadas.append((linea, motivo))) if descartadas is not None else None
        enlace = tramas(f"socket://127.0.0.1:{servidor.getsockname()[1]}", al_descartar=al_descartar)
        lector = threading.Thread(
            target=lambda: recibidas.extend((time.monotonic(), t) for t in itertools.islice(enlace, n)), daemon=True
        )
        lector.start()
        lector.join(timeout=5)
        assert not lector.is_alive(), f"llegaron {len(recibidas)} de {n} tramas en 5 s"
        enlace.close()  # la interfaz se desconecta; el Arduino falso termina
        falso.join(timeout=5)
    assert not falso.is_alive()
    return recibidas


def test_interfaz_recibe_lo_mismo_por_el_puerto() -> None:
    assert [t for _, t in por_el_puerto(tramas_de_corrida(LINEAS), len(ESPERADAS))] == ESPERADAS


def test_en_bucle_vuelve_a_empezar_la_corrida() -> None:
    recibidas = por_el_puerto(tramas_de_corrida(LINEAS), 2 * len(ESPERADAS), repetir=True)
    assert [t for _, t in recibidas] == ESPERADAS * 2


def test_trama_danada_se_descarta_y_el_enlace_sigue() -> None:
    buenas = tramas_de_corrida(LINEAS)
    falsas = [buenas[0], (1, b"$T,0,-1,3,0,E*00\n"), *buenas[1:]]  # la del medio con checksum mal
    descartadas: list[tuple[str, str]] = []
    assert [t for _, t in por_el_puerto(falsas, len(ESPERADAS), descartadas=descartadas)] == ESPERADAS
    assert [linea for linea, _ in descartadas] == ["$T,0,-1,3,0,E*00"]
    assert "checksum" in descartadas[0][1]


def test_se_detiene_al_pedirlo_aunque_no_lleguen_tramas() -> None:
    parar = threading.Event()
    with socket.create_server(("127.0.0.1", 0)) as servidor:  # conecta, pero el control no manda nada
        url = f"socket://127.0.0.1:{servidor.getsockname()[1]}"
        lector = threading.Thread(target=lambda: list(tramas(url, parar=parar)), daemon=True)
        lector.start()
        time.sleep(0.6)  # más que los ~0,3 s que tarda en cerrarse el socket si el iterador terminara solo
        assert lector.is_alive()  # sigue leyendo aunque no llegue nada
        parar.set()
        lector.join(timeout=1)
        assert not lector.is_alive()


def test_respeta_el_ritmo_de_los_ticks() -> None:
    p = tramas_de_corrida(LINEAS)[0][1]
    (t0, _), (t1, _) = por_el_puerto([(0, p), (50, p)], 2, velocidad=1)  # 50 ticks = 0,5 s
    assert 0.4 < t1 - t0 < 1.0


def test_corrida_real_de_agustina_completa_es_valida() -> None:
    try:
        lineas = leer_corrida(CORRIDA)
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("sin acceso a la rama firmware/fase4-control (hacer git fetch)")
    corrida = tramas_de_corrida(lineas)
    tipos = {parsear(b.decode())[0] for _, b in corrida}  # parsear lanza si alguna trama queda inválida
    assert len(corrida) > 1000 and {"P", "T", "R"} <= tipos
