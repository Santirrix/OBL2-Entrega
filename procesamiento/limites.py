"""Límites de alarma que aplica el control, para mostrarlos en pantalla (botón «Límites de alarma»).

Los decide el firmware (0.12.4-vol, alarma_*.cpp y alarmas_fio2.cpp) a partir de los parámetros aplicados; el
contrato UART3 v3 no tiene una orden para cambiarlos desde la RPi. Por eso la pantalla los muestra, no los edita:
Plím mueve el de presión alta; PEEP, los de presión baja y PEEP baja; Vt, los de volumen; FiO2, los de oxígeno.
Si el firmware cambia una regla, hay que cambiarla acá: la pantalla no la deduce. El límite que usó el control en
cada alarma llega igual en la trama L, y la pantalla lo muestra al lado.
"""

from uart3 import ALARMAS


def _n(valor: float) -> str:
    """Número con coma decimal y sin ceros de más: 12 -> "12", 12.5 -> "12,5"."""
    return f"{valor:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def reglas(p: dict[str, int]) -> dict[str, str]:
    """Cuándo se activa cada alarma, con los números de los parámetros aplicados (o la regla sola si no hay)."""
    plim = _n(p["plim_x10"] / 10) if "plim_x10" in p else "Plím"
    if "peep_x10" in p:
        peep = p["peep_x10"] / 10
        peep_menos, peep_mas = f"{_n(peep - 3)} cmH2O (PEEP − 3)", f"{_n(peep + 3)} cmH2O (PEEP + 3)"
    else:
        peep_menos, peep_mas = "PEEP − 3", "PEEP + 3"
    vt = p.get("vt_ml")
    vt_alto = f"{round(1.2 * vt)} mL (120 % del Vt)" if vt else "120 % del Vt"
    vt_alto_ok = f"{round(1.1 * vt)} mL" if vt else "110 %"
    vt_bajo = f"{round(0.8 * vt)} mL (80 % del Vt)" if vt else "80 % del Vt"
    vt_bajo_ok = f"{round(0.9 * vt)} mL" if vt else "90 %"
    f = p.get("fio2_pct")
    texto = {
        "PAW_ALTA": f"El corte por Plím ({plim} cmH2O) actúa en 2 respiraciones seguidas",
        "PAW_BAJA": f"Paw < {peep_menos} 0,5 s con la válvula inspiratoria cerrada, o pico < {peep_mas}",
        "PEEP_BAJA": f"PEEP medida < {peep_menos} en 2 respiraciones seguidas",
        "APNEA": "Volumen inspirado < 50 mL en 2 respiraciones seguidas",
        "VT_ALTO": f"VTe > {vt_alto} en 2 respiraciones; se resuelve con ≤ {vt_alto_ok}",
        "VT_BAJO": f"VTe < {vt_bajo} en 2 respiraciones; se resuelve con ≥ {vt_bajo_ok}",
        "FIO2_ALTA": (f"FiO2 > {f + 5} % durante 10 s; se resuelve con ≤ {f + 3} % durante 2 s" if f
                      else "FiO2 > ajustada + 5 % durante 10 s"),
        "FIO2_BAJA": (f"FiO2 < {f - 5} % durante 10 s; se resuelve con ≥ {f - 3} % durante 2 s" if f
                      else "FiO2 < ajustada − 5 % durante 10 s"),
        "GAS_FALLA": "Una línea de gas llena el reservorio a menos del 70 % de su caudal calibrado",
        "ALIM_FALLA": "Falta la red eléctrica (entrada de red presente en 0)",
        "COM_FALLA": "1,5 s sin latido de la Raspberry Pi; se resuelve con 3 latidos seguidos",
    }  # fmt: skip
    return {codigo: texto[codigo] for codigo in ALARMAS}
