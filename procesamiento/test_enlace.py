import json
import socket
import subprocess
import threading
import time

import pytest

from arduino_falso import CORRIDA, Control, Corrida, cuerpo, leer_corrida, servir, tramas_de_corrida
from enlace import ACEPTADO, DESCONOCIDO, NO_ENVIADO, RECHAZADO, Apagado, Cambios, Resultado, tramas
from parametros import PARAMETROS
from uart3 import (
    ALIMENTACION_LIBERADA,
    APAGADO_SOLICITADO,
    DE_LA_RPI,
    ESPERA_FIN,
    Decodificador,
    armar_cambio,
    armar_d,
    armar_estado,
    armar_latido,
)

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
    cambios: Cambios | None = None,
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
        enlace = tramas(f"socket://127.0.0.1:{servidor.getsockname()[1]}", cambios=cambios)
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


# ---------------------------------------------------------------- cambios de parámetros (C -> K/N)
PEDIDOS = {**{c: v for c, v in ESPERADAS[0][1].items() if c != "tick"}, "vt_ml": 410}


def estado(tipo: str, id_: int, **parametros: int) -> dict[str, object]:
    """Un S, K o N como lo entrega el decodificador."""
    base = {c: v for c, v in ESPERADAS[0][1].items() if c != "tick"}
    return Decodificador().alimentar(armar_estado(tipo, id_, 0, {**base, **parametros}, 0, 0))[0][1]


class Reloj:
    def __init__(self) -> None:
        self.ahora = 0.0

    def __call__(self) -> float:
        return self.ahora


def con_reloj() -> tuple[Cambios, list[Resultado], Reloj]:
    resultados: list[Resultado] = []
    reloj = Reloj()
    return Cambios(resultados.append, reloj), resultados, reloj


def con_latidos() -> tuple[Cambios, list[Resultado], Reloj]:
    """Ya contestó 3 S seguidos (ids 1 a 3, cada 500 ms): el control acepta una C con el próximo."""
    cambios, resultados, reloj = con_reloj()
    for id_ in (1, 2, 3):
        reloj.ahora = (id_ - 1) * 0.5
        assert cambios.al_recibir_s(estado("S", id_)) is None
    return cambios, resultados, reloj


def test_el_cambio_sale_contra_el_s_que_acaba_de_llegar_y_la_k_lo_confirma() -> None:
    cambios, resultados, _ = con_latidos()
    cambios.pedir(PEDIDOS)
    s = estado("S", 4)
    assert cambios.al_recibir_s(s) == armar_cambio(s, PEDIDOS)
    cambios.al_recibir_respuesta("K", estado("K", 4, vt_ml=410))
    assert resultados == [Resultado(ACEPTADO, PEDIDOS, PEDIDOS)]
    assert cambios.al_recibir_s(estado("S", 5)) is None  # terminada: no se reenvía


def test_no_manda_la_c_hasta_haber_contestado_tres_s_seguidos() -> None:
    """El control rechaza (N) una C si antes no recibió 3 latidos válidos, cada uno a menos de 750 ms del anterior."""
    cambios, _, reloj = con_reloj()
    cambios.pedir(PEDIDOS)
    assert cambios.al_recibir_s(estado("S", 1)) is None
    reloj.ahora = 0.5
    assert cambios.al_recibir_s(estado("S", 2)) is None
    reloj.ahora = 1.0
    s = estado("S", 3)
    assert cambios.al_recibir_s(s) == armar_cambio(s, PEDIDOS)  # su B sale antes que la C: es el tercero


def test_si_los_s_se_cortan_vuelve_a_contar_los_latidos() -> None:
    cambios, _, reloj = con_latidos()
    reloj.ahora = 1.8  # 800 ms sin S: el control vuelve a contar desde cero
    cambios.pedir(PEDIDOS)
    assert cambios.al_recibir_s(estado("S", 4)) is None
    reloj.ahora = 2.3
    assert cambios.al_recibir_s(estado("S", 5)) is None
    reloj.ahora = 2.8
    s = estado("S", 6)
    assert cambios.al_recibir_s(s) == armar_cambio(s, PEDIDOS)


