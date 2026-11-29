"""Interfaz de la RPi: curvas, valores medidos, parámetros y alarmas (PDF de procesamiento).

Distribución del enunciado: franja de alarmas arriba, valores medidos a la izquierda, curvas apiladas en el centro,
comandos (paciente, iniciar, detener, silenciar y límites de alarma) a la derecha y parámetros en la fila de abajo.

Lo único que se configura es el puerto:
    python interfaz.py --puerto /dev/serial0                 # Uno real, en la RPi
    python interfaz.py --puerto socket://127.0.0.1:7000      # Arduino falso (antes: python arduino_falso.py)
Además guarda las curvas en CSV (curvas.py) y abre la API local de análisis en 127.0.0.1:8765 (api_analisis.py).
"""

import argparse
import math
import os
import socket
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import pyqtgraph as pg
import serial
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

import enlace
from alarmas import SILENCIADA, SILENCIO_S, Alarmas
from api_analisis import PUERTO as PUERTO_API
from api_analisis import EstadoAnalisis, ServidorAnalisis
from calculos import (
    CONSUMO_RESALTAR_LMIN,
    DP_RESALTAR_CMH2O,
    consumo_o2_lmin,
    detalle_vt,
    driving_pressure_cmh2o,
    peso_predicho_kg,
    volumen_minuto_lmin,
    vt_sugerido_ml,
)
from curvas import RegistroCurvas
from limites import reglas
from parametros import PARAMETROS, FaltaConfirmacion, a_pantalla, aviso_plim, validar_cambio
from registro import Registro
from sonido import PwmSysfs, Sonido, prioridad_sonora
from uart3 import ALIMENTACION_LIBERADA, APAGADO_SOLICITADO, EQUIPO, ESPERA_FIN

VENTANA_S = 10  # un ciclo dura hasta 10 s (f = 6 rpm): las curvas muestran 10 s
SIN_DATOS_S = 1.0  # sin tramas por más de 1 s: la pantalla deja de mostrar valores
# Qué llega del control: T (medidas), solo S y otras tramas (enlace) o nada. Cada cambio queda en el log.
MEDIDAS, ENLACE, NADA = "medidas", "enlace", "nada"
CODIGO_DATOS = {MEDIDAS: "DATOS_OK", ENLACE: "SIN_MEDIDAS", NADA: "SIN_DATOS"}
AVISO_CAMBIO = {
    enlace.RECHAZADO: "El control rechazó el cambio: siguen los parámetros que se ven en pantalla.",
    enlace.DESCONOCIDO: "El control no confirmó el cambio en 3 s. Puede haberse aplicado o no: revisá los "
    "parámetros en pantalla antes de volver a intentarlo.",
    enlace.NO_ENVIADO: "El cambio no se mandó: no llegaron datos del control en 3 s. Siguen los parámetros "
    "que se ven en pantalla.",
}
# Bits del estado del equipo que tienen su propio panel (el del apagado) y no van en el aviso "⚠ Equipo".
BITS_APAGADO = APAGADO_SOLICITADO | ESPERA_FIN | ALIMENTACION_LIBERADA
ESPERA_CORTE_MS = 5000  # después de la Q, si el control no cortó la alimentación en 5 s, la RPi se apaga sola
AVISO_RECHAZO_TARDE = (
    "El cambio no se aplicó. La orden se reenvió porque no llegaba la respuesta, y pudo llegar tarde al control. "
    "Siguen los parámetros que se ven en pantalla."
)
BATERIA = "VBAT_MV="  # el firmware clínico manda E OTRO "VBAT_MV=<mV>" cada 1 s
BATERIA_BAJA = "BAT_BAJA="  # desde 0.12.8: E OTRO "BAT_BAJA=1/0", la alarma técnica que decide el control
UMBRAL_BATERIA_MV = 11000  # BATERIA_BAJA_MV de configuracion.h, solo para el log
VERSION_CLINICA = "CLINICO_10MS "  # el firmware clínico avisa su versión al arrancar: E OTRO "CLINICO_10MS 0.12.1-twi"
SUGERENCIA_S = 120  # una sugerencia del módulo de análisis se ve 2 minutos (o hasta la siguiente)
# El contrato UART3 v3 no tiene órdenes de inicio ni de parada: el control ventila desde que se enciende, y para
# detenerlo se abre el interruptor y la pantalla confirma el fin (la F). Estos textos se lo explican al operador.
AYUDA_INICIAR = (
    "El control empieza a ventilar solo al encender el equipo, con la última configuración válida: no hay una "
    "orden de inicio desde la pantalla. Para detener la ventilación, abrí el interruptor del equipo y tocá Detener."
)
AYUDA_DETENER = (
    "Para detener la ventilación, abrí el interruptor del equipo. El control sigue ventilando y pide la "
    "confirmación del fin: entonces este botón la envía."
)
# En la PC (simulación) los botones simulan la acción. El Arduino falso escucha al "banco" en el puerto del enlace + 1
# (arduino_falso.Banco): ABRIR abre el interruptor y ENCENDER vuelve a encender el control después del corte.
BANCO = 1
SIMULA_INICIAR = (
    "Simulación en la PC. En el equipo real, el respirador empieza a ventilar al encenderlo, con la última "
    "configuración válida: no hay una orden de inicio desde la pantalla. En la simulación, el control ya está "
    "ventilando desde que arrancó el banco o el firmware."
)
SIMULA_ENCENDER = (
    SIMULA_INICIAR + "\n\nEl control simulado se apagó con Detener. ¿Lo volvés a encender, como si cerraras el "
    "interruptor y prendieras el equipo?"
)
SIMULA_DETENER = (
    "Simulación en la PC. En el equipo real, esto detiene el respirador: el paciente deja de ser ventilado y el "
    "equipo no vuelve a ventilar hasta que se reinicie. Acá se simula como si abrieras el interruptor: el control "
    "pide la confirmación del fin, la pantalla la manda (la F), el control deja de ventilar y corta la "
    "alimentación. ¿Simulás el fin de la ventilación?"
)
SIMULA_DETENER_SIN_BANCO = (
    "Simulación en la PC. En el equipo real, esto detiene el respirador: abrís el interruptor, el control pide la "
    "confirmación del fin y este botón la manda (la F). Acá no se puede abrir el interruptor del control simulado: "
    "el fin queda en el registro y la F queda pedida, pero el enlace solo la manda cuando el control la pide y el "
    "firmware ignora una F fuera de esa espera, así que el control simulado sigue ventilando. ¿Registrás el fin igual?"
)
SIMULA_SIGUE_VENTILANDO = (
    "Fin registrado. El control simulado sigue ventilando porque nadie abrió el interruptor: la F no sale hasta que "
    "el control pida la confirmación del fin."
)

