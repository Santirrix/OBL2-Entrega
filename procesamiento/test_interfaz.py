import json
import math
import socket
import subprocess
import threading
import time
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, QTimer
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication, QComboBox, QMessageBox, QSpinBox, QWidget

from alarmas import S_PARA_CORREGIR, SILENCIO_S
import interfaz
from arduino_falso import CORRIDA, Banco, leer_corrida, servir, tramas_de_corrida
from enlace import ACEPTADO, DESCONOCIDO, NO_ENVIADO, RECHAZADO, Apagado, Resultado
from interfaz import ESTILO, DialogoPaciente, DialogoParametro, Lector, Ventana, texto_paciente
from protocolo import armar, parsear
from registro import Registro
from uart3 import ALARMAS, APAGADO_SOLICITADO, ESPERA_FIN, Decodificador, armar_estado, armar_latido

FUENTES = ("DejaVu Sans", "Verdana", "Arial")  # en este orden: la primera que esté instalada


class SonidoFalso:
    def __init__(self) -> None:
        self.prioridades: list[str | None] = []

    def actualizar(self, prioridad: str | None) -> None:
        self.prioridades.append(prioridad)

    def cerrar(self) -> None:
        pass


def trama(tipo: str, *campos: object) -> tuple[str, dict[str, object]]:
    return parsear(armar(tipo, *campos).decode())


P = trama("P", 0, 400, 200, 20, 150, 350, 100)
APLICADOS = {campo: valor for campo, valor in P[1].items() if campo != "tick"}


def snapshot(
    tipo: str = "S", id_: int = 1, alarmas: int = 0, equipo: int = 0, **parametros: int
) -> tuple[str, dict[str, object]]:
    """Un S (o K/N) tal como lo entrega el enlace, con los parámetros por defecto salvo los que se pasen."""
    datos = armar_estado(tipo, id_, 0, {**APLICADOS, **parametros}, alarmas, equipo)
    ((t, campos),) = Decodificador().alimentar(datos)
    return t, campos


R = trama("R", 364, 148, 79, 78, 397, 390, 200, 24)
T = trama("T", 360, 52, 310, 120, "I")


@pytest.fixture(scope="module")
def app() -> Iterator[QApplication]:
    a = QApplication.instance() or QApplication([])
    a.setStyle("Fusion")
    a.setStyleSheet(ESTILO)  # el mismo estilo que la interfaz real, para medir bien los tamaños
    # Una fuente real y conocida: el alias "Sans Serif" de offscreen cae en cualquier fuente instalada (en una PC
    # tomaba "AGA Arabesque" y la ventana medía 1183 px). DejaVu Sans es la de la RPi; Verdana tiene métricas parecidas.
    familias = set(QFontDatabase.families())
    a.setFont(QFont(next((f for f in FUENTES if f in familias), a.font().family())))
    yield a
    # Cada test pide destruir lo que creó (deleteLater) y acá se destruye, con Qt vivo. Si quedan para el final,
    # Python los destruye en cualquier orden, a veces después de la QApplication, y el proceso se cae al salir.
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def destruir(*widgets: QWidget) -> None:
    for w in widgets:
        w.close()
        w.deleteLater()


@pytest.fixture
def ventana(app: QApplication, tmp_path: Path) -> Iterator[Ventana]:
    v = Ventana(
        Registro(tmp_path, "test"), SonidoFalso(), "socket://prueba", enviar_cambio=lambda _: None, apagado=Apagado()
    )
    yield v
    destruir(v)


def log(v: Ventana) -> list[dict[str, object]]:
    return [json.loads(x) for x in v.registro.ruta.read_text(encoding="utf-8").splitlines()]


def test_arranca_sin_datos_y_sin_poder_cambiar_parametros(ventana: Ventana) -> None:
    assert "SIN DATOS" in ventana.estado_enlace.text()
    assert ventana.botones["vt_ml"].text() == "Vt\n—"
    assert not ventana.botones["vt_ml"].isEnabled()


def test_muestra_los_parametros_que_informa_el_control(ventana: Ventana) -> None:
    ventana.recibir(*P)
    ventana.recibir(*T)
    ventana._vigilar()
    assert "Recibiendo" in ventana.estado_enlace.text()
    assert ventana.botones["vt_ml"].text() == "Vt\n400 mL"
    assert ventana.botones["ie_x10"].text() == "I:E\n1:2"
    assert ventana.botones["plim_x10"].isEnabled()


def test_al_conectarse_toma_los_parametros_aplicados_del_snapshot(ventana: Ventana) -> None:
    """Si la RPi arranca con el control ya ventilando, la P inicial ya pasó: los parámetros llegan en el S."""
    ventana.recibir(*snapshot(vt_ml=450, plim_x10=300))
    ventana._vigilar()
    assert ventana.botones["vt_ml"].text() == "Vt\n450 mL"
    assert ventana.botones["plim_x10"].text() == "Plím\n30 cmH2O"
    assert ventana.botones["vt_ml"].isEnabled()


def test_valores_no_disponibles_se_muestran_con_guion(ventana: Ventana) -> None:
    ventana.recibir(*trama("R", 364, 148, None, 78, 397, None, 200, 24))
    assert ventana.valores["Ppico"].text() == "14,8"
    assert ventana.valores["Meseta"].text() == "—"
    assert ventana.valores["VTe"].text() == "—"
    assert ventana.valores["VTi"].text() == "397"  # los enteros, sin decimales
    assert ventana.valores["ΔP"].text() == "—"  # sin meseta no se calcula
    assert ventana.valores["Vol. min."].text() == "—"  # sin VTe no se calcula


def test_inicio_ventilacion_se_registra_una_vez_con_el_primer_s(ventana: Ventana) -> None:
    ventana.recibir(*snapshot())
    ventana.recibir(*snapshot(id_=2))
    inicios = [f for f in log(ventana) if f["codigo"] == "INICIO_VENTILACION"]
    assert len(inicios) == 1
    assert (inicios[0]["origen"], inicios[0]["tipo"]) == ("control", "usuario")


def test_sin_inicio_ventilacion_si_el_primer_s_llega_apagando(ventana: Ventana) -> None:
    ventana.recibir(*snapshot(equipo=1 << 3))  # bit 3: apagado solicitado
    assert "INICIO_VENTILACION" not in [f["codigo"] for f in log(ventana)]