def test_n_es_rechazo_y_trae_los_parametros_que_siguen_aplicados() -> None:
    cambios, resultados, _ = con_latidos()
    cambios.pedir(PEDIDOS)
    cambios.al_recibir_s(estado("S", 4))
    cambios.al_recibir_respuesta("N", estado("N", 4))
    assert resultados == [Resultado(RECHAZADO, PEDIDOS, {**PEDIDOS, "vt_ml": 400})]


def test_una_k_con_otros_valores_no_cuenta_como_aceptado() -> None:
    cambios, resultados, _ = con_latidos()
    cambios.pedir(PEDIDOS)
    cambios.al_recibir_s(estado("S", 4))
    cambios.al_recibir_respuesta("K", estado("K", 4, vt_ml=420))
    assert [r.estado for r in resultados] == [DESCONOCIDO]


def test_una_respuesta_a_otra_orden_no_la_resuelve() -> None:
    cambios, resultados, _ = con_latidos()
    cambios.pedir(PEDIDOS)
    cambios.al_recibir_s(estado("S", 4))
    cambios.al_recibir_respuesta("K", estado("K", 3, vt_ml=410))
    assert resultados == []


def test_sin_respuesta_reenvia_la_misma_c_y_a_los_3_s_es_desconocido() -> None:
    """La misma C (mismo id y CRC del S original): el control no la vuelve a aplicar, solo contesta."""
    cambios, resultados, reloj = con_latidos()
    cambios.pedir(PEDIDOS)  # en t = 1,0 s
    primera = cambios.al_recibir_s(estado("S", 4))
    reloj.ahora = 1.5
    assert cambios.al_recibir_s(estado("S", 5)) == primera
    reloj.ahora = 3.99
    cambios.vencer()
    assert resultados == []
    reloj.ahora = 4.0
    cambios.vencer()
    assert resultados == [Resultado(DESCONOCIDO, PEDIDOS, None, reenviada=True)]
    assert cambios.al_recibir_s(estado("S", 9)) is None


def test_si_no_llega_ningun_s_en_3_s_el_cambio_no_se_mando() -> None:
    cambios, resultados, reloj = con_reloj()
    cambios.pedir(PEDIDOS)
    reloj.ahora = 3.0
    cambios.vencer()
    assert resultados == [Resultado(NO_ENVIADO, PEDIDOS, None)]


def test_si_no_se_juntan_tres_latidos_en_3_s_el_cambio_no_se_mando() -> None:
    cambios, resultados, reloj = con_reloj()
    cambios.pedir(PEDIDOS)
    for i in range(4):  # S cada 1 s: el control nunca junta 3 latidos seguidos
        reloj.ahora = float(i)
        assert cambios.al_recibir_s(estado("S", i + 1)) is None
    assert resultados == [Resultado(NO_ENVIADO, PEDIDOS, None)]


def test_de_a_una_orden_y_cada_una_contra_su_propio_s() -> None:
    cambios, resultados, _ = con_latidos()
    cambios.pedir(PEDIDOS)
    cambios.pedir({**PEDIDOS, "vt_ml": 420})
    cambios.al_recibir_s(estado("S", 4))
    cambios.al_recibir_respuesta("K", estado("K", 4, vt_ml=410))
    assert [r.estado for r in resultados] == [ACEPTADO]
    s = estado("S", 5)
    assert cambios.al_recibir_s(s) == armar_cambio(s, {**PEDIDOS, "vt_ml": 420})


def test_con_el_puerto_abierto_pero_sin_s_el_cambio_vence_igual() -> None:
    """Si el control se cuelga sin cortar el enlace, la pantalla no puede quedar esperando para siempre."""
    cambios, resultados, reloj = con_reloj()
    parar = threading.Event()
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        url = f"socket://127.0.0.1:{servidor.getsockname()[1]}"
        hilo = threading.Thread(target=lambda: list(tramas(url, parar=parar, cambios=cambios)), daemon=True)
        hilo.start()
        conexion, _ = servidor.accept()  # conectado, pero el control no manda nada
        cambios.pedir(PEDIDOS)
        reloj.ahora = 3.0
        for _ in range(100):
            if resultados:
                break
            time.sleep(0.01)
        parar.set()
        hilo.join(timeout=1)
        conexion.close()
    assert resultados == [Resultado(NO_ENVIADO, PEDIDOS, None)]