# Paleta por roles. Fondo oscuro: encandila menos en una sala de internación.
FONDO, SUPERFICIE, TEXTO, TENUE, BORDE, RESALTE = "#101418", "#1b2128", "#e8eef3", "#9aa7b2", "#2c3540", "#ffb300"
CURVAS = {"paw": ("Paw (cmH2O)", "#f2c94c"), "flujo": ("Flujo (L/min)", "#56ccf2"), "vol": ("Vol (mL)", "#6fcf97")}
# Alarmas con color + forma + texto. IEC 60601-1-8 (confirmar con la norma): alta roja titilando a 1,4–2,8 Hz,
# media amarilla a 0,4–0,8 Hz, baja cian fija.
ALARMA = {"A": ("#d32f2f", "#ffffff", "!!!", "ALTA"), "M": ("#f9a825", "#000000", "!!", "MEDIA"), "B": ("#00acc1", "#000000", "!", "BAJA")}  # fmt: skip
HZ_TITILEO = {"A": 2.0, "M": 0.5}
NOMBRE_ALARMA = {
    "PAW_ALTA": "Presión alta",
    "PAW_BAJA": "Presión baja / desconexión",
    "PEEP_BAJA": "PEEP baja",
    "APNEA": "Apnea",
    "VT_ALTO": "Volumen alto",
    "VT_BAJO": "Volumen bajo",
    "FIO2_ALTA": "FiO2 alta",
    "FIO2_BAJA": "FiO2 baja",
    "GAS_FALLA": "Falla de gas",
    "ALIM_FALLA": "Falla de red eléctrica",
    "COM_FALLA": "Falla de comunicación",
    "BAT_BAJA": "Batería baja",
}
NOMBRE_PARAMETRO = {"vt_ml": "Vt", "fr_x10": "FR", "ie_x10": "I:E", "peep_x10": "PEEP", "plim_x10": "Plím", "fio2_pct": "FiO2"}  # fmt: skip

ESTILO = f"""
QWidget {{ background: {FONDO}; color: {TEXTO}; font-size: 16px; }}
QPushButton, QSpinBox, QComboBox {{ background: {SUPERFICIE}; border: 1px solid {BORDE}; border-radius: 6px;
    min-height: 48px; padding: 2px 10px; }}
QPushButton:focus, QSpinBox:focus, QComboBox:focus {{ border: 2px solid {CURVAS["flujo"][1]}; }}
QPushButton:disabled {{ color: {TENUE}; }}
QLabel#nombre {{ color: {TENUE}; }}
QLabel#unidad {{ color: {TENUE}; font-size: 14px; }}
QLabel#valor {{ font-size: 28px; font-weight: 500; }}
QLabel#medida {{ font-size: 22px; font-weight: 500; }}
"""


def fmt(valor: float | None, decimales: int = 0) -> str:
    """Número con coma decimal; «—» si no está disponible (nunca 0)."""
    return "—" if valor is None else f"{valor:.{decimales}f}".replace(".", ",")


def x10(valor: int | None) -> float | None:
    return None if valor is None else valor / 10


class Lector(QObject):
    """Habla con el enlace en un hilo aparte; las señales llevan cada trama y cada resultado al hilo de la pantalla."""

    trama = Signal(str, object)
    descartada = Signal(str, str)
    resultado = Signal(object)  # cómo terminó un cambio de parámetros (enlace.Resultado)

    def __init__(self, puerto: str) -> None:
        super().__init__()
        self.puerto = puerto
        self.cambios = enlace.Cambios(self.resultado.emit)  # sobrevive a las reconexiones: una orden no se pierde
        self.apagado = enlace.Apagado()  # la F y la Q del apagado suave, que pide la pantalla
        self._parar = threading.Event()
        self._hilo = threading.Thread(target=self._correr, daemon=True)

    def pedir_cambio(self, parametros: dict[str, int]) -> None:
        """Desde la pantalla: los seis parámetros a aplicar. El resultado llega por la señal resultado."""
        self.cambios.pedir(parametros)

    def iniciar(self) -> None:
        self._hilo.start()

    def detener(self, espera_s: float = 3.0) -> bool:
        """Corta la lectura y espera al hilo. True si terminó: desde ahí no llega ninguna señal más.

        Hay que llamarlo antes de salir: un hilo que sigue emitiendo mientras Qt se destruye tira abajo Python.
        """
        self._parar.set()
        if self._hilo.is_alive():
            self._hilo.join(espera_s)
        return not self._hilo.is_alive()

    def _correr(self) -> None:
        while not self._parar.is_set():  # si el puerto no abre o el enlace se corta, reintenta cada 1 s
            try:
                for tipo, campos in enlace.tramas(
                    self.puerto,
                    al_descartar=self.descartada.emit,
                    parar=self._parar,
                    cambios=self.cambios,
                    apagado=self.apagado,
                ):
                    self.trama.emit(tipo, campos)
            except serial.SerialException:
                pass
            self.cambios.vencer()  # sin enlace también corre el plazo de un cambio pedido
            self._parar.wait(1)


TALLA_CM = (100, 250)  # el rango de la talla, igual en el diálogo del paciente y en el del Vt
SEXO_CORTO = {"hombre": "H", "mujer": "M"}


def texto_paciente(talla: int, sexo: str) -> str:
    """La línea compacta del paciente, para el botón: «175 cm · H · 70,6 kg» (peso predicho)."""
    return f"{talla} cm · {SEXO_CORTO[sexo]} · {fmt(peso_predicho_kg(talla, sexo), 1)} kg"


class DialogoPaciente(QDialog):
    """Talla y sexo del paciente, con botones grandes para el dedo. Muestra el peso predicho y el Vt sugerido.

    No pide el peso real: la ventilación protectora usa el peso predicho por talla y sexo (PDF, sección 3).
    """

    def __init__(self, talla: int, sexo: str, padre: QWidget | None = None) -> None:
        super().__init__(padre)
        self.setWindowTitle("Paciente")
        self.talla, self.sexo = talla, sexo
        self.etiqueta = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.etiqueta.setObjectName("valor")
        self.menos, self.mas = QPushButton("−"), QPushButton("+")
        for boton, pasos in ((self.menos, -1), (self.mas, 1)):
            boton.setMinimumSize(72, 72)
            boton.setAutoRepeat(True)
            boton.clicked.connect(lambda _=False, p=pasos: self._mover(p))
        fila_talla = QHBoxLayout()
        fila_talla.addWidget(self.menos)
        fila_talla.addWidget(self.etiqueta, 1)
        fila_talla.addWidget(self.mas)
        self.botones_sexo: dict[str, QPushButton] = {}
        grupo = QButtonGroup(self)  # exclusivo: uno de los dos queda marcado
        fila_sexo = QHBoxLayout()
        for valor in SEXO_CORTO:
            boton = QPushButton(valor.capitalize(), checkable=True, checked=valor == sexo)
            boton.setMinimumHeight(72)
            boton.setStyleSheet(f"QPushButton:checked {{ border: 2px solid {RESALTE}; color: {RESALTE}; }}")
            boton.toggled.connect(lambda marcado, v=valor: marcado and self._elegir(v))
            grupo.addButton(boton)
            fila_sexo.addWidget(boton)
            self.botones_sexo[valor] = boton
        self.calculo = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        cancelar, aceptar = QPushButton("Cancelar"), QPushButton("Aceptar")
        cancelar.clicked.connect(self.reject)
        aceptar.clicked.connect(self.accept)
        acciones = QHBoxLayout()
        acciones.addWidget(cancelar)
        acciones.addWidget(aceptar)
        layout = QVBoxLayout(self)
        titulo = QLabel("Talla")
        titulo.setObjectName("nombre")
        layout.addWidget(titulo)
        layout.addLayout(fila_talla)
        titulo = QLabel("Sexo")
        titulo.setObjectName("nombre")
        layout.addWidget(titulo)
        layout.addLayout(fila_sexo)
        layout.addWidget(self.calculo)
        layout.addLayout(acciones)
        self._mover(0)

    def _mover(self, pasos: int) -> None:
        self.talla = min(max(self.talla + pasos, TALLA_CM[0]), TALLA_CM[1])
        self.etiqueta.setText(f"{self.talla} cm")
        self.menos.setEnabled(self.talla > TALLA_CM[0])
        self.mas.setEnabled(self.talla < TALLA_CM[1])
        self._calcular()

    def _elegir(self, sexo: str) -> None:
        self.sexo = sexo
        self._calcular()

    def _calcular(self) -> None:
        peso = fmt(peso_predicho_kg(self.talla, self.sexo), 1)
        self.calculo.setText(f"Peso predicho {peso} kg · Vt sugerido {vt_sugerido_ml(self.talla, self.sexo)} mL")