def test_bateria_baja_del_control_es_alarma_media(ventana: Ventana) -> None:
    ventana.recibir(*trama("E", 600, "OTRO", "VBAT_MV=10240"))
    ventana.recibir(*trama("E", 600, "OTRO", "BAT_BAJA=1"))
    assert "Batería baja" in ventana.banner.text()
    assert ventana.sonido.prioridades[-1] == "M"
    alarma = next(f for f in log(ventana) if f["tipo"] == "alarma")
    assert (alarma["codigo"], alarma["estado"], alarma["tick"]) == ("BAT_BAJA", "activa", 600)
    assert alarma["detalle"]["valor"] == 10240
    ventana.recibir(*trama("E", 1300, "OTRO", "BAT_BAJA=0"))
    assert ventana.banner.text() == "Sin alarmas"
    assert ventana.sonido.prioridades[-1] is None


def test_volumen_minuto_en_pantalla(ventana: Ventana) -> None:
    ventana.recibir(*trama("R", 400, 300, 250, 50, 400, 395, 200, 100))
    assert ventana.valores["Vol. min."].text() == "7,9"  # 395 mL · 20 rpm


def test_driving_pressure_alta_se_resalta(ventana: Ventana) -> None:
    ventana.recibir(*trama("R", 400, 300, 250, 50, 400, 395, 200, 100))
    assert ventana.valores["ΔP"].text() == "20,0 ▲"
    ventana.recibir(*R)
    assert ventana.valores["ΔP"].text() == "0,1"


def test_alarma_del_control(ventana: Ventana) -> None:
    ventana.recibir(*trama("L", 1200, "PAW_ALTA", "A", 1, 360, 350))
    assert "!!!" in ventana.banner.text() and "Presión alta" in ventana.banner.text()
    assert "Plím" in ventana.aviso.text() and not ventana.aviso.isHidden()
    assert ventana.sonido.prioridades[-1] == "A"
    alarma = next(f for f in log(ventana) if f["tipo"] == "alarma")
    assert (alarma["codigo"], alarma["estado"], alarma["tick"]) == ("PAW_ALTA", "activa", 1200)
    ventana.recibir(*trama("L", 1500, "PAW_ALTA", "A", 0, 340, 350))
    assert ventana.banner.text() == "Sin alarmas" and ventana.aviso.isHidden()
    assert ventana.sonido.prioridades[-1] is None


def test_sin_datos_no_muestra_valores_viejos(ventana: Ventana) -> None:
    ventana.recibir(*P)
    ventana.recibir(*T)
    ventana._vigilar()
    ventana.recibir(*R)
    assert ventana.valores["Ppico"].text() == "14,8"
    ventana.ultima_trama -= 5  # 5 s sin tramas
    ventana.ultima_t -= 5
    ventana._vigilar()
    assert "SIN DATOS" in ventana.estado_enlace.text()
    assert all(v.text() == "—" for v in ventana.valores.values())
    assert not ventana.botones["vt_ml"].isEnabled()
    assert [f["codigo"] for f in log(ventana) if f["tipo"] == "tecnico"][-2:] == ["DATOS_OK", "SIN_DATOS"]


def test_trama_descartada_queda_en_el_log(ventana: Ventana) -> None:
    ventana.descartada("$T,0,-1*00", "checksum incorrecto")
    error = log(ventana)[-1]
    assert (error["origen"], error["tipo"], error["codigo"], error["detalle"]["motivo"]) == (
        "procesamiento",
        "tecnico",
        "TRAMA_INVALIDA",
        "checksum incorrecto",
    )


def test_dialogo_no_deja_pasar_el_maximo(app: QApplication) -> None:
    d = DialogoParametro("plim_x10", 690)
    d.mas.click()
    assert d.valor == 700 and not d.mas.isEnabled()
    d.menos.click()
    assert d.valor == 690 and d.etiqueta.text() == "69 cmH2O"
    destruir(d)


def test_dialogo_vt_sugerido_sale_del_paciente(app: QApplication) -> None:
    d = DialogoParametro("vt_ml", 400, paciente=(160, "mujer"))
    assert not d.findChildren(QSpinBox) and not d.findChildren(QComboBox)  # talla y sexo, solo en Paciente
    assert d.sugerencia.text() == "Sugerido: 310 mL (6 mL/kg × 52,4 kg)"
    d.usar.click()  # un toque: el valor del diálogo pasa a ser el sugerido (todavía no se manda nada)
    assert d.valor == 310 and d.etiqueta.text() == "310 mL"
    d.accept()
    assert d.extra["vt_sugerido_ml"] == 310 and d.extra["peso_predicho_kg"] == 52.4
    destruir(d)


def test_dialogo_vt_sin_paciente_no_sugiere(app: QApplication) -> None:
    d = DialogoParametro("vt_ml", 400)
    assert d.sugerencia.text() == "Cargá el paciente para ver la sugerencia" and not d.usar.isEnabled()
    d._usar_sugerido()
    d.accept()
    assert d.valor == 400 and d.extra == {}
    destruir(d)


def test_dialogo_paciente_calcula_en_vivo(app: QApplication) -> None:
    d = DialogoPaciente(170, "hombre")
    assert d.calculo.text() == "Peso predicho 66,0 kg · Vt sugerido 400 mL"
    for _ in range(5):
        d.mas.click()
    d.botones_sexo["mujer"].click()
    assert (d.talla, d.sexo) == (175, "mujer") and not d.botones_sexo["hombre"].isChecked()
    assert d.calculo.text() == "Peso predicho 66,1 kg · Vt sugerido 400 mL"
    assert texto_paciente(175, "hombre") == "175 cm · H · 70,6 kg"
    d.talla = 101
    d.menos.click()
    d.menos.click()
    assert d.talla == 100 and not d.menos.isEnabled()  # no baja de 100 cm
    destruir(d)


