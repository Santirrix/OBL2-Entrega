"""Alarmas vigentes según el control (PDF de procesamiento, sección 5).

La pantalla no crea ni deduce alarmas: solo refleja lo que manda el control, por las tramas L y por la máscara de
alarmas del S. Las supresiones (VT_* con PAW_BAJA, etc.) las aplica el control, no acá.
"""

from dataclasses import dataclass, field

from uart3 import ALARMAS

ACTIVA, RESUELTA, SILENCIADA = 1, 0, 2
ORDEN_PRIORIDAD = "AMB"  # alta, media, baja
# La prioridad con que el firmware manda cada L (enviarAlarma() de protocolo_sesion.cpp). La máscara del S no la trae.
PRIORIDAD_DEL_CONTROL = {codigo: "M" if codigo in ("PEEP_BAJA", "VT_BAJO", "FIO2_ALTA") else "A" for codigo in ALARMAS}
# La máscara corrige una alarma recién cuando no coincide en 4 S seguidos (~2 s): así no aparece la COM_FALLA que el
# control resuelve con el tercer latido al conectarse, ni las carreras entre un S y la L que sale enseguida.
S_PARA_CORREGIR = 4
# Silencio local: calla el parlante de la RPi (no el buzzer del Uno) para las alarmas que ya sonaban. 2 minutos es el
# máximo habitual de pausa de audio de IEC 60601-1-8: confirmarlo con la norma.
SILENCIO_S = 120


@dataclass
class Alarmas:
    vigentes: dict[str, dict[str, object]] = field(default_factory=dict)
    _discrepancias: dict[str, int] = field(default_factory=dict)
    _silenciadas: dict[str, float] = field(default_factory=dict)  # código -> hasta cuándo (time.monotonic)

    def procesar(self, l_: dict[str, object]) -> None:
        """Aplica una trama L ya parseada. Silenciada sigue vigente (solo se apaga el sonido)."""
        if l_["estado"] == RESUELTA:
            self._resolver(str(l_["codigo"]))
        else:
            self.vigentes[str(l_["codigo"])] = l_

    def _resolver(self, codigo: str) -> None:
        """Una alarma que se resuelve pierde su silencio: si vuelve, vuelve a sonar."""
        self.vigentes.pop(codigo, None)
        self._silenciadas.pop(codigo, None)

    def silenciar(self, ahora: float) -> list[str]:
        """Silencia por SILENCIO_S las alarmas vigentes. Una que aparezca después suena igual."""
        self._silenciadas = {codigo: ahora + SILENCIO_S for codigo in self.vigentes}
        return sorted(self._silenciadas)

    def silenciada(self, codigo: str, ahora: float) -> bool:
        """Si no tiene que sonar: silenciada acá hace menos de SILENCIO_S, o por el control (estado 2 de la L)."""
        alarma = self.vigentes.get(codigo)
        return alarma is not None and (ahora < self._silenciadas.get(codigo, 0.0) or alarma["estado"] == SILENCIADA)

    def con_mascara(self, mascara: int) -> list[tuple[str, str]]:
        """Compara con la máscara de un S y corrige lo que no coincide hace S_PARA_CORREGIR S seguidos.

        Cubre las L que se perdieron (por ejemplo, las que salieron antes de que arrancara la RPi). Una alarma
        recuperada no tiene tick ni valores: queda marcada sin_historial. Devuelve [(código, "activa"/"resuelta")]
        de lo que corrigió, para registrarlo.
        """
        corregidas = []
        for bit, codigo in enumerate(ALARMAS):
            activa = bool(mascara >> bit & 1)
            if activa == (codigo in self.vigentes):
                self._discrepancias.pop(codigo, None)
                continue
            self._discrepancias[codigo] = self._discrepancias.get(codigo, 0) + 1
            if self._discrepancias[codigo] < S_PARA_CORREGIR:
                continue
            del self._discrepancias[codigo]
            if activa:
                self.vigentes[codigo] = {"tick": None, "codigo": codigo, "prioridad": PRIORIDAD_DEL_CONTROL[codigo],
                                         "estado": ACTIVA, "valor": None, "limite": None, "sin_historial": True}  # fmt: skip
                corregidas.append((codigo, "activa"))
            else:
                self._resolver(codigo)
                corregidas.append((codigo, "resuelta"))
        return corregidas

    def activas(self) -> set[str]:
        return set(self.vigentes)

    def por_prioridad(self) -> list[dict[str, object]]:
        """Para el panel: primero alta, después media y baja; dentro de cada una, la más vieja primero.

        Las recuperadas del S no tienen tick: van primero dentro de su prioridad, porque ya estaban activas antes.
        """
        return sorted(
            self.vigentes.values(),
            key=lambda a: (ORDEN_PRIORIDAD.index(str(a["prioridad"])), -1 if a["tick"] is None else a["tick"]),
        )