def corrida_larga(segundos: float) -> Corrida:
    p, t = ESPERADAS[0], ESPERADAS[1][1]
    return [(0, *p), *((k, "T", {**t, "tick": k}) for k in range(4, int(segundos * 100), 4))]


def test_con_el_arduino_falso_el_cambio_se_aplica_y_vuelve_en_el_s_y_en_la_p() -> None:
    resultados: list[Resultado] = []
    cambios = Cambios(resultados.append)
    cambios.pedir(PEDIDOS)  # apenas conecta: sale con el tercer S, después de 3 latidos
    recibidas = por_el_puerto(corrida_larga(1.8), 45, velocidad=1, cambios=cambios)
    assert resultados == [Resultado(ACEPTADO, PEDIDOS, PEDIDOS)]
    ultimo_s = [c for _, (tipo, c) in recibidas if tipo == "S"][-1]
    assert ultimo_s["vt_ml"] == 410 and ultimo_s["revision"] == 1
    assert [c["vt_ml"] for _, (tipo, c) in recibidas if tipo == "P"] == [400, 410]


def test_con_el_arduino_falso_un_valor_invalido_vuelve_rechazado() -> None:
    resultados: list[Resultado] = []
    cambios = Cambios(resultados.append)
    cambios.pedir({**PEDIDOS, "fr_x10": 65})  # fuera de paso: la pantalla no lo deja elegir, pero el control decide
    por_el_puerto(corrida_larga(1.3), 30, velocidad=1, cambios=cambios)
    assert [(r.estado, r.aplicados["fr_x10"]) for r in resultados] == [(RECHAZADO, 200)]


def test_el_arduino_falso_contesta_las_c_como_el_firmware() -> None:
    """enlace_procesamiento.cpp: pide 3 latidos seguidos, solo acepta contra el último S y no reaplica una C repetida."""
    control = Control()
    control.ver(*ESPERADAS[0])

    def s(latido_en: float) -> dict[str, object]:
        snapshot = Decodificador().alimentar(control.snapshot())[0][1]
        control.latido(Decodificador(largos=DE_LA_RPI).alimentar(armar_latido("B", snapshot))[0][1], latido_en)
        return snapshot

    def ordenar(snapshot: dict[str, object], **cambios: int) -> bytes:
        c = Decodificador(largos=DE_LA_RPI).alimentar(armar_cambio(snapshot, {**PEDIDOS, **cambios}))[0][1]
        return control.ordenar(c)[2:3]

    s1, s2 = s(0.0), s(0.5)
    assert ordenar(s2) == b"N"  # 2 latidos: todavía no
    s3 = s(1.0)
    assert ordenar(s1) == b"N" and control.revision == 0  # contra un S que ya no es el último
    assert ordenar(s3) == b"K" and control.revision == 1
    assert ordenar(s3) == b"K" and control.revision == 1  # repetida: contesta igual, no reaplica
    assert ordenar(s3, vt_ml=420) == b"N"  # mismo S, otros valores: no es la misma orden
    s4 = s(2.0)  # 1 s sin latidos: el control vuelve a contar desde cero
    assert ordenar(s4, vt_ml=430) == b"N" and control.parametros["vt_ml"] == 410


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


# ---------------------------------------------------------------- apagado (F y Q)
def con_equipo(id_: int, equipo: int) -> dict[str, object]:
    base = {c: v for c, v in ESPERADAS[0][1].items() if c != "tick"}
    return Decodificador().alimentar(armar_estado("S", id_, 0, base, 0, equipo))[0][1]


def test_la_f_sale_solo_si_el_operador_la_confirmo_y_el_control_espera_el_fin() -> None:
    apagado = Apagado()
    s = con_equipo(1, APAGADO_SOLICITADO | ESPERA_FIN)
    assert apagado.al_recibir_s(s) == b""  # el control la espera, pero el operador no confirmó
    apagado.pedir_fin()
    assert apagado.al_recibir_s(s) == armar_latido("F", s)
    s = con_equipo(2, APAGADO_SOLICITADO | ESPERA_FIN)
    assert apagado.al_recibir_s(s) == armar_latido("F", s)  # se repite con cada S hasta que el control la toma
    assert apagado.al_recibir_s(con_equipo(3, APAGADO_SOLICITADO)) == b""  # ya no espera el fin


