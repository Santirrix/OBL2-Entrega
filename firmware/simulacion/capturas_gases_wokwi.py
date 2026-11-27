"""Validacion de identidad del ensayo antes de reutilizar una captura de Wokwi."""
import json
from pathlib import Path
from verificar_gases import verificar

PARAMETROS = [400, 200, 20, 150, 350, 100]
CLAVES_P = ("vt_ml", "fr_x10", "ie_x10", "peep_x10", "plim_x10", "fio2_pct")


def verificar_caso(captura, firmware, caso, eventos, duracion, perfil):
    inicio = None
    parametros = []
    with Path(captura).open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["tipo"] == "inicio":
                inicio = r
            if r["tipo"] == "rx" and r["trama"] == "P":
                parametros.append([r["campos"][k] for k in CLAVES_P])
    if not inicio or inicio.get("modo") != "prueba" or inicio.get("escenario") != "sano":
        raise RuntimeError("Captura de otro modo o escenario: " + str(captura))
    if inicio.get("juego_sensores") != "prueba02" or inicio.get("eventos") != eventos:
        raise RuntimeError("Juego/eventos distintos a los solicitados: " + str(captura))
    if inicio.get("duracion_s", 0) < duracion or inicio.get("rapido") is not True:
        raise RuntimeError("Duracion o modo rapido incompatible: " + str(captura))
    if not inicio.get("transporte", "").startswith("Wokwi "):
        raise RuntimeError("La captura no identifica el transporte Wokwi")
    if not parametros or any(p != PARAMETROS for p in parametros):
        raise RuntimeError("Parametros distintos a los solicitados: " + str(captura))
    r = verificar(captura, firmware, perfil_comunicacion=perfil)
    r["caso"] = caso
    r["modo_rapido"] = True
    if caso == "o2_degradada" and not any(c["linea"] == 2 and c["estado"] == 2 for c in r["cambios_lineas"]):
        r["ok"] = False
        r["errores"].append("No confirma degradada")
    if caso == "ambas" and not all(r["bloqueos"]):
        r["ok"] = False
        r["errores"].append("No confirma ambas bloqueadas")
    return r
