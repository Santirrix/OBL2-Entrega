# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
"""Ejecución de una prueba: inicio, ciclo de tiempo real, eventos y registro."""

from __future__ import annotations

import csv
import datetime as dt_
import json
import math
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import protocolo as pr
from .escenarios import Evento, aplicar_evento
from .sensores import ESCALA_DP, JuegoSensores
from .simulacion import Actuadores, Simulador

DT = 0.010                 # s, período del tick
DT_MS = 10
ESPERA_PRESENTACION = 5.0  # s, el Uno se reinicia al abrir el puerto
ESPERA_PARAMETROS = 2.0    # s
SIN_RESPUESTA = 2.0        # s sin tramas A -> se detiene la prueba
ESPERA_RAPIDO = 0.1        # s de espera por tick en modo rápido

COLUMNAS_CSV = ["tick", "t", "paw", "palv", "v_pulmon", "q_sensor", "q_paciente", "q_insp",
                "q_esp", "q_fuga", "p_res", "x_res", "x_linea", "p_piloto",
                "vo2", "vaire", "vinsp", "piloto", "buzzer",
                "dp", "paw_mv", "pres_mv", "o2_uv", "din", "a_recibida"]


def ahora_iso() -> str:
    return dt_.datetime.now().isoformat(timespec="milliseconds")


@dataclass
class Resultado:
    """Todo lo que necesita el informe."""
    modo: str
    escenario: object
    equipo: object
    juego: str
    ticks: list = field(default_factory=list)        # dicts por tick (verdad + S + A)
    tramas: list = field(default_factory=list)       # (tick, tipo, campos) del control
    parametros: list = field(default_factory=list)   # (tick, P)
    eventos: list = field(default_factory=list)      # (tick, Evento)
    emboladas: list = field(default_factory=list)    # modo jeringa
    fases_o2: list = field(default_factory=list)     # modo calibración O2
    plazos_vencidos: int = 0
    tramas_invalidas: int = 0
    a_atrasadas: int = 0
    reinicios: int = 0
    presentacion: dict = None
    motivo_fin: str = "FIN"
    sin_procesamiento: bool = False
    duracion: float = 0.0


