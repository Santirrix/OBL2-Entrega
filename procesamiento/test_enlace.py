import json
import socket
import subprocess
import threading
import time

import pytest

from arduino_falso import CORRIDA, Control, Corrida, cuerpo, leer_corrida, servir, tramas_de_corrida
from enlace import tramas
from parametros import PARAMETROS
from uart3 import Decodificador, armar_d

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
    {"tipo": "rx", "k": 1, "trama": "H", "campos": {"proto": 1, "grupo": "G", "fw": "0.9"}},  # va solo por USB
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
ESPERADAS = [(r["trama"], r["campos"]) for r in REGISTROS if r["tipo"] == "rx" and r["trama"] in "PTR"]


def test_por_la_uart_solo_van_las_tramas_que_el_firmware_le_manda_a_la_rpi() -> None:
    """Como transmitirDatosProcesamiento() del firmware: T, R, L, E y P. Ni las A del banco ni la H."""
    assert [(k, tipo) for k, tipo, _ in tramas_de_corrida(LINEAS)] == [(0, "P"), (1, "T"), (5, "R")]


def por_el_puerto(
    corrida: Corrida,
    n: int,
    velocidad: float = 100,
    repetir: bool = False,
    de_la_rpi: list[tuple[str, dict[str, object]]] | None = None,
) -> list[tuple[float, tuple[str, dict[str, object]]]]:
    """Arduino falso -> socket -> enlace.tramas, como lo usará la interfaz.

    Devuelve (instante, trama) de todo lo que llegó hasta completar n tramas que no son S.
    Falla en 5 s en vez de colgarse si no llegan.
    """
    recibidas: list[tuple[float, tuple[str, dict[str, object]]]] = []

    def leer() -> None:
        for trama in enlace:
            recibidas.append((time.monotonic(), trama))
            if sum(t[0] != "S" for _, t in recibidas) == n:
                return

    with socket.create_server(("127.0.0.1", 0)) as servidor:
        falso = threading.Thread(
            target=servir, args=(corrida, servidor, velocidad, repetir), kwargs={"de_la_rpi": de_la_rpi}, daemon=True
        )
        falso.start()
        enlace = tramas(f"socket://127.0.0.1:{servidor.getsockname()[1]}")
        lector = threading.Thread(target=leer, daemon=True)
        lector.start()
        lector.join(timeout=5)
        assert not lector.is_alive(), f"llegaron {len(recibidas)} tramas en 5 s"
        time.sleep(0.1)  # que el Arduino falso alcance a leer el último latido
        enlace.close()  # la interfaz se desconecta; el Arduino falso termina
        falso.join(timeout=5)
    assert not falso.is_alive()
    return recibidas


def sin_s(recibidas: list[tuple[float, tuple[str, dict[str, object]]]]) -> list[tuple[str, dict[str, object]]]:
    return [t for _, t in recibidas if t[0] != "S"]


def test_interfaz_recibe_lo_mismo_por_el_puerto() -> None:
    recibidas = por_el_puerto(tramas_de_corrida(LINEAS), len(ESPERADAS))
    assert sin_s(recibidas) == ESPERADAS
    assert [t for _, (t, _) in recibidas] == ["P", "S", "T", "R"]  # el primer S sale apenas se conocen los parámetros


def test_el_s_trae_los_parametros_aplicados_y_las_alarmas_activas() -> None:
    s = next(c for _, (tipo, c) in por_el_puerto(tramas_de_corrida(LINEAS), 2) if tipo == "S")
    assert {campo: s[campo] for campo in PARAMETROS} == {campo: ESPERADAS[0][1][campo] for campo in PARAMETROS}
    assert s["alarmas"] == 0