class DialogoParametro(QDialog):
    """Cambia un parámetro con − y +: solo deja elegir valores en rango y en paso (PDF, sección 1)."""

    def __init__(
        self, campo: str, valor: int, padre: QWidget | None = None, paciente: tuple[int, str] | None = None
    ) -> None:
        """paciente: (talla, sexo) cargados con el botón Paciente, o None. El Vt sugerido sale de ahí."""
        super().__init__(padre)
        self.campo, self.valor, self.paciente = campo, valor, paciente
        self.extra: dict[str, object] = {}  # datos del Vt sugerido para el log, si se usó
        self.setWindowTitle(f"Cambiar {NOMBRE_PARAMETRO[campo]}")
        self.etiqueta = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.etiqueta.setObjectName("valor")
        self.menos, self.mas = QPushButton("−"), QPushButton("+")
        for boton, pasos in ((self.menos, -1), (self.mas, 1)):
            boton.setMinimumSize(72, 72)
            boton.setAutoRepeat(True)
            boton.clicked.connect(lambda _=False, p=pasos: self._mover(p))
        fila = QHBoxLayout()
        fila.addWidget(self.menos)
        fila.addWidget(self.etiqueta, 1)
        fila.addWidget(self.mas)
        cancelar, enviar = QPushButton("Cancelar"), QPushButton("Enviar al control")
        cancelar.clicked.connect(self.reject)
        enviar.clicked.connect(self.accept)
        acciones = QHBoxLayout()
        acciones.addWidget(cancelar)
        acciones.addWidget(enviar)
        layout = QVBoxLayout(self)
        layout.addLayout(fila)
        if campo == "vt_ml":
            self._vt_sugerido(layout)
        layout.addLayout(acciones)
        self._mover(0)

    def _vt_sugerido(self, layout: QVBoxLayout) -> None:
        """PDF, sección 3: talla y sexo del paciente -> peso predicho -> Vt sugerido. El operador lo usa o no."""
        self.sugerencia = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.usar = QPushButton("Usar sugerido")
        self.usar.setMinimumHeight(72)
        self.usar.clicked.connect(self._usar_sugerido)
        if self.paciente is None:
            self.sugerencia.setText("Cargá el paciente para ver la sugerencia")
            self.usar.setEnabled(False)
        else:
            talla, sexo = self.paciente
            peso = fmt(peso_predicho_kg(talla, sexo), 1)
            self.sugerencia.setText(f"Sugerido: {vt_sugerido_ml(talla, sexo)} mL (6 mL/kg × {peso} kg)")
        layout.addWidget(self.sugerencia)
        layout.addWidget(self.usar)

    def _usar_sugerido(self) -> None:
        if self.paciente is None:
            return
        self.valor = vt_sugerido_ml(*self.paciente)
        self.extra = {"usado": True}
        self._mover(0)

    def _mover(self, pasos: int) -> None:
        minimo, maximo, paso, _, _ = PARAMETROS[self.campo]
        self.valor = min(max(self.valor + pasos * paso, minimo), maximo)
        self.etiqueta.setText(a_pantalla(self.campo, self.valor))
        self.menos.setEnabled(self.valor > minimo)
        self.mas.setEnabled(self.valor < maximo)

    def accept(self) -> None:
        if self.extra and self.paciente is not None:
            self.extra = detalle_vt(*self.paciente, self.valor)
        super().accept()


