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


@dataclass
class Alarmas:
    vigentes: dict[str, dict[str, object]] = field(default_factory=dict)
    _discrepancias: dict[str, int] = field(default_factory=dict)

    def procesar(self, l_: dict[str, object]) -> None:
        """Aplica una trama L ya parseada. Silenciada sigue vigente (solo se apaga el sonido)."""
        if l_["estado"] == RESUELTA:
            self.vigentes.pop(str(l_["codigo"]), None)
        else:
            self.vigentes[str(l_["codigo"])] = l_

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
                del self.vigentes[codigo]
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