class Prueba:
    def __init__(self, transporte, equipo, escenario, juego: JuegoSensores, modo: str,
                 duracion: float, eventos: list, salida: Path, rapido: bool = False,
                 sin_procesamiento: bool = False, mostrar=print):
        self.tr = transporte
        self.modo = modo
        self.rapido = rapido
        self.mostrar = mostrar
        self.juego = juego
        self.sim = Simulador(equipo, escenario.paciente, escenario.red_aire_bar, escenario.red_o2_bar)
        self.lector = pr.LectorLineas()
        self.act = Actuadores()          # estado seguro inicial: todo cerrado
        self.a_tick = None
        self.k = 0

        self.plan = self._plan_modo(duracion, eventos)
        self.n_ticks = int(round(self.duracion / DT))

        salida.mkdir(parents=True, exist_ok=True)
        sello = dt_.datetime.now().strftime("%Y-%m-%d_%H%M%S")
        nombre = escenario.nombre if modo == "prueba" else modo
        self.ruta_log = salida / f"banco_{sello}_{nombre}.jsonl"
        self.ruta_csv = salida / f"muestras_{sello}_{nombre}.csv"
        self.ruta_informe = salida / f"informe_{sello}_{nombre}.txt"
        self.ruta_ciclos = salida / f"ciclos_{sello}_{nombre}.csv"
        self.log = open(self.ruta_log, "w", encoding="utf-8")
        self.csv_archivo = open(self.ruta_csv, "w", newline="", encoding="utf-8")
        self.csv = csv.writer(self.csv_archivo)
        self.csv.writerow(COLUMNAS_CSV)

        self.res = Resultado(modo, escenario, equipo, juego.nombre, sin_procesamiento=sin_procesamiento)
        self.res.duracion = self.duracion
        self._registrar("inicio", fecha=ahora_iso(), modo=modo, escenario=escenario.nombre,
                        paciente=vars(escenario.paciente), peso_ideal=escenario.paciente.peso_ideal,
                        equipo=vars(equipo), juego_sensores=juego.nombre, duracion_s=self.duracion,
                        eventos=[e.texto for e in self.eventos_pendientes], rapido=rapido,
                        transporte=getattr(transporte, "descripcion", ""))

    # ------------------------------------------------------------ planificación

    def _plan_modo(self, duracion, eventos):
        self.eventos_pendientes = sorted(eventos, key=lambda e: e.segundos)
        self.deshacer = []
        self.emboladas = []
        self.fases_o2 = []
        if self.modo == "jeringa":
            t = 2.0
            for dur in (3.0, 1.5, 1.0):
                for _ in range(3):
                    for sentido in (1, -1):
                        self.emboladas.append({"inicio": t, "duracion": dur, "sentido": sentido})
                        t += dur + 2.0
            self.duracion = t + 1.0
            self.eventos_pendientes = []
        elif self.modo == "calibracion_o2":
            self.fases_o2 = [(0.0, 0.2095), (60.0, 1.0), (150.0, 0.2095)]
            self.duracion = 210.0
            self.eventos_pendientes = []
        else:
            self.duracion = duracion

    def _imponer_modo(self, t: float) -> None:
        sim = self.sim
        if self.modo == "jeringa":
            sim.x_impuesta = 0.2095
            q = 0.0
            for e in self.emboladas:
                if e["inicio"] <= t < e["inicio"] + e["duracion"]:
                    # Media sinusoide de 1,000 L: Q = V·π/(2T)·sen(π·t/T)
                    tau = t - e["inicio"]
                    q = e["sentido"] * 1.0e-3 * math.pi / (2 * e["duracion"]) * math.sin(math.pi * tau / e["duracion"])
            sim.flujo_impuesto = q
        elif self.modo == "calibracion_o2":
            sim.flujo_impuesto = 0.0
            sim.x_impuesta = [x for (t0, x) in self.fases_o2 if t0 <= t][-1]

    # ------------------------------------------------------------ registro

    def _registrar(self, tipo: str, **datos) -> None:
        datos = {"tipo": tipo, **datos}
        self.log.write(json.dumps(datos, ensure_ascii=False) + "\n")

    def _error(self, detalle: str, linea: str = "") -> None:
        self.res.tramas_invalidas += 1
        self._registrar("error", k=self.k, fecha=ahora_iso(), detalle=detalle, linea=linea[:120])

    # ------------------------------------------------------------ recepción

    def _procesar(self, linea: str) -> None:
        try:
            tipo, c = pr.parsear(linea)
        except pr.ErrorTrama as e:
            self._error(str(e), linea)
            return
        if tipo not in pr.DE_CONTROL:
            self._error(f"trama {tipo} no corresponde al módulo de control", linea)
            return
        if tipo == "A":
            if c["tick"] == self.k and self.a_tick != self.k:
                self.act = Actuadores(c["vo2"], c["vaire"], c["vinsp"], c["piloto"], c["buzzer"])
                self.a_tick = self.k
                self.ultima_a = time.perf_counter()
            elif c["tick"] < self.k:
                self.res.a_atrasadas += 1
            else:
                self._error(f"trama A con tick {c['tick']} (se esperaba {self.k})", linea)
            return
        if tipo == "H":
            if self.en_curso:
                # El firmware se reinició durante la prueba: se lo vuelve a sincronizar.
                self.res.reinicios += 1
                self._registrar("reinicio", k=self.k, fecha=ahora_iso(), presentacion=c)
                self.tr.escribir(pr.armar("K", pr.VERSION_PROTOCOLO, DT_MS, ESCALA_DP))
            elif self.presentacion is None:
                self.presentacion = c
            return
        self.res.tramas.append((self.k, tipo, c))
        if tipo == "P":
            self.res.parametros.append((self.k, c))
        self._registrar("rx", k=self.k, fecha=ahora_iso(), trama=tipo, campos=c)

    def _leer_hasta(self, limite: float, parar_si=None) -> None:
        while True:
            restante = limite - time.perf_counter()
            if restante <= 0:
                return
            datos = self.tr.leer(restante)
            for linea in self.lector.alimentar(datos):
                self._procesar(linea)
            if parar_si and parar_si():
                return

    # ------------------------------------------------------------ ejecución

    def ejecutar(self) -> Resultado:
        self.en_curso = False
        self.presentacion = None
        self.mostrar("Esperando la presentación del módulo de control (trama H)...")
        self._leer_hasta(time.perf_counter() + ESPERA_PRESENTACION, lambda: self.presentacion is not None)
        if self.presentacion is None:
            self.mostrar("No se recibió la trama H en 5 s. ¿El firmware está en modo ingeniería y a 250000 baudios?")
            self.res.motivo_fin = "SIN_PRESENTACION"
            self._cerrar()
            return self.res
        self.res.presentacion = self.presentacion
        self._registrar("presentacion", fecha=ahora_iso(), **self.presentacion)
        if self.presentacion["proto"] != pr.VERSION_PROTOCOLO:
            self.mostrar(f"Aviso: el firmware usa la versión de protocolo {self.presentacion['proto']}")
        self.mostrar(f"Grupo {self.presentacion['grupo']}, firmware {self.presentacion['fw']}.")

        # Puede haber varias H en el buffer: se descartan al recibir K.
        self.tr.escribir(pr.armar("K", pr.VERSION_PROTOCOLO, DT_MS, ESCALA_DP))
        self._leer_hasta(time.perf_counter() + ESPERA_PARAMETROS, lambda: bool(self.res.parametros))
        if not self.res.parametros:
            self.mostrar("Aviso: no se recibió la trama P con los parámetros configurados.")

        self.en_curso = True
        self.ultima_a = time.perf_counter()
        inicio = time.perf_counter()
        self.mostrar(f"Prueba en curso: {self.duracion:.0f} s de simulación"
                     + (" (modo rápido)" if self.rapido else "") + ".")
        ultimo_aviso = 0
        try:
            for k in range(self.n_ticks):
                self.k = k
                t = k * DT
                self._aplicar_eventos(t)
                self._imponer_modo(t)

                s = self.juego.leer(self.sim, DT)
                self.tr.escribir(pr.armar("S", k, *s))

                limite = (inicio + (k + 1) * DT) if not self.rapido else time.perf_counter() + ESPERA_RAPIDO
                self._leer_hasta(limite, lambda: self.a_tick == k)
                recibida = self.a_tick == k
                if not recibida:
                    self.res.plazos_vencidos += 1
                    if time.perf_counter() - self.ultima_a > SIN_RESPUESTA:
                        self.res.motivo_fin = "SIN_RESPUESTA"
                        self.mostrar(f"Sin respuesta del módulo de control durante {SIN_RESPUESTA:.0f} s: se detiene la prueba.")
                        break

                self.sim.paso_tick(self.act, DT)
                v = self.sim.verdad()
                fila = {"tick": k, "t": round(t + DT, 3), **v, **vars(self.act),
                        "dp": s[0], "paw_mv": s[1], "pres_mv": s[2], "o2_uv": s[3], "din": s[4],
                        "a_recibida": int(recibida)}
                self.res.ticks.append(fila)
                self.csv.writerow([fila[c] for c in COLUMNAS_CSV])
                self._registrar("tick", k=k, verdad=v, s=s, a=self.act.lista(), a_recibida=recibida)

                if not self.rapido:
                    self._leer_hasta(inicio + (k + 1) * DT)
                if t - ultimo_aviso >= 30:
                    ultimo_aviso = t
                    self.mostrar(f"  t = {t:5.0f} s   Paw = {v['paw']:5.1f} cmH2O   "
                                 f"V = {v['v_pulmon']:6.0f} mL   reservorio = {v['p_res']:5.1f} kPa   "
                                 f"FiO2 = {v['x_res'] * 100:4.1f} %")
        except KeyboardInterrupt:
            self.res.motivo_fin = "ABORTO"
            self.mostrar("Prueba interrumpida por el usuario.")

        self.en_curso = False
        self.tr.escribir(pr.armar("X", self.k, self.res.motivo_fin))
        self._leer_hasta(time.perf_counter() + 0.2)
        self.res.emboladas = self.emboladas
        self.res.fases_o2 = self.fases_o2
        self._cerrar()
        return self.res

    def _aplicar_eventos(self, t: float) -> None:
        while self.eventos_pendientes and self.eventos_pendientes[0].segundos <= t + 1e-9:
            ev = self.eventos_pendientes.pop(0)
            if ev.nombre == "fin_evento":
                if self.deshacer:
                    nombre, deshacer = self.deshacer.pop()
                    deshacer()
                    detalle = f"se revierte {nombre}"
                else:
                    detalle = "no había eventos para revertir"
            else:
                self.deshacer.append((ev.nombre, aplicar_evento(self.sim, ev)))
                detalle = ev.texto
            self.res.eventos.append((self.k, ev, detalle))
            self._registrar("evento", k=self.k, fecha=ahora_iso(), nombre=ev.nombre,
                            parametro=ev.parametro, detalle=detalle)
            self.mostrar(f"  Evento a los {t:.1f} s: {detalle}")

    def _cerrar(self) -> None:
        self._registrar("fin", fecha=ahora_iso(), motivo=self.res.motivo_fin, ticks=len(self.res.ticks),
                        plazos_vencidos=self.res.plazos_vencidos, tramas_invalidas=self.res.tramas_invalidas,
                        a_atrasadas=self.res.a_atrasadas, reinicios=self.res.reinicios)
        self.log.close()
        self.csv_archivo.close()
        try:
            self.tr.cerrar()
        except Exception:  # noqa: BLE001
            pass
