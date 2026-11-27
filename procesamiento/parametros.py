"""Parámetros de ventilación (PDF de procesamiento, secciones 1 y 2).

Mismas reglas que configurarParametros() del firmware: si la pantalla solo deja
elegir valores válidos, el control nunca debería rechazar uno.
"""

# campo de la trama P: (mínimo, máximo, paso, escala, unidad). Límites y paso en unidades de la trama.
PARAMETROS: dict[str, tuple[int, int, int, int, str]] = {
    "vt_ml": (100, 600, 10, 1, "mL"),
    "fr_x10": (60, 300, 10, 10, "rpm"),
    "ie_x10": (10, 30, 5, 10, ""),
    "peep_x10": (50, 200, 10, 10, "cmH2O"),
    "plim_x10": (150, 700, 10, 10, "cmH2O"),
    "fio2_pct": (21, 100, 1, 1, "%"),
}
PLIM_CONFIRMAR_X10 = 350  # RMVS: un Plím nuevo por encima de 35 cmH2O pide confirmación extra


def es_valido(campo: str, valor: int) -> bool:
    """True si el valor (en unidades de la trama) está en rango y en paso."""
    minimo, maximo, paso, _, _ = PARAMETROS[campo]
    return minimo <= valor <= maximo and valor % paso == 0


def a_trama(campo: str, valor: float) -> int:
    """De lo que elige el operador (20 rpm, I:E 1:2,5 -> 2.5) a la trama (200, 25)."""
    return round(valor * PARAMETROS[campo][3])


def a_pantalla(campo: str, valor: int) -> str:
    """De la trama a texto: fr_x10=200 -> '20 rpm', ie_x10=25 -> '1:2,5'."""
    escala, unidad = PARAMETROS[campo][3:]
    numero = f"{valor / escala:g}".replace(".", ",")
    return f"1:{numero}" if campo == "ie_x10" else f"{numero} {unidad}"


def pide_confirmacion(plim_x10: int) -> bool:
    return plim_x10 > PLIM_CONFIRMAR_X10


class FaltaConfirmacion(ValueError):
    """El cambio es válido pero necesita la confirmación extra del Plím > 35 cmH2O."""


def validar_cambio(
    vigentes: dict[str, int], nuevos: dict[str, int], plim_confirmado: bool = False
) -> dict[str, object]:
    """Valida un cambio antes de mandarlo al control y devuelve el detalle para el CAMBIO_PARAMETRO del log.

    El detalle tiene {campo: [anterior, nuevo]} de lo que cambió, y plim_confirmado=True si hizo falta confirmar.

    Raises:
        ValueError: un valor fuera de rango o de paso.
        FaltaConfirmacion: un Plím nuevo > 35 cmH2O sin confirmar.
    """
    invalidos = [c for c, v in nuevos.items() if not es_valido(c, v)]
    if invalidos:
        raise ValueError(f"fuera de rango o de paso: {', '.join(invalidos)}")
    plim = nuevos.get("plim_x10", vigentes["plim_x10"])
    confirmar = plim != vigentes["plim_x10"] and pide_confirmacion(plim)
    if confirmar and not plim_confirmado:
        raise FaltaConfirmacion(f"Plím de {a_pantalla('plim_x10', plim)} requiere confirmación")
    detalle: dict[str, object] = {c: [vigentes[c], v] for c, v in nuevos.items() if v != vigentes[c]}
    if confirmar:
        detalle["plim_confirmado"] = True
    return detalle


AVISO_PLIM = "El Plím está limitando el volumen: para entregar el Vt hay que subir el Plím."


def aviso_plim(alarmas_activas: set[str]) -> str | None:
    """Texto a mostrar mientras PAW_ALTA siga activa (PDF, sección 2)."""
    return AVISO_PLIM if "PAW_ALTA" in alarmas_activas else None