def test_paciente_queda_en_la_ventana_en_el_log_y_en_el_dialogo_del_vt(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch
) -> None:
    def aceptar_paciente(d: DialogoPaciente) -> int:
        d.mas.click()  # 170 -> 171 cm
        d.botones_sexo["mujer"].click()
        return 1

    monkeypatch.setattr(DialogoPaciente, "exec", aceptar_paciente)
    ventana.boton_paciente.click()
    assert (ventana.talla, ventana.sexo) == (171, "mujer")
    assert ventana.boton_paciente.text() == "Paciente\n171 cm · M · 62,4 kg"
    filas = [f["detalle"] for f in log(ventana) if f["codigo"] == "DATOS_PACIENTE"]
    assert filas == [{"talla_cm": 171, "sexo": "mujer", "peso_predicho_kg": 62.4}]
    ventana.guardar_paciente(171, "mujer")  # sin cambios no se vuelve a registrar
    assert len([f for f in log(ventana) if f["codigo"] == "DATOS_PACIENTE"]) == 1
    vistos: list[tuple[int, str] | None] = []

    def usar_sugerido(d: DialogoParametro) -> int:
        vistos.append(d.paciente)
        d.usar.click()
        d.accept()
        return 1

    enviados: list[dict[str, int]] = []
    ventana.enviar_cambio = enviados.append
    ventana.recibir(*P)
    monkeypatch.setattr(DialogoParametro, "exec", usar_sugerido)
    ventana._cambiar("vt_ml")
    assert vistos == [(171, "mujer")] and enviados[-1]["vt_ml"] == 370
    assert ventana.pendiente["vt_sugerido_ml"] == 370 and ventana.pendiente["talla_cm"] == 171


def test_plim_mayor_a_35_pide_confirmacion(ventana: Ventana, monkeypatch: pytest.MonkeyPatch) -> None:
    enviados: list[dict[str, int]] = []
    ventana.enviar_cambio = enviados.append
    ventana.recibir(*P)
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.No)
    assert ventana.solicitar_cambio({"plim_x10": 400}, {}) is None  # si no confirma, no hay cambio
    assert enviados == []
    preguntas: list[str] = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a: preguntas.append(a[2]) or QMessageBox.StandardButton.Yes)
    assert ventana.solicitar_cambio({"plim_x10": 400}, {}) == {"plim_x10": [350, 400], "plim_confirmado": True}
    assert len(preguntas) == 1 and "40 cmH2O" in preguntas[0]
    assert enviados == [{**APLICADOS, "plim_x10": 400}]


def test_el_cambio_se_manda_y_se_registra_recien_cuando_el_control_lo_confirma(ventana: Ventana) -> None:
    enviados: list[dict[str, int]] = []
    ventana.enviar_cambio = enviados.append
    ventana.recibir(*snapshot())
    ventana._vigilar()
    ventana.solicitar_cambio({"vt_ml": 410}, {})
    assert enviados == [{**APLICADOS, "vt_ml": 410}]  # los seis juntos, como pide la trama C
    assert not ventana.botones["fr_x10"].isEnabled()  # de a un cambio: hasta que el control conteste
    assert "confirme" in ventana.aviso.text()
    assert ventana.solicitar_cambio({"fr_x10": 220}, {}) is None and len(enviados) == 1
    assert "CAMBIO_PARAMETRO" not in [f["codigo"] for f in log(ventana)]
    ventana.resultado_cambio(Resultado(ACEPTADO, enviados[0], enviados[0]))
    assert [f["detalle"] for f in log(ventana) if f["codigo"] == "CAMBIO_PARAMETRO"] == [{"vt_ml": [400, 410]}]
    assert ventana.botones["fr_x10"].isEnabled()
    assert "confirme" not in ventana.aviso.text()


def test_el_cambio_se_registra_con_la_fecha_y_el_tick_del_pedido(ventana: Ventana) -> None:
    """comparar_logs.py busca la P del banco en los 3 s después de la fecha del cambio; la P llega antes que la K."""
    ventana.enviar_cambio = lambda _: None
    ventana.recibir(*snapshot())
    ventana._vigilar()
    tick_pedido = ventana.ultimo_tick
    ahora = datetime.now()
    antes = ahora.replace(microsecond=ahora.microsecond // 1000 * 1000)  # el log guarda milisegundos
    ventana.solicitar_cambio({"vt_ml": 410}, {})
    time.sleep(0.05)
    ventana.ultimo_tick = (tick_pedido or 0) + 8  # siguieron llegando tramas mientras se esperaba la K
    confirmada = datetime.now()
    ventana.resultado_cambio(Resultado(ACEPTADO, {**APLICADOS, "vt_ml": 410}, {**APLICADOS, "vt_ml": 410}))
    cambio = next(f for f in log(ventana) if f["codigo"] == "CAMBIO_PARAMETRO")
    assert antes <= datetime.fromisoformat(str(cambio["fecha"])) < confirmada
    assert cambio["tick"] == tick_pedido


@pytest.mark.parametrize(
    ("estado", "texto"), [(RECHAZADO, "rechazó"), (DESCONOCIDO, "no confirmó"), (NO_ENVIADO, "no se mandó")]
)
def test_si_el_control_no_lo_confirma_avisa_y_no_lo_registra_como_cambio(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch, estado: str, texto: str
) -> None:
    avisos: list[str] = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: avisos.append(a[2]))
    ventana.recibir(*snapshot())
    ventana._vigilar()
    ventana.solicitar_cambio({"vt_ml": 410}, {})
    ventana.resultado_cambio(Resultado(estado, {**APLICADOS, "vt_ml": 410}, None))
    assert len(avisos) == 1 and texto in avisos[0]
    filas = [f for f in log(ventana) if f["codigo"].startswith("CAMBIO")]
    assert [(f["codigo"], f["estado"], f["detalle"]) for f in filas] == [("CAMBIO_NO_CONFIRMADO", estado, {"vt_ml": [400, 410]})]  # fmt: skip
    assert ventana.botones["vt_ml"].isEnabled()


def test_de_punta_a_punta_un_cambio_llega_al_control_y_vuelve_aplicado(ventana: Ventana, app: QApplication) -> None:
    """Pantalla -> Lector -> C por el socket -> Arduino falso -> K, S y P nuevos -> pantalla y registro."""
    t = trama("T", 0, 50, 100, 200, "I")[1]
    corrida = [(0, *P), *((k, "T", {**t, "tick": k}) for k in range(4, 300, 4))]
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        threading.Thread(target=servir, args=(corrida, servidor), daemon=True).start()
        lector = Lector(f"socket://127.0.0.1:{servidor.getsockname()[1]}")
        lector.trama.connect(ventana.recibir)
        lector.resultado.connect(ventana.resultado_cambio)
        ventana.enviar_cambio = lector.pedir_cambio
        lector.iniciar()
        QTimer.singleShot(800, lambda: ventana.solicitar_cambio({"vt_ml": 410}, {}))
        QTimer.singleShot(2000, app.quit)
        app.exec()
        assert lector.detener()
    assert ventana.botones["vt_ml"].text() == "Vt\n410 mL"
    assert [f["detalle"] for f in log(ventana) if f["codigo"] == "CAMBIO_PARAMETRO"] == [{"vt_ml": [400, 410]}]