class Ventana(QMainWindow):
    sugerencia = Signal(object)  # desde el hilo de la API de análisis: se muestra en el hilo de la pantalla

    def __init__(
        self,
        registro: Registro,
        sonido: Sonido,
        puerto: str,
        hay_sonido: bool = True,
        *,
        enviar_cambio: Callable[[dict[str, int]], None],
        apagado: enlace.Apagado,
        apagar_sistema: Callable[[], None] = lambda: None,
        curvas: RegistroCurvas | None = None,
        analisis: EstadoAnalisis | None = None,
        simulacion: bool = False,
    ) -> None:
        """enviar_cambio: Lector.pedir_cambio; el resultado vuelve por resultado_cambio(). apagado: Lector.apagado.

        apagar_sistema apaga la RPi si el control no corta la alimentación. Por defecto no hace nada (las pruebas
        nunca apagan la máquina): main() pasa apagar_sistema_operativo. curvas guarda las T y R en CSV y analisis
        es lo que ve la API de análisis; los dos son opcionales (main() los crea). simulacion: corre en la PC
        (es_simulacion), y entonces Iniciar y Detener simulan la acción en vez de solo explicarla.
        """
        super().__init__()
        self.registro, self.sonido, self.puerto, self.hay_sonido = registro, sonido, puerto, hay_sonido
        self.registro_curvas, self.analisis = curvas, analisis
        self.ultimos_limites: dict[str, dict[str, object]] = {}  # código -> última L (valor y límite del control)
        self.texto_sugerencia, self.sugerencia_hasta = "", 0.0
        self.fin_confirmado = False  # el operador confirmó el fin de la ventilación (la F)
        self.esperando_fin = False  # el control espera esa confirmación (bits 3 y 4 del S)
        self.simulacion = simulacion
        self.fin_simulado = False  # simulación: el operador ya confirmó el fin y el banco abrió el interruptor
        self.talla, self.sexo = 170, "hombre"  # del paciente: solo los carga el botón Paciente; de ahí sale el Vt
        self.paciente_cargado = False  # sugerido. Hasta cargarlo, el diálogo del Vt no sugiere nada
        self.enviar_cambio = enviar_cambio
        self.apagado, self.apagar_sistema = apagado, apagar_sistema
        self.apagando = False  # el control pidió apagar (bit 3 del estado del equipo)
        self.pendiente: dict[str, object] | None = None  # el detalle del cambio que espera respuesta del control
        self.pedido_en: tuple[datetime, int | None] | None = None  # fecha y tick del pedido, para el log
        self.alarmas = Alarmas()
        self.parametros: dict[str, int] = {}  # los aplicados, según el último S, K, N o P del control
        self.ultimo_tick: int | None = None
        self.ultima_trama = 0.0  # cualquier trama: hay enlace
        self.ultima_t = 0.0  # una T: hay medidas
        self.datos: str | None = None  # MEDIDAS, ENLACE o NADA
        self.firmware = "—"
        self.evento = ""
        self.equipo = 0  # bits del estado del equipo del último S
        self.ventilacion_iniciada = False  # INICIO_VENTILACION ya quedó en el registro
        self.bateria_mv: int | None = None
        self.x: deque[float] = deque(maxlen=VENTANA_S * 25)
        self.y = {clave: deque(maxlen=VENTANA_S * 25) for clave in CURVAS}
        self.setWindowTitle("Respirador · procesamiento")
        self.setMinimumSize(800, 480)

        # Arriba: la franja de alarmas (color según la prioridad) y el estado del enlace, siempre visibles.
        self.banner = QPushButton()
        self.banner.clicked.connect(self._lista_alarmas)
        # El texto se corta al final si no entra (lo importante va primero): nunca ensancha la ventana.
        self.banner.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.estado_enlace = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.estado_enlace.setMinimumWidth(200)
        arriba = QHBoxLayout()
        arriba.addWidget(self.banner, 1)
        arriba.addWidget(self.estado_enlace)
        # Avisos y apagado suave: arriba de las curvas, para no quitarles alto a las columnas de los costados.
        self.aviso = QLabel(wordWrap=True)
        self.aviso.setStyleSheet(f"color: {RESALTE};")
        self.texto_apagado = QLabel(wordWrap=True)
        fila_apagado = QHBoxLayout()
        fila_apagado.setContentsMargins(0, 0, 0, 0)  # es una fila más de la ventana, sin marco propio
        fila_apagado.addWidget(self.texto_apagado, 1)
        self.panel_apagado = QWidget()
        self.panel_apagado.setLayout(fila_apagado)
        self.panel_apagado.setStyleSheet(f"color: {RESALTE}; font-weight: 500;")
        self.panel_apagado.hide()

        # Centro: las curvas de presión, flujo y volumen, apiladas.
        pg.setConfigOptions(background=FONDO, foreground=TENUE, antialias=False)
        self.lienzo = pg.GraphicsLayoutWidget()
        self.graficos, self.curvas = {}, {}
        for fila, (clave, (titulo, color)) in enumerate(CURVAS.items()):
            g = self.lienzo.addPlot(row=fila, col=0)
            # Los títulos largos van en dos líneas: con 480 px de alto no entran en una y se pisan con el de al lado.
            g.setLabel("left", titulo.replace(" ", "<br>", 1) if len(titulo) > 9 else titulo)
            g.showGrid(x=True, y=True, alpha=0.15)
            g.setMouseEnabled(x=False, y=False)  # pantalla táctil: que un toque no mueva las curvas
            g.setMenuEnabled(False)
            g.hideButtons()
            if self.graficos:
                g.setXLink(self.graficos["paw"])
            self.graficos[clave] = g
            self.curvas[clave] = g.plot(pen=pg.mkPen(color, width=2))
        self.linea_plim = pg.InfiniteLine(angle=0, pen=pg.mkPen(RESALTE, style=Qt.PenStyle.DashLine))
        self.graficos["paw"].addItem(self.linea_plim)
        self.linea_plim.hide()
        columna_curvas = QVBoxLayout()
        columna_curvas.setContentsMargins(0, 0, 0, 0)
        columna_curvas.addWidget(self.aviso)
        columna_curvas.addWidget(self.panel_apagado)
        columna_curvas.addWidget(self.lienzo, 1)

        # Izquierda: los valores medidos, uno por fila (nombre a la izquierda, número a la derecha).
        self.valores: dict[str, QLabel] = {}
        grilla = QGridLayout()
        grilla.setContentsMargins(0, 0, 0, 0)
        grilla.setVerticalSpacing(0)
        medidas = {
            "Ppico": "Ppico (cmH2O)",
            "Meseta": "Meseta (cmH2O)",
            "PEEP": "PEEP (cmH2O)",
            "VTi": "VTi (mL)",
            "VTe": "VTe (mL)",
            "FR": "FR (rpm)",
            "Vol. min.": "Vol. min. (L/min)",
            "FiO2": "FiO2 (%)",
            "ΔP": "ΔP (cmH2O)",
            "Consumo O2": "Cons. O2 (L/min)",
        }
        for i, (clave, texto) in enumerate(medidas.items()):
            etiqueta, valor = QLabel(texto), QLabel("—")
            etiqueta.setObjectName("unidad")
            valor.setObjectName("medida")
            grilla.addWidget(etiqueta, i, 0)
            grilla.addWidget(valor, i, 1, alignment=Qt.AlignmentFlag.AlignRight)
            self.valores[clave] = valor
        grilla.setRowStretch(len(medidas), 1)  # lo que sobra va abajo: los valores quedan juntos arriba
        self.columna_valores = QWidget()
        self.columna_valores.setLayout(grilla)

        # Derecha: los comandos de acción.
        self.boton_paciente = QPushButton("Paciente")
        self.boton_paciente.clicked.connect(self._paciente)
        self.boton_iniciar = QPushButton("Iniciar")
        self.boton_iniciar.clicked.connect(self._iniciar)
        self.boton_detener = QPushButton("Detener")
        self.boton_detener.clicked.connect(self._detener)
        self.boton_silencio = QPushButton("Silenciar 2 min")
        self.boton_silencio.setToolTip("Calla el parlante de la pantalla 2 minutos. Las alarmas se siguen viendo.")
        self.boton_silencio.clicked.connect(self._silenciar)
        self.boton_limites = QPushButton("Límites de alarma")
        self.boton_limites.clicked.connect(self._lista_limites)
        comandos = QVBoxLayout()
        comandos.setContentsMargins(0, 0, 0, 0)
        for boton in (
            self.boton_paciente, self.boton_iniciar, self.boton_detener, self.boton_silencio, self.boton_limites
        ):
            comandos.addWidget(boton)
        comandos.addStretch(1)
        self.columna_comandos = QWidget()
        self.columna_comandos.setLayout(comandos)

        centro = QHBoxLayout()
        centro.addWidget(self.columna_valores)
        centro.addLayout(columna_curvas, 1)
        centro.addWidget(self.columna_comandos)

        # Abajo: los parámetros vigentes (tocar, cambiar y confirmar) y la línea de estado.
        self.botones: dict[str, QPushButton] = {}
        fila_parametros = QHBoxLayout()
        for campo in PARAMETROS:
            boton = QPushButton()
            boton.setMinimumHeight(64)
            boton.clicked.connect(lambda _=False, c=campo: self._cambiar(c))
            fila_parametros.addWidget(boton)
            self.botones[campo] = boton
        self.estado = QLabel()
        self.estado.setObjectName("nombre")

        layout = QVBoxLayout()
        layout.addLayout(arriba)
        layout.addLayout(centro, 1)
        layout.addLayout(fila_parametros)
        layout.addWidget(self.estado)
        cuerpo = QWidget()
        cuerpo.setLayout(layout)
        self.setCentralWidget(cuerpo)
        self.sugerencia.connect(self.mostrar_sugerencia)

        self._corte = QTimer(self, singleShot=True, interval=ESPERA_CORTE_MS)
        self._corte.timeout.connect(self._sin_corte)
        self.reloj = QTimer(self, interval=250)  # vigila el enlace y hace titilar las alarmas
        self.reloj.timeout.connect(self._vigilar)
        self.reloj.start()
        self._pintar_parametros()
        self._vigilar()

    # ---------------------------------------------------------------- tramas del control
    def recibir(self, tipo: str, c: dict[str, object]) -> None:
        self.ultima_trama = time.monotonic()
        if isinstance(c.get("tick"), int):
            self.ultimo_tick = c["tick"]
        if tipo == "T":
            self.ultima_t = self.ultima_trama
            self._curvas(c)
            if self.registro_curvas is not None:
                fila = self.registro_curvas.muestra(c)
                if self.analisis is not None:
                    self.analisis.agregar_muestra(fila)
        elif tipo == "R":
            self._medidos(c)
            if self.registro_curvas is not None:
                fila = self.registro_curvas.ciclo(c)
                if self.analisis is not None:
                    self.analisis.actualizar(ultimo_ciclo=fila)
        elif tipo in ("P", "S", "K", "N"):  # los parámetros que el control tiene aplicados
            self.parametros = {campo: c[campo] for campo in PARAMETROS}
            self._pintar_parametros()
            if self.analisis is not None:
                self.analisis.actualizar(parametros=dict(self.parametros))
            if tipo == "S":
                self._estado_del_control(c)
        elif tipo == "L":
            self.alarmas.procesar(c)
            self.ultimos_limites[str(c["codigo"])] = c
            self.registro.alarma(c)
            self.sonido.actualizar(prioridad_sonora(self.alarmas))
            self._pintar_alarmas()
        elif tipo == "E":
            self.registro.evento(c)
            texto = str(c["texto"])
            if c["codigo"] == "OTRO" and texto.startswith(BATERIA) and texto.removeprefix(BATERIA).isdigit():
                self.bateria_mv = int(texto.removeprefix(BATERIA))  # va aparte: cada 1 s taparía los eventos
                return
            if c["codigo"] == "OTRO" and texto in (BATERIA_BAJA + "1", BATERIA_BAJA + "0"):
                self._bateria_baja(int(c["tick"]), texto.endswith("1"))
            self.evento = f"{c['codigo']}: {c['texto']} (tick {c['tick']})"
            if c["codigo"] == "OTRO" and str(c["texto"]).startswith(VERSION_CLINICA):
                self.firmware = str(c["texto"]).removeprefix(VERSION_CLINICA)
                if self.analisis is not None:
                    self.analisis.actualizar(firmware=self.firmware)

    def _bateria_baja(self, tick: int, activa: bool) -> None:
        """The controller's technical low-battery alarm, shown and logged like an L of medium priority."""
        alarma = {"tick": tick, "codigo": "BAT_BAJA", "prioridad": "M", "estado": 1 if activa else 0,
                  "valor": self.bateria_mv, "limite": UMBRAL_BATERIA_MV}  # fmt: skip
        self.alarmas.procesar(alarma)
        self.registro.alarma(alarma)
        self.sonido.actualizar(prioridad_sonora(self.alarmas))
        self._pintar_alarmas()

    def _estado_del_control(self, s: dict[str, object]) -> None:
        """Lo que el S cuenta además de los parámetros: las alarmas activas y el estado del equipo."""
        if not self.ventilacion_iniciada and not int(s["equipo"]) & APAGADO_SOLICITADO:
            # The controller ventilates from the moment the switch closes; the first S is when we learn it.
            self.ventilacion_iniciada = True
            detalle = {"motivo": "primer S del control ventilando (ventila desde que se cierra el interruptor)"}
            self.registro.escribir(self.ultimo_tick, "control", "usuario", "INICIO_VENTILACION", detalle=detalle)
        corregidas = self.alarmas.con_mascara(int(s["alarmas"]))
        for codigo, estado in corregidas:
            detalle = {"codigo": codigo, "motivo": "la máscara del S no coincide con las tramas L recibidas"}
            self.registro.escribir(
                self.ultimo_tick, "procesamiento", "tecnico", "ALARMA_SIN_HISTORIAL", estado, detalle
            )
        if corregidas:
            self.sonido.actualizar(prioridad_sonora(self.alarmas))
            self._pintar_alarmas()
        self._seguir_apagado(int(s["equipo"]))
        if int(s["equipo"]) != self.equipo:
            self.equipo = int(s["equipo"])
            detalle = {"bits": self.equipo, "activos": [n for b, n in enumerate(EQUIPO) if self.equipo >> b & 1]}
            self.registro.escribir(self.ultimo_tick, "control", "tecnico", "ESTADO_EQUIPO", detalle=detalle)

    def _seguir_apagado(self, equipo: int) -> None:
        """El apagado suave, según los bits 3 y 4 del S (protecciones_equipo.cpp del firmware).

        Con el 3 y el 4 (abrieron el interruptor ventilando) el operador tiene que confirmar el fin de la
        ventilación con Detener: eso manda la F. Con el 3 sin el 4, la RPi cierra el registro, lo fuerza al disco y
        recién después pide la Q, porque con la Q el control corta la alimentación. Sin el 3 (volvieron a cerrar el
        interruptor) se cancela y el registro sigue en el mismo archivo.
        """
        if not equipo & APAGADO_SOLICITADO:
            if self.apagando:
                self.apagando = False
                self._corte.stop()
                self.registro.reabrir()
                if self.registro_curvas is not None:
                    self.registro_curvas.reabrir()
                self.registro.escribir(self.ultimo_tick, "procesamiento", "tecnico", "APAGADO_CANCELADO")
                self.panel_apagado.hide()
                self.fin_confirmado = False
                self._pintar_detener()
                self._pintar_parametros()
            return
        if not self.apagando:
            self.apagando = True
            self.fin_confirmado = False
            self.panel_apagado.show()
            self._pintar_parametros()
        if equipo & ESPERA_FIN:
            self._pintar_detener(espera=True)
            if self.fin_simulado and not self.fin_confirmado:  # ya lo confirmó al tocar Detener: sale la F
                self.fin_simulado = False
                self._mandar_fin()
            if not self.fin_confirmado:
                self.texto_apagado.setText("Interruptor abierto ventilando: para apagar, tocá Detener y confirmá.")
            return
        self._pintar_detener()
        if not self.registro.cerrado:
            self.registro.escribir(self.ultimo_tick, "procesamiento", "tecnico", "APAGADO")
            self.registro.cerrar()
            if self.registro_curvas is not None:
                self.registro_curvas.cerrar()
            getattr(os, "sync", lambda: None)()  # que el registro quede en la tarjeta antes del corte
            self.apagado.pedir_apagado()
            self._corte.start()
            self.texto_apagado.setText("Apagando: registro cerrado, esperando el corte del control…")

    def _pintar_detener(self, espera: bool = False) -> None:
        """Detener se resalta cuando el control espera la confirmación del fin, y se apaga una vez confirmado."""
        self.esperando_fin = espera
        self.boton_detener.setEnabled(not self.fin_confirmado)
        self.boton_detener.setStyleSheet(f"border: 2px solid {RESALTE}; color: {RESALTE};" if espera else "")

    def _iniciar(self) -> None:
        if not self.simulacion:
            QMessageBox.information(self, "Iniciar", AYUDA_INICIAR)
            return
        if not (self.apagando and pedir_al_banco(self.puerto, "")):  # solo se ofrece con el control simulado apagado
            QMessageBox.information(self, "Iniciar (simulación)", SIMULA_INICIAR)
            return
        if QMessageBox.question(self, "Iniciar (simulación)", SIMULA_ENCENDER) == QMessageBox.StandardButton.Yes:
            pedir_al_banco(self.puerto, "ENCENDER")  # el control vuelve a empezar: el S sin el bit 3 cancela el apagado

    def _detener(self) -> None:
        """Con el control esperando el fin (bits 3 y 4 del S), confirma y manda la F; si no, explica qué hacer."""
        if not self.esperando_fin:
            if self.simulacion:
                self._detener_simulado()
                return
            QMessageBox.information(self, "Detener", AYUDA_DETENER)
            return
        self._confirmar_fin()

    def _detener_simulado(self) -> None:
        """En la PC: con el Arduino falso, el banco abre el interruptor y el fin se confirma recién cuando el control
        lo pide (_seguir_apagado). Sin él (el firmware real en la PC tiene el interruptor fijo), solo se registra.
        """
        if self.fin_simulado or self.fin_confirmado:
            return
        hay_banco = pedir_al_banco(self.puerto, "")
        pregunta = SIMULA_DETENER if hay_banco else SIMULA_DETENER_SIN_BANCO
        if QMessageBox.question(self, "Detener (simulación)", pregunta) != QMessageBox.StandardButton.Yes:
            return
        if hay_banco and pedir_al_banco(self.puerto, "ABRIR"):
            self.fin_simulado = True
            self.texto_apagado.setText("Simulación: se abrió el interruptor, esperando que el control pida el fin…")
            self.panel_apagado.show()
            return
        self.registro.escribir(self.ultimo_tick, "procesamiento", "usuario", "FIN_VENTILACION")
        self.apagado.pedir_fin()  # el enlace la manda solo si el control la pide (bits 3 y 4 del S)
        QMessageBox.information(self, "Detener (simulación)", SIMULA_SIGUE_VENTILANDO)

    def _confirmar_fin(self) -> None:
        pregunta = (
            "El respirador deja de ventilar al paciente y no vuelve a ventilar hasta que se reinicie el equipo. "
            "¿Confirmás el fin de la ventilación?"
        )
        if QMessageBox.question(self, "Fin de la ventilación", pregunta) != QMessageBox.StandardButton.Yes:
            return
        self._mandar_fin()

    def _mandar_fin(self) -> None:
        self.registro.escribir(self.ultimo_tick, "procesamiento", "usuario", "FIN_VENTILACION")
        self.apagado.pedir_fin()
        self.fin_confirmado = True
        self.boton_detener.setEnabled(False)
        self.texto_apagado.setText("Fin confirmado: esperando que el control lo tome…")

    def _sin_corte(self) -> None:
        """Pasaron 5 s desde la Q y la RPi sigue prendida: el control no cortó. Se apaga sola."""
        self.apagar_sistema()

    def descartada(self, linea: str, motivo: str) -> None:
        self.registro.escribir(self.ultimo_tick, "procesamiento", "tecnico", "TRAMA_INVALIDA", detalle={"linea": linea, "motivo": motivo})  # fmt: skip

    def _curvas(self, c: dict[str, object]) -> None:
        x = c["tick"] / 100
        if self.x and x < self.x[-1]:  # el control se reinició (el tick volvió a 0)
            self._vaciar_curvas()
        self.x.append(x)
        for clave, campo, escala in (("paw", "paw_x10", 10), ("flujo", "flujo_x10", 10), ("vol", "vol_ml", 1)):
            self.y[clave].append(math.nan if c[campo] is None else c[campo] / escala)
            self.curvas[clave].setData(list(self.x), list(self.y[clave]), connect="finite")
        self.graficos["paw"].setXRange(x - VENTANA_S, x, padding=0)

    def _medidos(self, r: dict[str, object]) -> None:
        dp, consumo = driving_pressure_cmh2o(r), consumo_o2_lmin(r)
        textos = {
            "Ppico": fmt(x10(r["ppico_x10"]), 1),
            "Meseta": fmt(x10(r["pmeseta_x10"]), 1),
            "PEEP": fmt(x10(r["peep_x10"]), 1),
            "VTi": fmt(r["vti_ml"]),
            "VTe": fmt(r["vte_ml"]),
            "FR": fmt(x10(r["fr_x10"]), 1),
            "Vol. min.": fmt(volumen_minuto_lmin(r), 1),
            "FiO2": fmt(r["fio2_pct"]),
            "ΔP": fmt(dp, 1),
            "Consumo O2": fmt(consumo, 1),
        }
        for nombre, texto in textos.items():
            self.valores[nombre].setText(texto)
        # Se resaltan, pero no son alarmas (PDF, sección 4): color + marca ▲.
        for nombre, valor, limite in (("ΔP", dp, DP_RESALTAR_CMH2O), ("Consumo O2", consumo, CONSUMO_RESALTAR_LMIN)):
            alto = valor is not None and valor > limite
            self.valores[nombre].setStyleSheet(f"color: {RESALTE};" if alto else "")
            if alto:
                self.valores[nombre].setText(f"{textos[nombre]} ▲")

    # ---------------------------------------------------------------- pintar
    def _pintar_parametros(self) -> None:
        habilitar = (
            bool(self.parametros) and self.datos in (MEDIDAS, ENLACE) and self.pendiente is None and not self.apagando
        )
        for campo, boton in self.botones.items():
            valor = self.parametros.get(campo)
            boton.setText(f"{NOMBRE_PARAMETRO[campo]}\n{'—' if valor is None else a_pantalla(campo, valor)}")
            boton.setEnabled(habilitar)
        if "plim_x10" in self.parametros:
            plim = self.parametros["plim_x10"] / 10
            self.linea_plim.setPos(plim)
            self.linea_plim.show()
            self.graficos["paw"].setYRange(-5, max(40, plim + 10), padding=0)
        if "vt_ml" in self.parametros:
            self.graficos["vol"].setYRange(0, max(600, self.parametros["vt_ml"] * 1.5), padding=0)

    def _pintar_alarmas(self) -> None:
        lista = self.alarmas.por_prioridad()
        if self.analisis is not None:
            vigentes = [{"codigo": a["codigo"], "prioridad": a["prioridad"], "tick": a["tick"]} for a in lista]
            self.analisis.actualizar(alarmas=vigentes, tick=self.ultimo_tick)
        avisos = [aviso_plim(self.alarmas.activas())]
        if self.pendiente is not None:
            avisos.append("Esperando que el control confirme el cambio…")
        if self.equipo and self.datos in (MEDIDAS, ENLACE):
            fallas = [n for b, n in enumerate(EQUIPO) if (self.equipo & ~BITS_APAGADO) >> b & 1]
            if fallas:
                avisos.append("⚠ Equipo: " + ", ".join(fallas))
        # En la RPi, que nunca pase desapercibido: las alarmas no van a sonar. En la PC no hay buzzer por diseño.
        if not self.hay_sonido and not self.simulacion:
            avisos.append("⚠ Sin sonido de alarma: no hay PWM (¿fuera de la RPi o falta el overlay?)")
        ahora = time.monotonic()
        if self.texto_sugerencia and ahora < self.sugerencia_hasta:
            avisos.append(self.texto_sugerencia)
        self.aviso.setText("\n".join(a for a in avisos if a))
        self.aviso.setVisible(bool(self.aviso.text()))
        self.boton_silencio.setEnabled(any(not self.alarmas.silenciada(c, ahora) for c in self.alarmas.vigentes))
        if not lista:
            self.banner.setText("Sin alarmas")
            self.banner.setStyleSheet(f"color: {TENUE};")
            return
        a = lista[0]
        fondo, letra, simbolo, prioridad = ALARMA[str(a["prioridad"])]
        texto = f"{simbolo}  {NOMBRE_ALARMA[str(a['codigo'])]}"  # lo importante primero: si no entra, se corta el final
        if self.alarmas.silenciada(str(a["codigo"]), ahora):
            texto += " · silenciada"
        if a.get("sin_historial"):
            texto += " · sin historial"
        texto += f" · prioridad {prioridad}"
        if len(lista) > 1:
            texto += f"   (+{len(lista) - 1} más)"
        self.banner.setText(texto)
        hz = HZ_TITILEO.get(str(a["prioridad"]))
        encendido = hz is None or int(ahora * hz * 2) % 2 == 0
        estilo = "text-align: left; padding-left: 10px; font-size: 20px; font-weight: 500;"
        if encendido:
            self.banner.setStyleSheet(f"background: {fondo}; color: {letra}; {estilo}")
        else:  # titila solo el fondo: el texto se sigue leyendo
            self.banner.setStyleSheet(f"color: {fondo}; {estilo}")

    def _pintar_enlace(self) -> None:
        if self.datos == MEDIDAS:
            self.estado_enlace.setText("● Recibiendo datos")
            self.estado_enlace.setStyleSheet(f"color: {CURVAS['vol'][1]};")
        elif self.datos == ENLACE:
            self.estado_enlace.setText("● Enlace, sin medidas")
            self.estado_enlace.setStyleSheet(f"color: {RESALTE};")
        else:
            self.estado_enlace.setText("✕ SIN DATOS DEL CONTROL")
            self.estado_enlace.setStyleSheet(f"background: {ALARMA['A'][0]}; color: #ffffff; font-weight: 500;")
        tick = "—" if self.ultimo_tick is None else self.ultimo_tick
        evento = f"  ·  {self.evento}" if self.evento else ""
        bateria = "" if self.bateria_mv is None else f"  ·  batería {fmt(self.bateria_mv / 1000, 1)} V"
        self.estado.setText(f"{self.puerto}  ·  fw {self.firmware}  ·  tick {tick}{bateria}{evento}")

    def _vigilar(self) -> None:
        """Cada 250 ms. Sin T por más de 1 s no se muestran medidas viejas (pantalla segura), aunque sigan
        llegando S: el S dice que hay enlace, no que haya curvas ni resúmenes nuevos."""
        ahora = time.monotonic()
        if ahora - self.ultima_trama >= SIN_DATOS_S:
            datos = NADA
        else:
            datos = MEDIDAS if ahora - self.ultima_t < SIN_DATOS_S else ENLACE
        if datos != self.datos:
            self.datos = datos
            self.registro.escribir(self.ultimo_tick, "procesamiento", "tecnico", CODIGO_DATOS[datos])
            if datos != MEDIDAS:
                self._vaciar_curvas()
                for valor in self.valores.values():
                    valor.setText("—")
                    valor.setStyleSheet("")
            self._pintar_parametros()
        # Un silencio que vence vuelve a sonar sin esperar a que llegue una trama.
        self.sonido.actualizar(prioridad_sonora(self.alarmas))
        self._pintar_enlace()
        self._pintar_alarmas()

    def _vaciar_curvas(self) -> None:
        self.x.clear()
        for clave, datos in self.y.items():
            datos.clear()
            self.curvas[clave].setData([], [])

    # ---------------------------------------------------------------- acciones del operador
    def _lista_alarmas(self) -> None:
        lineas = [
            f"{ALARMA[str(a['prioridad'])][2]} {NOMBRE_ALARMA[str(a['codigo'])]} ({a['codigo']})"
            + (" · activa desde antes de conectar, sin historial" if a["tick"] is None else f" · tick {a['tick']}")
            + (" · silenciada" if a["estado"] == SILENCIADA else "")
            for a in self.alarmas.por_prioridad()
        ]
        QMessageBox.information(self, "Alarmas vigentes", "\n".join(lineas) or "Sin alarmas")

    def _lista_limites(self) -> None:
        """Cuándo dispara cada alarma con los parámetros aplicados, y el último límite que informó el control."""
        filas = []
        for codigo, regla in reglas(self.parametros).items():
            ultima = self.ultimos_limites.get(codigo)
            informado = "" if ultima is None else f"  [última L: valor {ultima['valor']}, límite {ultima['limite']}]"
            filas.append(f"• {NOMBRE_ALARMA[codigo]}: {regla}{informado}")
        texto = (
            "Los límites los fija el control a partir de los parámetros aplicados; se mueven cambiando Plím, PEEP, "
            "Vt o FiO2. El contrato con el control no permite editarlos desde la pantalla.\n\n" + "\n".join(filas)
        )
        QMessageBox.information(self, "Límites de alarma", texto)

    def mostrar_sugerencia(self, s: dict[str, object]) -> None:
        """Una sugerencia del módulo de análisis: se muestra y se registra. Nunca se aplica sola."""
        cambios = ", ".join(f"{NOMBRE_PARAMETRO[c]} {a_pantalla(c, v)}" for c, v in dict(s["parametros"]).items())
        self.texto_sugerencia = f"💡 Sugerencia de {s['origen']}: {s['texto']}" + (f" ({cambios})" if cambios else "")
        self.sugerencia_hasta = time.monotonic() + SUGERENCIA_S
        self.registro.escribir(self.ultimo_tick, "procesamiento", "tecnico", "SUGERENCIA_ANALISIS", detalle=s)
        self._pintar_alarmas()

    def _silenciar(self) -> None:
        """Calla el parlante de la RPi 2 minutos para las alarmas que ya sonaban; no toca el buzzer del Uno."""
        codigos = self.alarmas.silenciar(time.monotonic())
        detalle = {"codigos": codigos, "duracion_s": SILENCIO_S}
        self.registro.escribir(self.ultimo_tick, "procesamiento", "usuario", "SILENCIO_ALARMA", detalle=detalle)
        self.sonido.actualizar(prioridad_sonora(self.alarmas))
        self._pintar_alarmas()

    def _cambiar(self, campo: str) -> None:
        paciente = (self.talla, self.sexo) if self.paciente_cargado else None
        dialogo = DialogoParametro(campo, self.parametros[campo], self, paciente)
        if dialogo.exec() and dialogo.valor != self.parametros[campo]:
            self.solicitar_cambio({campo: dialogo.valor}, dialogo.extra)

    def _paciente(self) -> None:
        dialogo = DialogoPaciente(self.talla, self.sexo, self)
        if dialogo.exec():
            self.guardar_paciente(dialogo.talla, dialogo.sexo)

    def guardar_paciente(self, talla: int, sexo: str) -> None:
        """Guarda talla y sexo, los muestra en el botón Paciente y los registra (DATOS_PACIENTE) si cambiaron."""
        if self.paciente_cargado and (talla, sexo) == (self.talla, self.sexo):
            return
        self.talla, self.sexo, self.paciente_cargado = talla, sexo, True
        self.boton_paciente.setText(f"Paciente\n{texto_paciente(talla, sexo)}")
        detalle = {"talla_cm": talla, "sexo": sexo, "peso_predicho_kg": round(peso_predicho_kg(talla, sexo), 1)}
        self.registro.escribir(self.ultimo_tick, "procesamiento", "usuario", "DATOS_PACIENTE", detalle=detalle)

    def solicitar_cambio(self, nuevos: dict[str, int], extra: dict[str, object]) -> dict[str, object] | None:
        """Valida, pide la confirmación del Plím > 35 si hace falta y manda el cambio al control.

        Devuelve el detalle para el log, o None si no se mandó. Se registra recién cuando el control lo confirma,
        pero con la fecha y el tick de ahora: comparar_logs.py empareja la P del banco con el momento del pedido.
        """
        if self.pendiente is not None:  # de a un cambio: el anterior todavía no tiene respuesta
            return None
        try:
            detalle = validar_cambio(self.parametros, nuevos)
        except FaltaConfirmacion as e:
            pregunta = f"{e}: supera 35 cmH2O. ¿Confirmás el cambio?"
            if QMessageBox.question(self, "Confirmar Plím", pregunta) != QMessageBox.StandardButton.Yes:
                return None
            detalle = validar_cambio(self.parametros, nuevos, plim_confirmado=True)
        except ValueError as e:
            QMessageBox.warning(self, "Valor no válido", str(e))
            return None
        detalle |= extra
        self.pendiente = detalle
        self.pedido_en = (datetime.now(), self.ultimo_tick)
        self.enviar_cambio({**self.parametros, **nuevos})
        self._pintar_parametros()
        self._pintar_alarmas()
        return detalle

    def resultado_cambio(self, r: enlace.Resultado) -> None:
        """La respuesta del control (o su falta) al cambio pendiente. En pantalla quedan siempre los aplicados."""
        detalle, self.pendiente = self.pendiente or {}, None
        (fecha, tick), self.pedido_en = self.pedido_en or (None, self.ultimo_tick), None
        if r.estado == enlace.ACEPTADO:
            self.registro.cambio_parametro(tick, detalle, fecha)
        else:
            self.registro.escribir(tick, "procesamiento", "usuario", "CAMBIO_NO_CONFIRMADO", r.estado, detalle, fecha)
            aviso = AVISO_RECHAZO_TARDE if r.estado == enlace.RECHAZADO and r.reenviada else AVISO_CAMBIO[r.estado]
            QMessageBox.warning(self, "Cambio no aplicado", aviso)
        self._pintar_parametros()
        self._pintar_alarmas()

    def closeEvent(self, evento: object) -> None:
        self.sonido.cerrar()
        self.registro.cerrar()
        if self.registro_curvas is not None:
            self.registro_curvas.cerrar()
        super().closeEvent(evento)