def test_el_s_del_arduino_falso_lleva_las_alarmas_que_estan_activas() -> None:
    control = Control()
    control.ver(*ESPERADAS[0])
    peep_baja = {"tick": 9, "codigo": "PEEP_BAJA", "prioridad": "A", "estado": 1, "valor": 30, "limite": 50}
    control.ver("L", peep_baja)
    assert Decodificador().alimentar(control.snapshot())[0][1]["alarmas"] == 0b100  # bit 2: PEEP_BAJA
    control.ver("L", {**peep_baja, "estado": 0})
    assert Decodificador().alimentar(control.snapshot())[0][1]["alarmas"] == 0


def test_contesta_cada_s_con_un_latido_que_lo_identifica() -> None:
    """Si al control le faltan latidos por 1,5 s, da COM_FALLA y no acepta cambios de parámetros."""
    t = ESPERADAS[1][1]
    corrida = [(0, *ESPERADAS[0]), *((k, "T", {**t, "tick": k}) for k in range(4, 124, 4))]  # 1,2 s: S en 0, 50 y 100
    de_la_rpi: list[tuple[str, dict[str, object]]] = []
    recibidas = por_el_puerto(corrida, len(corrida), velocidad=10, de_la_rpi=de_la_rpi)
    snapshots = [c for _, (tipo, c) in recibidas if tipo == "S"]
    assert len(snapshots) == 3
    assert de_la_rpi == [("B", {"id": s["id"], "crc_s": s["crc"]}) for s in snapshots]


def test_en_bucle_vuelve_a_empezar_la_corrida() -> None:
    recibidas = por_el_puerto(tramas_de_corrida(LINEAS), 2 * len(ESPERADAS), repetir=True)
    assert sin_s(recibidas) == ESPERADAS * 2


def test_trama_danada_se_descarta_y_el_enlace_sigue() -> None:
    buena = armar_d("T,0,-1,3,0,E")
    mala = bytearray(buena)
    mala[-1] ^= 1  # CRC equivocado
    descartadas: list[tuple[str, str]] = []
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        url = f"socket://127.0.0.1:{servidor.getsockname()[1]}"
        enlace = tramas(url, al_descartar=lambda datos, motivo: descartadas.append((datos, motivo)))
        primera: list[tuple[str, dict[str, object]]] = []
        lector = threading.Thread(target=lambda: primera.append(next(enlace)), daemon=True)
        lector.start()
        conexion, _ = servidor.accept()
        time.sleep(0.2)  # pyserial vacía el buffer al abrir socket://: lo que llega antes se pierde
        conexion.sendall(bytes(mala) + buena)
        lector.join(timeout=5)
        assert not lector.is_alive(), "no llegó la trama buena en 5 s"
        enlace.close()
        conexion.close()
    assert primera == [("T", {"tick": 0, "paw_x10": -1, "flujo_x10": 3, "vol_ml": 0, "fase": "E"})]
    assert [m for _, m in descartadas] == [f"{len(mala)} bytes descartados: CRC incorrecto"]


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
    p = ESPERADAS[0]
    recibidas = por_el_puerto([(0, *p), (50, *p)], 2, velocidad=1)  # 50 ticks = 0,5 s
    (t0, _), (t1, _) = [r for r in recibidas if r[1][0] == "P"]
    assert 0.4 < t1 - t0 < 1.0


def test_corrida_real_de_agustina_completa_es_valida() -> None:
    """Toda la corrida pasa por UART3 (cuerpos de 63 bytes como máximo) y vuelve igual."""
    try:
        lineas = leer_corrida(CORRIDA)
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("sin acceso a la rama firmware/fase4-control (hacer git fetch)")
    corrida = tramas_de_corrida(lineas)
    descartadas: list[tuple[str, str]] = []
    d = Decodificador(lambda datos, motivo: descartadas.append((datos, motivo)))
    vueltas = d.alimentar(b"".join(armar_d(cuerpo(tipo, campos)) for _, tipo, campos in corrida))
    assert descartadas == [] and vueltas == [(tipo, campos) for _, tipo, campos in corrida]
    assert len(corrida) > 1000 and {"P", "T", "R"} <= {tipo for _, tipo, _ in corrida}
