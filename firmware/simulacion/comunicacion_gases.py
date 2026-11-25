"""Perfiles de comunicacion: cero demoras o tolerancia explicita del banco (5%)."""


def evaluar(fin, perfil="estricto", ticks_inferidos=0):
    if perfil not in ("estricto", "banco"):
        raise ValueError("Perfil de comunicacion desconocido: " + perfil)
    errores, avisos = [], []
    claves = ("ticks", "plazos_vencidos", "a_atrasadas", "tramas_invalidas", "reinicios")
    if perfil == "banco" and any(k not in fin for k in claves):
        errores.append("Faltan contadores de comunicacion del banco")
    valores = {k: fin.get(k, ticks_inferidos if k == "ticks" else 0) for k in claves}
    if any(type(v) is not int or v < 0 for v in valores.values()):
        return {"perfil": perfil, **valores}, ["Contadores de comunicacion invalidos"], avisos
    n, perdidos, tardias = valores["ticks"], valores["plazos_vencidos"], valores["a_atrasadas"]
    if n <= 0:
        errores.append("Cantidad de ticks invalida")
    if perdidos > n or tardias > perdidos:
        errores.append("Contadores de respuestas atrasadas/plazos incoherentes")
    if valores["tramas_invalidas"]:
        errores.append("Hay tramas invalidas")
    if valores["reinicios"]:
        errores.append("Hay reinicios durante la prueba")
    if perfil == "estricto" and (perdidos or tardias):
        errores.append("Perfil estricto: se requieren cero plazos vencidos y A atrasadas")
    if perfil == "banco" and perdidos * 100 > n * 5:
        errores.append("Plazos vencidos superan el 5% permitido por el banco")
    porcentaje = 100 * perdidos / n if n else None
    if perdidos or tardias:
        avisos.append(f"{perdidos} plazos vencidos de {n} ({porcentaje:.4f}%); {tardias} A atrasadas"
                      if porcentaje is not None else "Hay demoras sin cantidad de ticks valida")
    return {"perfil": perfil, **valores, "porcentaje_plazos_vencidos": porcentaje,
            "limite_porcentaje": 0 if perfil == "estricto" else 5}, errores, avisos
