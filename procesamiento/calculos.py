"""Cálculos de la pantalla (PDF de procesamiento, secciones 3 y 4). Nada de esto viaja al control."""

import math

DP_RESALTAR_CMH2O = 15  # driving pressure alta: se resalta, no es alarma
CONSUMO_RESALTAR_LMIN = 6


def peso_predicho_kg(talla_cm: float, sexo: str) -> float:
    if sexo not in ("hombre", "mujer"):
        raise ValueError(f"sexo debe ser 'hombre' o 'mujer', no {sexo!r}")
    return (50 if sexo == "hombre" else 45.5) + 0.91 * (talla_cm - 152.4)


def vt_sugerido_ml(talla_cm: float, sexo: str) -> int:
    """6 mL/kg de peso predicho, redondeado a 10 mL y acotado a 100–600 mL."""
    vt = math.floor(6 * peso_predicho_kg(talla_cm, sexo) / 10 + 0.5) * 10
    return min(max(vt, 100), 600)


def detalle_vt(talla_cm: float, sexo: str, vt_aceptado_ml: int) -> dict[str, object]:
    """Campos que el PDF sugiere agregar al detalle del CAMBIO_PARAMETRO."""
    return {
        "talla_cm": talla_cm,
        "sexo": sexo,
        "peso_predicho_kg": round(peso_predicho_kg(talla_cm, sexo), 1),
        "vt_sugerido_ml": vt_sugerido_ml(talla_cm, sexo),
        "vt_aceptado_ml": vt_aceptado_ml,
    }


def driving_pressure_cmh2o(r: dict[str, int | None]) -> float | None:
    """Meseta − PEEP de una trama R. None si falta alguno: la pantalla muestra «—», nunca 0."""
    meseta, peep = r["pmeseta_x10"], r["peep_x10"]
    return None if meseta is None or peep is None else (meseta - peep) / 10


def volumen_minuto_lmin(r: dict[str, int | None]) -> float | None:
    """Exhaled minute volume of an R frame, VTe·FR/1000, in L/min. None if a field is missing."""
    vte, fr = r["vte_ml"], r["fr_x10"]
    return None if vte is None or fr is None else vte * (fr / 10) / 1000


def consumo_o2_lmin(r: dict[str, int | None]) -> float | None:
    """(Vt + 1,5·(Ppico − PEEP))·f·(FiO2 − 0,21)/0,79 con los valores de una trama R, en L/min."""
    campos = (r["vti_ml"], r["ppico_x10"], r["peep_x10"], r["fr_x10"], r["fio2_pct"])
    if any(c is None for c in campos):
        return None
    vt, ppico, peep, fr, fio2 = (c for c in campos if c is not None)
    return (vt + 1.5 * (ppico - peep) / 10) * (fr / 10) * (fio2 / 100 - 0.21) / 0.79 / 1000
