"""Alarmas vigentes según las tramas L del control (PDF de procesamiento, sección 5).

La pantalla no crea ni deduce alarmas: solo refleja lo que manda el control.
Las supresiones (VT_* con PAW_BAJA, etc.) las aplica el control, no acá.
"""

from dataclasses import dataclass, field

ACTIVA, RESUELTA, SILENCIADA = 1, 0, 2
ORDEN_PRIORIDAD = "AMB"  # alta, media, baja


@dataclass
class Alarmas:
    vigentes: dict[str, dict[str, object]] = field(default_factory=dict)

    def procesar(self, l_: dict[str, object]) -> None:
        """Aplica una trama L ya parseada. Silenciada sigue vigente (solo se apaga el sonido)."""
        if l_["estado"] == RESUELTA:
            self.vigentes.pop(str(l_["codigo"]), None)
        else:
            self.vigentes[str(l_["codigo"])] = l_

    def activas(self) -> set[str]:
        return set(self.vigentes)

    def por_prioridad(self) -> list[dict[str, object]]:
        """Para el panel: primero alta, después media y baja; dentro de cada una, la más vieja primero."""
        return sorted(self.vigentes.values(), key=lambda a: (ORDEN_PRIORIDAD.index(str(a["prioridad"])), a["tick"]))