def test_de_punta_a_punta_con_el_arduino_falso(ventana: Ventana, app: QApplication) -> None:
    """Corrida real de Agustina -> Arduino falso -> socket -> Lector -> Ventana, 1,5 s a tiempo real."""
    try:
        corrida = tramas_de_corrida(leer_corrida(CORRIDA))
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("no está la corrida de la fase 4 en resultados/")
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        threading.Thread(target=servir, args=(corrida, servidor), daemon=True).start()
        lector = Lector(f"socket://127.0.0.1:{servidor.getsockname()[1]}")
        lector.trama.connect(ventana.recibir)
        lector.iniciar()
        QTimer.singleShot(1500, app.quit)
        app.exec()
        assert lector.detener()
    ventana._vigilar()
    assert "Recibiendo" in ventana.estado_enlace.text()
    assert ventana.botones["vt_ml"].text() == "Vt\n400 mL"  # llegó la P inicial
    assert len(ventana.x) > 25  # más de 1 s de curvas a 25 tramas por segundo


def test_el_lector_se_detiene_al_pedirlo(app: QApplication) -> None:
    """Conectado sin datos o esperando para reconectar, detener() lo termina y no llegan más señales.

    Si el hilo sigue vivo después de cerrar la ventana, Python se cae al salir (0xC0000409 en Windows).
    """
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        url = f"socket://127.0.0.1:{servidor.getsockname()[1]}"
        sin_datos, reconectando = Lector(url), Lector(url)
        sin_datos.iniciar()
        conexion, _ = servidor.accept()  # conectado, pero el control no manda nada
        reconectando.iniciar()
        cliente, _ = servidor.accept()
        cliente.close()  # se corta el enlace: queda esperando para reconectar
        time.sleep(0.1)
        assert sin_datos.detener() and reconectando.detener()
        conexion.close()


def test_sin_enlace_un_cambio_pedido_termina_como_no_enviado(app: QApplication) -> None:
    """Con el cable desconectado el puerto no abre: igual tiene que llegar un resultado a la pantalla."""
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        url = f"socket://127.0.0.1:{servidor.getsockname()[1]}"  # al salir del with, nadie escucha ahí
    lector, resultados, ahora = Lector(url), [], [0.0]
    lector.cambios.reloj = lambda: ahora[0]
    lector.resultado.connect(resultados.append)
    lector.pedir_cambio({**APLICADOS, "vt_ml": 410})
    ahora[0] = 3.0
    lector.iniciar()
    for _ in range(500):  # la señal sale del hilo del enlace: llega cuando la pantalla procesa sus eventos
        app.processEvents()
        if resultados:
            break
        time.sleep(0.01)
    assert lector.detener()
    assert [r.estado for r in resultados] == [NO_ENVIADO]


def test_entra_en_800x480_sin_cortar_textos(app: QApplication, tmp_path: Path) -> None:
    """El peor caso: todos los avisos, una alarma silenciada sin historial y otras más, y la ΔP resaltada.

    Si no entra, Qt corta los números o la ventana se ensancha más que la pantalla.
    """
    v = Ventana(
        Registro(tmp_path, "test"),
        SonidoFalso(),
        "socket://prueba",
        False,
        enviar_cambio=lambda _: None,
        apagado=Apagado(),
    )
    v.recibir(*P)
    v.recibir(*T)
    v.recibir(*trama("R", 400, 300, 250, 50, 400, 395, 200, 100))
    for id_ in range(1, S_PARA_CORREGIR + 1):  # ALIM_FALLA recuperada del S, con todos los bits de falla del equipo
        v.recibir(*snapshot(id_=id_, alarmas=1 << ALARMAS.index("ALIM_FALLA"), equipo=0b11000111))
    v.recibir(*trama("L", 1, "PAW_ALTA", "A", 1, 360, 350))
    v.recibir(*trama("L", 2, "FIO2_BAJA", "A", 1, 18, 21))
    v.boton_silencio.click()
    v._vigilar()
    assert "sin historial" in v.banner.text() and "silenciada" in v.banner.text()
    v.show()
    minimo = v.centralWidget().minimumSizeHint()
    destruir(v)
    assert minimo.width() <= 800 and minimo.height() <= 480, minimo


def test_se_resalta_solo_por_encima_del_limite(ventana: Ventana) -> None:
    ventana.recibir(*trama("R", 400, 300, 228, 78, 400, 395, 200, 24))  # ΔP = 15,0: justo en el límite
    assert ventana.valores["ΔP"].text() == "15,0"
    ventana.recibir(*trama("R", 404, 300, 229, 78, 600, 595, 300, 100))  # ΔP = 15,1 y consumo de 19 L/min
    assert ventana.valores["ΔP"].text() == "15,1 ▲"
    assert ventana.valores["Consumo O2"].text().endswith("▲")


def test_dialogo_no_deja_bajar_del_minimo(app: QApplication) -> None:
    d = DialogoParametro("vt_ml", 110)
    d.menos.click()
    assert d.valor == 100 and not d.menos.isEnabled()
    d.mas.click()
    assert d.valor == 110 and d.menos.isEnabled()
    destruir(d)


def test_si_el_control_se_reinicia_las_curvas_vuelven_a_empezar(ventana: Ventana) -> None:
    for tick in (500, 504, 508):
        ventana.recibir(*trama("T", tick, 50, 100, 200, "I"))
    assert list(ventana.curvas["paw"].getData()[0]) == [5.0, 5.04, 5.08]  # el tick es de 10 ms
    ventana.recibir(*trama("T", 0, 50, 100, 0, "E"))  # el tick volvió a 0
    assert list(ventana.curvas["paw"].getData()[0]) == [0.0]