def apagar_sistema_operativo() -> None:
    """Apaga Linux (systemd). Solo en la RPi: en otro sistema no hace nada."""
    if sys.platform.startswith("linux"):
        subprocess.run(["systemctl", "poweroff"], check=False)


def en_raspberry() -> bool:
    try:
        return "Raspberry Pi" in Path("/proc/device-tree/model").read_text(encoding="ascii", errors="ignore")
    except OSError:
        return False


def es_simulacion(puerto: str) -> bool:
    """Simulación: fuera de la RPi, o con el Arduino falso o el firmware en la PC (socket://)."""
    return puerto.startswith("socket://") or not en_raspberry()


def pedir_al_banco(puerto: str, orden: str) -> bool:
    """Le manda una orden (ABRIR o ENCENDER) al banco del Arduino falso, en el puerto del enlace + 1. True si contestó
    OK. Con la orden vacía solo prueba si el banco está. Siempre False si el puerto no es socket://."""
    if not puerto.startswith("socket://"):
        return False
    try:
        url = urlsplit(puerto)
        with socket.create_connection((url.hostname, url.port + BANCO), timeout=0.5) as banco:
            if not orden:
                return True
            banco.sendall(f"{orden}\n".encode())
            return banco.recv(16).startswith(b"OK")
    except (OSError, TypeError, ValueError):  # sin banco, o un puerto sin host o sin número
        return False


