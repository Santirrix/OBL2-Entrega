"""Calibracion O2 en cuentas ADC: captura nueva de 210 s, ventanas 40/130/190 s."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import statistics as st


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cargar(log, equipo, juego, permitir_atraso_arranque=False):
    inicio = fin = fw = None
    ticks, muestras, modelos, errores, juegos = [], [], [], [], []
    cero = None
    cero_tick = None
    atrasos = []
    with Path(log).open(encoding="utf-8-sig") as archivo:
        for linea in archivo:
            r = json.loads(linea)
            if r["tipo"] == "inicio":
                if inicio is not None:
                    raise ValueError("Mas de una sesion en la captura")
                inicio = r
            if r["tipo"] == "presentacion":
                fw = r.get("fw")
            if r["tipo"] == "fin":
                fin = r
            if r["tipo"] in ("error", "reinicio"):
                errores.append(r["tipo"])
            if r["tipo"] == "tick":
                ticks.append(r["k"])
                if not r.get("a_recibida"):
                    atrasos.append(r["k"])
                if any(r["a"][:4]):
                    errores.append("Actuadores abiertos")
            if r["tipo"] == "rx":
                c = r.get("campos", {})
                if r.get("trama") == "E" and c.get("codigo") != "REINICIO":
                    errores.append(str(c))
                if r.get("trama") == "D":
                    texto = c.get("texto", "")
                    if texto.startswith("juego="):
                        juegos.append(texto[6:])
                    m = re.fullmatch(r"sens=adc1 cal=([01])", texto)
                    if m:
                        modelos.append(int(m[1]))
                    m = re.fullmatch(r"adc0=(\d+)/(\d+)", texto)
                    if m:
                        cero = [int(m[1])/100, int(m[2])/100]
                        cero_tick = c["tick"]
                    m = re.fullmatch(r"adc_o2=(\d+) o2_x100=(-?\d+) pf_x100=(-?\d+)", texto)
                    if m:
                        muestras.append((c["tick"], int(m[1]), int(m[2])/100, int(m[3])/100))
    if not inicio or inicio.get("modo") != "calibracion_o2" or inicio.get("juego_sensores") != juego:
        raise ValueError("Modo o juego de sensores incorrecto")
    eq = json.loads(Path(equipo).read_text(encoding="utf-8-sig"))
    if inicio["equipo"] != eq:
        raise ValueError("equipo.json no coincide con el de la captura")
    if eq.get("alivio_reservorio_bar") != .865 or eq.get("alivio_circuito_cmh2o") != 76:
        raise ValueError("equipo.json no corresponde al diseno actualizado")
    if fw != "0.10-adc-cal" or len(modelos) != 1 or juegos != [juego] or cero is None:
        raise ValueError("Se requiere firmware 0.10-adc-cal, sens=adc1 y cero inicial")
    if not fin or fin.get("motivo") != "FIN" or ticks != list(range(21000)):
        raise ValueError("Captura incompleta: exigir FIN y ticks 0..20999")
    incidencia = None
    # Excepcion OPTATIVA para calibracion virtual: un A tardio confirmado,
    # posterior al cero y anterior a 2 s (las ventanas empiezan a los 40 s).
    # No admitir perdidas desconocidas, multiples atrasos ni fallas de entrada.
    excepcion = (permitir_atraso_arranque and inicio.get("rapido") is True and
                 len(atrasos) == 1 and cero_tick is not None and
                 cero_tick < atrasos[0] < 200 and
                 fin.get("plazos_vencidos") == 1 and fin.get("a_atrasadas") == 1)
    if atrasos and not excepcion:
        errores.append("A ausente en plazo: " + str(atrasos[:5]))
    if excepcion:
        incidencia = dict(tick=atrasos[0], segundos_virtuales=atrasos[0]*.01,
                          plazos_vencidos=1, a_atrasadas=1,
                          criterio="un A tardio tras el cero y antes de 2 s; solo calibracion virtual",
                          tiempo_real_validado=False)
    for campo in ("plazos_vencidos", "tramas_invalidas", "a_atrasadas", "reinicios"):
        if excepcion and campo in ("plazos_vencidos", "a_atrasadas"):
            continue
        if fin.get(campo) != 0:
            errores.append(campo)
    if errores:
        raise ValueError("Captura rechazada: " + str(errores[:5]))
    ventanas = []
    for desde, hasta, ref in ((4000, 6000, 20.95), (13000, 15000, 100), (19000, 21000, 20.95)):
        v = [s for s in muestras if desde <= s[0] < hasta]
        if [s[0] for s in v] != list(range(desde, hasta, 100)):
            raise ValueError(f"Faltan diagnosticos ADC en ventana {desde}-{hasta}")
        if any(not 0 < s[1] < 1023 for s in v):
            raise ValueError("ADC O2 fuera de rango")
        ventanas.append((ref, v))
    aire = st.mean(s[1] for s in ventanas[0][1])
    if not 104 <= aire <= 183:
        raise ValueError(f"SENSOR_FALLA: aire={aire:.3f} cuentas, fuera de 104..183")
    return ventanas, modelos[0], cero, incidencia


def ajustar(log, equipo, juego, salida, permitir_atraso_arranque=False):
    ventanas, _, cero, incidencia = cargar(log, equipo, juego, permitir_atraso_arranque)
    x, y = [], []
    for ref, v in ventanas[:2]:
        x.append(st.mean(s[1] for s in v))
        y.append(st.mean(ref*(1+s[3]/1013.25) for s in v))
    if x[1] <= x[0]:
        raise ValueError("La lectura en 100% debe superar la lectura en aire")
    g = (y[1]-y[0])/(x[1]-x[0]); b = y[0]-g*x[0]
    if not math.isfinite(g+b) or g <= 0:
        raise ValueError("Coeficientes invalidos")
    # El retorno a aire es una ventana independiente, no entra en el ajuste.
    error = max(abs((g*s[1]+b)/(1+s[3]/1013.25)-ref) for ref, v in ventanas for s in v)
    if error > 3:
        raise ValueError(f"Error en las mesetas >3 pp: {error:.4f}")
    salida = Path(salida)
    if salida.exists() and any(salida.iterdir()):
        raise ValueError("Usar carpeta nueva para conservar evidencias")
    salida.mkdir(parents=True, exist_ok=True)
    datos = dict(modelo="adc1", juego=juego, ganancia_pct_por_cuenta=g, offset_pct=b,
                 adc_aire=x[0], adc_100=x[1], cero_inicial_adc=cero,
                 error_ajuste_y_retorno_pp=error, log_sha256=sha(log), equipo_sha256=sha(equipo))
    datos["incidencia_arranque"] = incidencia
    datos["estado"] = "ajuste generado; validacion con otra semilla pendiente"
    h = salida/"calibracion_o2_adc.h"
    h.write_text('#pragma once\n// Generado: modelo adc1, ganancia 63.76, filtro 0.184.\n'
                 f'static const char O2_ADC_JUEGO[] = "{juego}";\n'
                 'static const bool O2_ADC_CALIBRADA = true;\n'
                 f'static const float O2_ADC_GANANCIA = {g:.11e}f;\n'
                 f'static const float O2_ADC_OFFSET = {b:.11e}f;\n', encoding="utf-8")
    datos["header_sha256"] = sha(h)
    (salida/"coeficientes_o2_adc.json").write_text(json.dumps(datos, indent=2)+"\n", encoding="utf-8")
    return datos


def verificar(log, equipo, juego, coeficientes, permitir_atraso_arranque=False):
    ventanas, cal, _, incidencia = cargar(log, equipo, juego, permitir_atraso_arranque)
    c = json.loads(Path(coeficientes).read_text(encoding="utf-8"))
    if cal != 1 or c.get("modelo") != "adc1" or c.get("juego") != juego or c.get("equipo_sha256") != sha(equipo):
        raise ValueError("Juego, equipo o calibracion ADC incompatible")
    if c.get("log_sha256") == sha(log):
        raise ValueError("Validar con otra corrida y otra semilla")
    if sha(Path(coeficientes).with_name("calibracion_o2_adc.h")) != c.get("header_sha256"):
        raise ValueError("El header guardado no corresponde a los coeficientes")
    resultados = []
    for ref, v in ventanas:
        error = max(abs(s[2]-ref) for s in v)
        consistencia = max(abs(s[2]-(c["ganancia_pct_por_cuenta"]*s[1]+c["offset_pct"])/(1+s[3]/1013.25)) for s in v)
        if error > 3 or consistencia > .03:
            raise ValueError(f"O2 no validado: error={error:.4f} pp, consistencia={consistencia:.4f} pp")
        resultados.append(dict(referencia=ref, error_max_pp=error, consistencia_pp=consistencia))
    return dict(ok=True, juego=juego, modelo="adc1", ventanas=resultados,
                log_sha256=sha(log), coeficientes_sha256=sha(coeficientes),
                incidencia_arranque=incidencia,
                incidencia_ajuste=c.get("incidencia_arranque"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=Path)
    p.add_argument("--equipo", type=Path, default=Path("equipo.json"))
    p.add_argument("--juego", required=True, choices=("lote01", "prueba02"))
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--salida", type=Path)
    g.add_argument("--verificar", type=Path, metavar="COEFICIENTES_JSON")
    p.add_argument("--informe", type=Path)
    p.add_argument("--permitir-atraso-arranque", action="store_true",
                   help="Solo virtual: permitir un A tardio confirmado tras el cero y antes de 2 s; registrar incidencia")
    a = p.parse_args()
    try:
        r = verificar(a.log,a.equipo,a.juego,a.verificar,a.permitir_atraso_arranque) if a.verificar else ajustar(a.log,a.equipo,a.juego,a.salida,a.permitir_atraso_arranque)
        if a.informe:
            if a.informe.exists():
                raise ValueError("El informe ya existe; elegir otro nombre")
            a.informe.parent.mkdir(parents=True, exist_ok=True)
            a.informe.write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
        print("OK:", json.dumps(r,ensure_ascii=False))
    except (OSError,ValueError,KeyError,TypeError) as e:
        p.exit(1,f"Calibracion ADC rechazada: {e}\n")


if __name__ == "__main__":
    main()