def test_varias_alarmas_muestra_la_mas_grave_y_cuantas_mas_hay(ventana: Ventana) -> None:
    ventana.recibir(*trama("L", 100, "VT_BAJO", "B", 1, 250, 300))
    assert "más" not in ventana.banner.text()
    ventana.recibir(*trama("L", 120, "PAW_ALTA", "A", 1, 360, 350))
    assert "Presión alta" in ventana.banner.text() and "(+1 más)" in ventana.banner.text()


def test_muestra_la_version_del_firmware(ventana: Ventana) -> None:
    """En modo clínico la versión llega en un evento al arrancar (la H va solo por USB)."""
    ventana.recibir(*trama("E", 0, "OTRO", "CLINICO_10MS 0.12.1-twi"))
    ventana._vigilar()
    assert "fw 0.12.1-twi" in ventana.estado.text()
    ventana.recibir(*trama("E", 5, "OTRO", "TWI_ERR 1 0"))  # otros eventos OTRO no son la versión
    ventana._vigilar()
    assert "fw 0.12.1-twi" in ventana.estado.text()


def test_un_valor_no_disponible_corta_la_curva(ventana: Ventana) -> None:
    ventana.recibir(*trama("T", 100, 50, 100, 200, "I"))
    ventana.recibir(*trama("T", 104, None, 100, 200, "I"))  # sin presión: hueco, nunca 0
    _, y = ventana.curvas["paw"].getData()
    assert y[0] == 5.0 and math.isnan(y[1])


def test_alarma_silenciada_se_sigue_viendo(ventana: Ventana) -> None:
    ventana.recibir(*trama("L", 100, "PAW_ALTA", "A", 2, 360, 350))
    assert "Presión alta" in ventana.banner.text() and "silenciada" in ventana.banner.text()


def test_al_conectarse_muestra_las_alarmas_que_el_control_ya_tenia_activas(ventana: Ventana) -> None:
    """La L de GAS_FALLA salió antes de que arrancara la RPi: la alarma se recupera de la máscara del S."""
    for id_ in range(1, S_PARA_CORREGIR + 1):
        ventana.recibir(*snapshot(id_=id_, alarmas=1 << ALARMAS.index("GAS_FALLA")))
    assert "Falla de gas" in ventana.banner.text() and "sin historial" in ventana.banner.text()
    assert ventana.sonido.prioridades[-1] == "A"
    filas = [f for f in log(ventana) if f["codigo"] == "ALARMA_SIN_HISTORIAL"]
    assert [(f["estado"], f["detalle"]["codigo"]) for f in filas] == [("activa", "GAS_FALLA")]


def test_muestra_y_registra_el_estado_del_equipo(ventana: Ventana) -> None:
    ventana.recibir(*snapshot(equipo=0b10))  # VINSP trabada
    ventana._vigilar()
    assert "VINSP trabada" in ventana.aviso.text()
    ventana.recibir(*snapshot(id_=2, equipo=0b10))  # sin cambios: no se vuelve a registrar
    ventana.recibir(*snapshot(id_=3, equipo=0))
    ventana._vigilar()
    assert "VINSP" not in ventana.aviso.text()
    filas = [f["detalle"] for f in log(ventana) if f["codigo"] == "ESTADO_EQUIPO"]
    assert filas == [{"bits": 2, "activos": ["VINSP trabada"]}, {"bits": 0, "activos": []}]


def test_con_s_pero_sin_t_hay_enlace_pero_no_medidas(ventana: Ventana) -> None:
    """El S llega cada 500 ms aunque no haya curvas (por ejemplo, después del fin de la ventilación)."""
    ventana.recibir(*snapshot())
    ventana.recibir(*T)
    ventana._vigilar()
    ventana.recibir(*R)
    assert "Recibiendo" in ventana.estado_enlace.text() and ventana.valores["Ppico"].text() == "14,8"
    ventana.ultima_t -= 2  # 2 s sin T, pero los S siguen llegando
    ventana.recibir(*snapshot(id_=2))
    ventana._vigilar()
    assert "sin medidas" in ventana.estado_enlace.text()
    assert all(v.text() == "—" for v in ventana.valores.values()) and not ventana.x
    assert ventana.botones["vt_ml"].isEnabled()  # con enlace se pueden cambiar parámetros: hay S para la C
    assert [f["codigo"] for f in log(ventana) if f["tipo"] == "tecnico"][-2:] == ["DATOS_OK", "SIN_MEDIDAS"]


def test_silenciar_calla_el_parlante_2_minutos_y_la_alarma_se_sigue_viendo(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert not ventana.boton_silencio.isEnabled()  # sin alarmas no hay nada que silenciar
    ventana.recibir(*trama("L", 100, "PAW_ALTA", "A", 1, 360, 350))
    assert ventana.boton_silencio.isEnabled() and ventana.sonido.prioridades[-1] == "A"
    ventana.boton_silencio.click()
    assert ventana.sonido.prioridades[-1] is None
    assert "Presión alta" in ventana.banner.text() and "silenciada" in ventana.banner.text()
    filas = [f["detalle"] for f in log(ventana) if f["codigo"] == "SILENCIO_ALARMA"]
    assert filas == [{"codigos": ["PAW_ALTA"], "duracion_s": SILENCIO_S}]
    ventana.recibir(*trama("L", 120, "APNEA", "A", 1, None, None))  # una alarma nueva suena igual
    assert ventana.sonido.prioridades[-1] == "A"
    ventana.recibir(*trama("L", 130, "APNEA", "A", 0, None, None))
    assert ventana.sonido.prioridades[-1] is None
    ahora = time.monotonic()
    monkeypatch.setattr(time, "monotonic", lambda: ahora + SILENCIO_S + 1)
    ventana._vigilar()  # pasaron los 2 minutos: vuelve a sonar sin que llegue ninguna trama
    assert ventana.sonido.prioridades[-1] == "A"


# ---------------------------------------------------------------- apagado suave
def test_con_ventilacion_hay_que_confirmar_el_fin_antes_de_apagar(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch
) -> None:
    preguntas: list[str] = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a: preguntas.append(a[2]) or QMessageBox.StandardButton.Yes)
    _, s = snapshot(equipo=APAGADO_SOLICITADO | ESPERA_FIN)
    ventana.recibir("S", s)
    ventana._vigilar()
    assert not ventana.panel_apagado.isHidden() and ventana.boton_detener.isEnabled()
    assert not ventana.botones["vt_ml"].isEnabled()  # apagando no se cambian parámetros
    assert ventana.apagado.al_recibir_s(s) == b""  # sin la confirmación del operador no sale la F
    ventana.boton_detener.click()
    assert len(preguntas) == 1 and "deja de ventilar" in preguntas[0]
    assert ventana.apagado.al_recibir_s(s) == armar_latido("F", s)
    assert "FIN_VENTILACION" in [f["codigo"] for f in log(ventana)] and not ventana.registro.cerrado
    assert not ventana.boton_detener.isEnabled()