def silencio(_encendido: bool) -> None:
    """Salida de sonido fuera de la RPi (o sin el overlay de PWM)."""


def main() -> None:
    ap = argparse.ArgumentParser(description="Interfaz del respirador (módulo de procesamiento).")
    ap.add_argument("--puerto", default="/dev/serial0", help="/dev/serial0, COM3 o socket://127.0.0.1:7000")
    ap.add_argument("--usuario", default="operador", help="quién opera, para el log")
    ap.add_argument("--registros", type=Path, default=Path(__file__).parent / "registros")
    ap.add_argument("--pantalla-completa", action="store_true")
    ap.add_argument("--puerto-api", type=int, default=PUERTO_API, help="API local de análisis (127.0.0.1)")
    ap.add_argument("--sin-api", action="store_true", help="no abrir la API de análisis")
    args = ap.parse_args()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(ESTILO)
    try:
        salida, hay_sonido = PwmSysfs(), True
    except OSError:
        salida, hay_sonido = silencio, False
    simulacion = es_simulacion(args.puerto)
    lector = Lector(args.puerto)
    registro = Registro(args.registros, args.usuario)
    curvas = RegistroCurvas(args.registros, registro.ruta.stem.removeprefix("log_procesamiento_"))
    analisis = EstadoAnalisis()
    ventana = Ventana(
        registro,
        Sonido(salida),
        args.puerto,
        hay_sonido,
        enviar_cambio=lector.pedir_cambio,
        apagado=lector.apagado,
        apagar_sistema=(lambda: None) if simulacion else apagar_sistema_operativo,  # en la PC no se apaga la PC
        curvas=curvas,
        analisis=analisis,
        simulacion=simulacion,
    )
    servidor = None
    if not args.sin_api:
        try:
            servidor = ServidorAnalisis(analisis, ventana.sugerencia.emit, args.puerto_api)
            servidor.iniciar()
        except OSError as e:  # puerto ocupado: la pantalla sigue sin la API, y queda en el registro
            registro.escribir(None, "procesamiento", "tecnico", "API_NO_DISPONIBLE", detalle=str(e))
    lector.trama.connect(ventana.recibir)
    lector.descartada.connect(ventana.descartada)
    lector.resultado.connect(ventana.resultado_cambio)
    lector.iniciar()  # recién ahora, para no perder la P inicial antes de conectar las señales
    if args.pantalla_completa:
        ventana.showFullScreen()
    else:
        ventana.show()
    codigo = app.exec()
    lector.detener()
    if servidor is not None:
        servidor.detener()
    sys.exit(codigo)


if __name__ == "__main__":
    main()