def test_la_q_sale_solo_con_el_apagado_pedido_y_sin_fin_pendiente() -> None:
    apagado = Apagado()
    apagado.pedir_apagado()
    assert apagado.al_recibir_s(con_equipo(2, APAGADO_SOLICITADO | ESPERA_FIN)) == b""  # falta el fin
    s = con_equipo(3, APAGADO_SOLICITADO)
    assert apagado.al_recibir_s(s) == armar_latido("Q", s)


def test_si_cierran_el_interruptor_el_apagado_se_cancela() -> None:
    apagado = Apagado()
    apagado.pedir_fin()
    apagado.pedir_apagado()
    apagado.al_recibir_s(con_equipo(1, 0))  # el S sin el bit 3: se cerró el interruptor
    assert apagado.al_recibir_s(con_equipo(2, APAGADO_SOLICITADO | ESPERA_FIN)) == b""
    assert apagado.al_recibir_s(con_equipo(3, APAGADO_SOLICITADO)) == b""


def test_con_el_arduino_falso_el_apagado_termina_con_f_q_y_el_corte() -> None:
    """Abren el interruptor ventilando: el operador confirma el fin (F), la RPi cierra el log (Q) y el Uno corta."""
    apagado = Apagado()
    de_la_rpi: list[tuple[str, dict[str, object]]] = []
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        falso = threading.Thread(
            target=servir,
            args=(corrida_larga(4.0), servidor, 1),
            kwargs={"de_la_rpi": de_la_rpi, "interruptor_en": 0.6, "ventilando": True},
            daemon=True,
        )
        falso.start()
        recibidas: list[tuple[str, dict[str, object]]] = []
        url = f"socket://127.0.0.1:{servidor.getsockname()[1]}"

        def como_la_pantalla() -> None:
            """Pide la F o la Q recién cuando el S muestra el apagado, como hace la interfaz."""
            for tipo, campos in tramas(url, apagado=apagado):
                recibidas.append((tipo, campos))
                if tipo == "S" and int(campos["equipo"]) & ESPERA_FIN:
                    apagado.pedir_fin()
                elif tipo == "S" and int(campos["equipo"]) & APAGADO_SOLICITADO:
                    apagado.pedir_apagado()

        lector = threading.Thread(target=como_la_pantalla, daemon=True)
        lector.start()
        lector.join(timeout=5)  # termina solo cuando el Uno corta la alimentación y se cierra el enlace
        assert not lector.is_alive(), "el Arduino falso no cortó la alimentación en 5 s"
        falso.join(timeout=5)
    assert not falso.is_alive()
    ordenes = [tipo for tipo, _ in de_la_rpi if tipo in "FQ"]
    assert ordenes[0] == "F" and "Q" in ordenes and ordenes.index("Q") > ordenes.index("F")
    equipos = [c["equipo"] for tipo, c in recibidas if tipo == "S"]
    assert APAGADO_SOLICITADO | ESPERA_FIN in equipos and equipos[-1] & ALIMENTACION_LIBERADA


def test_una_n_a_una_c_reenviada_avisa_que_pudo_llegar_tarde() -> None:
    """Si la primera C se perdió, la reenviada ya no es vigente y el control contesta N sin mirar los valores."""
    cambios, resultados, reloj = con_latidos()
    cambios.pedir(PEDIDOS)
    cambios.al_recibir_s(estado("S", 4))
    reloj.ahora = 1.5
    cambios.al_recibir_s(estado("S", 5))  # sin respuesta: se reenvía la misma C
    cambios.al_recibir_respuesta("N", estado("N", 4))
    assert [(r.estado, r.reenviada) for r in resultados] == [(RECHAZADO, True)]


def test_una_n_a_la_primera_c_es_un_rechazo_comun() -> None:
    cambios, resultados, _ = con_latidos()
    cambios.pedir(PEDIDOS)
    cambios.al_recibir_s(estado("S", 4))
    cambios.al_recibir_respuesta("N", estado("N", 4))
    assert [(r.estado, r.reenviada) for r in resultados] == [(RECHAZADO, False)]