def test_si_el_operador_no_confirma_el_fin_no_sale_la_f(ventana: Ventana, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.No)
    _, s = snapshot(equipo=APAGADO_SOLICITADO | ESPERA_FIN)
    ventana.recibir("S", s)
    ventana.boton_detener.click()
    assert ventana.apagado.al_recibir_s(s) == b"" and ventana.boton_detener.isEnabled()


def test_sin_fin_pendiente_cierra_el_registro_y_recien_ahi_pide_la_q(ventana: Ventana) -> None:
    apagados: list[bool] = []
    ventana.apagar_sistema = lambda: apagados.append(True)
    _, s = snapshot(equipo=APAGADO_SOLICITADO)
    ventana.recibir("S", s)
    assert ventana.registro.cerrado
    assert [f["codigo"] for f in log(ventana)][-2:] == ["APAGADO", "FIN_SESION"]
    assert ventana.apagado.al_recibir_s(s) == armar_latido("Q", s)
    assert ventana._corte.isActive() and not apagados
    ventana._corte.timeout.emit()  # a los 5 s la RPi sigue prendida: el control no cortó
    assert apagados == [True]


def test_si_cierran_el_interruptor_se_cancela_y_el_registro_sigue(ventana: Ventana) -> None:
    ventana.recibir(*snapshot(equipo=APAGADO_SOLICITADO))
    ventana.recibir(*snapshot(id_=2, equipo=0))
    ventana._vigilar()
    assert not ventana.registro.cerrado and ventana.panel_apagado.isHidden() and not ventana._corte.isActive()
    apagado = ("APAGADO", "FIN_SESION", "REGISTRO_REABIERTO", "APAGADO_CANCELADO")
    assert [f["codigo"] for f in log(ventana) if f["codigo"] in apagado] == list(apagado)
    assert ventana.botones["vt_ml"].isEnabled()


def test_los_bits_del_apagado_no_van_en_el_aviso_del_equipo(ventana: Ventana, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.No)
    ventana.recibir(*snapshot(equipo=APAGADO_SOLICITADO | ESPERA_FIN | 0b10))
    ventana._vigilar()
    assert "VINSP trabada" in ventana.aviso.text() and "apagado" not in ventana.aviso.text()


def test_de_punta_a_punta_el_apagado_sin_ventilar_cierra_el_registro_y_el_uno_corta(
    ventana: Ventana, app: QApplication
) -> None:
    """Arduino falso con el interruptor abierto a los 0,6 s sin ventilar -> Q -> corte de la alimentación."""
    t = trama("T", 0, 50, 100, 200, "I")[1]
    corrida = [(0, *P), *((k, "T", {**t, "tick": k}) for k in range(4, 400, 4))]
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        de_la_rpi: list[tuple[str, dict[str, object]]] = []
        falso = threading.Thread(
            target=servir,
            args=(corrida, servidor),
            kwargs={"de_la_rpi": de_la_rpi, "interruptor_en": 0.6, "ventilando": False},
            daemon=True,
        )
        falso.start()
        lector = Lector(f"socket://127.0.0.1:{servidor.getsockname()[1]}")
        ventana.apagado = lector.apagado
        lector.trama.connect(ventana.recibir)
        lector.iniciar()
        QTimer.singleShot(2500, app.quit)
        app.exec()
        assert lector.detener()
        falso.join(timeout=3)
    assert not falso.is_alive()  # el Uno cortó la alimentación
    assert "Q" in [tipo for tipo, _ in de_la_rpi]
    assert ventana.registro.cerrado and "APAGADO" in [f["codigo"] for f in log(ventana)]


def test_si_la_n_contesta_una_c_reenviada_no_dice_que_el_control_rechazo_los_valores(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch
) -> None:
    avisos: list[str] = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: avisos.append(a[2]))
    ventana.recibir(*snapshot())
    ventana._vigilar()
    ventana.solicitar_cambio({"vt_ml": 410}, {})
    ventana.resultado_cambio(Resultado(RECHAZADO, {**APLICADOS, "vt_ml": 410}, APLICADOS, reenviada=True))
    assert len(avisos) == 1 and "no se aplicó" in avisos[0] and "tarde" in avisos[0]


def test_la_bateria_va_aparte_y_no_tapa_los_eventos(ventana: Ventana) -> None:
    """En modo clínico llega E OTRO VBAT_MV=... cada 1 s: no puede tapar un REINICIO o un TWI_ERR."""
    ventana.recibir(*trama("E", 100, "REINICIO", "inicio firmware"))
    ventana.recibir(*trama("E", 200, "OTRO", "VBAT_MV=12480"))
    ventana._vigilar()
    assert "REINICIO" in ventana.estado.text() and "batería 12,5 V" in ventana.estado.text()
    assert "VBAT_MV=12480" in [f["detalle"] for f in log(ventana) if f["codigo"] == "OTRO"]  # queda en el registro


# ---------------------------------------------------------------- distribución y comandos del enunciado
def test_distribucion_del_enunciado(ventana: Ventana, app: QApplication) -> None:
    """Alarmas arriba, valores a la izquierda, curvas en el centro, comandos a la derecha y parámetros abajo."""
    ventana.resize(800, 480)
    ventana.show()
    app.processEvents()
    cuerpo = ventana.centralWidget()

    def caja(w: QWidget) -> tuple[int, int, int, int]:
        origen = w.mapTo(cuerpo, w.rect().topLeft())
        return origen.x(), origen.y(), origen.x() + w.width(), origen.y() + w.height()

    banner, valores, curvas = caja(ventana.banner), caja(ventana.columna_valores), caja(ventana.lienzo)
    comandos, parametros = caja(ventana.columna_comandos), caja(ventana.botones["vt_ml"])
    assert banner[3] <= min(valores[1], curvas[1], comandos[1])  # la franja de alarmas, arriba de todo
    assert valores[2] <= curvas[0] and curvas[2] <= comandos[0]  # izquierda, centro, derecha
    assert max(valores[3], curvas[3], comandos[3]) <= parametros[1]  # los parámetros, abajo
    botones = [ventana.boton_iniciar, ventana.boton_detener, ventana.boton_silencio, ventana.boton_limites]
    assert [b.text() for b in botones] == ["Iniciar", "Detener", "Silenciar 2 min", "Límites de alarma"]
    assert all(b.parent() is ventana.columna_comandos for b in botones)


def test_iniciar_y_detener_sin_espera_explican_y_no_mandan_nada(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El contrato UART3 v3 no tiene órdenes de inicio ni de parada: los botones explican cómo se hace."""
    avisos: list[str] = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a: avisos.append(a[2]))
    _, s = snapshot()
    ventana.recibir("S", s)
    ventana.boton_iniciar.click()
    ventana.boton_detener.click()
    assert "al encender" in avisos[0] and "interruptor" in avisos[1]
    assert ventana.apagado.al_recibir_s(s) == b""  # ni F ni Q
    assert "FIN_VENTILACION" not in [f["codigo"] for f in log(ventana)]


def test_en_la_rpi_iniciar_y_detener_siguen_igual_y_no_buscan_el_banco(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sin simulación (la RPi, aunque el puerto de la prueba sea socket://) los textos son AYUDA_* y nada más."""

    def sin_banco(*_: object) -> bool:
        raise AssertionError("en la RPi no se le habla al banco")

    avisos: list[str] = []
    monkeypatch.setattr(interfaz, "pedir_al_banco", sin_banco)
    monkeypatch.setattr(QMessageBox, "information", lambda *a: avisos.append(a[2]))
    monkeypatch.setattr(QMessageBox, "question", sin_banco)
    assert not ventana.simulacion
    ventana.boton_iniciar.click()
    ventana.boton_detener.click()
    assert avisos == [interfaz.AYUDA_INICIAR, interfaz.AYUDA_DETENER]


def test_es_simulacion_fuera_de_la_rpi_o_con_socket(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(interfaz, "en_raspberry", lambda: True)
    assert not interfaz.es_simulacion("/dev/serial0") and interfaz.es_simulacion("socket://127.0.0.1:7000")
    monkeypatch.setattr(interfaz, "en_raspberry", lambda: False)
    assert interfaz.es_simulacion("COM3")


def test_detener_simulado_sin_banco_registra_el_fin_y_avisa_que_sigue_ventilando(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Con el firmware real en la PC no hay interruptor que abrir: la F queda pedida, pero no sale sin el bit 4."""
    preguntas, avisos = [], []
    monkeypatch.setattr(interfaz, "pedir_al_banco", lambda *_: False)
    monkeypatch.setattr(QMessageBox, "question", lambda *a: preguntas.append(a[2]) or QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox, "information", lambda *a: avisos.append(a[2]))
    ventana.simulacion = True
    _, s = snapshot()
    ventana.recibir("S", s)
    ventana.boton_detener.click()
    assert preguntas == [interfaz.SIMULA_DETENER_SIN_BANCO] and "detiene el respirador" in preguntas[0]
    assert avisos == [interfaz.SIMULA_SIGUE_VENTILANDO] and "sigue ventilando" in avisos[0]
    assert "FIN_VENTILACION" in [f["codigo"] for f in log(ventana)]
    _, espera = snapshot(id_=2, equipo=APAGADO_SOLICITADO | ESPERA_FIN)
    assert ventana.apagado.al_recibir_s(espera) == armar_latido("F", espera)  # pedida por el mismo camino
    assert ventana.apagado.al_recibir_s(s) == b""  # pero el control no la pidió: no sale


def test_detener_simulado_con_banco_abre_el_interruptor_y_confirma_cuando_el_control_pide_el_fin(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch
) -> None:
    ordenes, preguntas = [], []
    monkeypatch.setattr(interfaz, "pedir_al_banco", lambda _p, orden: ordenes.append(orden) or True)
    monkeypatch.setattr(QMessageBox, "question", lambda *a: preguntas.append(a[2]) or QMessageBox.StandardButton.Yes)
    ventana.simulacion = True
    ventana.recibir(*snapshot())
    ventana.boton_detener.click()
    assert ordenes == ["", "ABRIR"] and preguntas == [interfaz.SIMULA_DETENER]
    assert "como si abrieras el interruptor" in preguntas[0]
    assert "FIN_VENTILACION" not in [f["codigo"] for f in log(ventana)]  # todavía no lo pidió el control
    _, s = snapshot(id_=2, equipo=APAGADO_SOLICITADO | ESPERA_FIN)
    ventana.recibir("S", s)
    assert len(preguntas) == 1  # ya lo confirmó al tocar Detener
    assert ventana.apagado.al_recibir_s(s) == armar_latido("F", s)
    assert "FIN_VENTILACION" in [f["codigo"] for f in log(ventana)] and not ventana.boton_detener.isEnabled()


def test_iniciar_simulado_informa_y_con_el_control_apagado_ofrece_encenderlo(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch
) -> None:
    ordenes, avisos, preguntas = [], [], []
    monkeypatch.setattr(interfaz, "pedir_al_banco", lambda _p, orden: ordenes.append(orden) or True)
    monkeypatch.setattr(QMessageBox, "information", lambda *a: avisos.append(a[2]))
    monkeypatch.setattr(QMessageBox, "question", lambda *a: preguntas.append(a[2]) or QMessageBox.StandardButton.Yes)
    ventana.simulacion = True
    ventana.boton_iniciar.click()  # ventilando: solo informa
    assert avisos == [interfaz.SIMULA_INICIAR] and "ya está ventilando" in avisos[0] and ordenes == []
    ventana.recibir(*snapshot(equipo=APAGADO_SOLICITADO))  # el control simulado se está apagando
    ventana.boton_iniciar.click()
    assert preguntas == [interfaz.SIMULA_ENCENDER] and ordenes == ["", "ENCENDER"]


def test_pedir_al_banco_habla_con_el_banco_del_arduino_falso() -> None:
    banco = Banco()
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        threading.Thread(target=banco.atender, args=(servidor,), daemon=True).start()
        puerto = f"socket://127.0.0.1:{servidor.getsockname()[1] - interfaz.BANCO}"  # el banco: enlace + 1
        assert interfaz.pedir_al_banco(puerto, "") and not banco.abrir.is_set()
        assert interfaz.pedir_al_banco(puerto, "ABRIR") and banco.abrir.is_set()
        assert not interfaz.pedir_al_banco(puerto, "OTRA")
    assert not interfaz.pedir_al_banco("/dev/serial0", "ABRIR")


def test_de_punta_a_punta_detener_simulado_abre_el_interruptor_y_el_uno_corta(
    ventana: Ventana, app: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Arduino falso + banco: Detener -> interruptor abierto -> el control pide el fin -> F -> Q -> corte."""
    banco = Banco()
    monkeypatch.setattr(interfaz, "pedir_al_banco", lambda _p, orden: not orden or banco.orden(orden) == b"OK\n")
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Yes)
    t = trama("T", 0, 50, 100, 200, "I")[1]
    corrida = [(0, *P), *((k, "T", {**t, "tick": k}) for k in range(4, 400, 4))]
    with socket.create_server(("127.0.0.1", 0)) as servidor:
        de_la_rpi: list[tuple[str, dict[str, object]]] = []
        falso = threading.Thread(
            target=servir, args=(corrida, servidor), kwargs={"de_la_rpi": de_la_rpi, "abrir": banco.abrir}, daemon=True
        )
        falso.start()
        lector = Lector(f"socket://127.0.0.1:{servidor.getsockname()[1]}")
        ventana.apagado, ventana.simulacion = lector.apagado, True
        lector.trama.connect(ventana.recibir)
        lector.iniciar()
        QTimer.singleShot(700, ventana.boton_detener.click)
        QTimer.singleShot(3000, app.quit)
        app.exec()
        assert lector.detener()
        falso.join(timeout=3)
    assert not falso.is_alive()  # el Uno cortó la alimentación
    enviadas = [tipo for tipo, _ in de_la_rpi]
    assert "F" in enviadas and "Q" in enviadas and enviadas.index("F") < enviadas.index("Q")
    codigos = [f["codigo"] for f in log(ventana)]
    assert "FIN_VENTILACION" in codigos and "APAGADO" in codigos and ventana.registro.cerrado


def test_limites_de_alarma_con_los_parametros_aplicados_y_la_ultima_l(
    ventana: Ventana, monkeypatch: pytest.MonkeyPatch
) -> None:
    textos: list[str] = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a: textos.append(a[2]))
    ventana.recibir(*P)
    ventana.recibir(*trama("L", 1200, "PAW_BAJA", "A", 1, 20, 120))
    ventana.boton_limites.click()
    (texto,) = textos
    assert "no permite editarlos" in texto
    assert "12 cmH2O (PEEP − 3)" in texto and "última L: valor 20, límite 120" in texto
    assert "480 mL" in texto  # VT_ALTO: 120 % de 400 mL


def test_sugerencia_se_muestra_y_se_registra_pero_no_cambia_nada(ventana: Ventana) -> None:
    enviados: list[dict[str, int]] = []
    ventana.enviar_cambio = enviados.append
    ventana.recibir(*snapshot())
    ventana.mostrar_sugerencia({"origen": "estimador", "texto": "Complacencia baja", "parametros": {"vt_ml": 350}})
    assert "Sugerencia de estimador: Complacencia baja (Vt 350 mL)" in ventana.aviso.text()
    assert enviados == [] and ventana.parametros["vt_ml"] == 400  # solo sugiere: el operador decide
    fila = log(ventana)[-1]
    assert (fila["origen"], fila["tipo"], fila["codigo"]) == ("procesamiento", "tecnico", "SUGERENCIA_ANALISIS")


def test_curvas_y_ciclos_al_csv_y_a_la_api(app: QApplication, tmp_path: Path) -> None:
    from api_analisis import EstadoAnalisis
    from curvas import RegistroCurvas

    curvas, analisis = RegistroCurvas(tmp_path, "s"), EstadoAnalisis()
    v = Ventana(Registro(tmp_path, "test"), SonidoFalso(), "socket://prueba", enviar_cambio=lambda _: None,
                apagado=Apagado(), curvas=curvas, analisis=analisis)  # fmt: skip
    v.recibir(*P)
    v.recibir(*T)
    v.recibir(*R)
    v.recibir(*trama("L", 400, "PAW_ALTA", "A", 1, 360, 350))
    destruir(v)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert curvas.cerrado  # se cierra con la ventana
    assert (tmp_path / "curvas_s.csv").read_text(encoding="utf-8").splitlines()[1].split(",")[1:] == [
        "360", "3.6", "5.2", "31.0", "120", "I"]  # fmt: skip
    estado = analisis.estado()
    assert estado["parametros"]["vt_ml"] == 400 and estado["ultimo_ciclo"]["ppico_cmh2o"] == 14.8
    assert [a["codigo"] for a in estado["alarmas"]] == ["PAW_ALTA"]
    assert [m["tick"] for m in analisis.curvas()] == [360]


def test_sugerencia_por_la_api_llega_a_la_pantalla(ventana: Ventana, app: QApplication) -> None:
    """De punta a punta: POST a la API (otro hilo) -> señal de Qt -> aviso en pantalla."""
    import urllib.request

    from api_analisis import EstadoAnalisis, ServidorAnalisis

    servidor = ServidorAnalisis(EstadoAnalisis(), ventana.sugerencia.emit, puerto=0)
    servidor.iniciar()
    try:
        cuerpo = json.dumps({"origen": "auto-PEEP", "texto": "Flujo espiratorio no llega a cero"}).encode()
        pedido = urllib.request.Request(f"http://127.0.0.1:{servidor.puerto}/v1/sugerencias", data=cuerpo)
        with urllib.request.urlopen(pedido, timeout=5) as r:
            assert r.status == 202
        limite = time.monotonic() + 2
        while "auto-PEEP" not in ventana.aviso.text() and time.monotonic() < limite:
            app.processEvents()
    finally:
        servidor.detener()
    assert "Sugerencia de auto-PEEP: Flujo espiratorio no llega a cero" in ventana.aviso.text()
