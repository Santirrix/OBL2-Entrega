"""Precision por ciclo de R: VTe, presion pico y meseta, desde capturas JSONL.

No requiere Arduino conectado ni modifica las capturas o el banco docente.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

DT_MS = 10
VERSIONES = {"0.9-control-aj4", "0.9.1-presion", "0.9.11-com"}
METRICAS = ("vte", "pico", "meseta")


def numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def comparar(medido, referencias, base, fraccion):
    if not numero(medido):
        return {"estado": "FALTA_DATO", "error_abs_max": None,
                "referencias": referencias}
    if not referencias or not all(numero(r) for r in referencias):
        return {"estado": "SIN_REFERENCIA", "error_abs_max": None,
                "referencias": referencias}
    errores = [abs(medido-r) for r in referencias]
    tolerancias = [base+fraccion*abs(r) for r in referencias]
    pasan = [e <= tol+1e-9 for e, tol in zip(errores, tolerancias)]
    estado = "OK" if all(pasan) else "FALLA" if not any(pasan) else "INDETERMINADO"
    peor = max(range(len(errores)), key=errores.__getitem__)
    return {"estado": estado, "error_abs_max": errores[peor],
            "tolerancia_en_peor_error": tolerancias[peor],
            "referencias": referencias}


def comparar_vte(medido, real):
    if not numero(real) or real <= 50:
        return {"estado": "NO_EVALUABLE_VT_LE_50", "error_abs_max": None,
                "referencias": [real]}
    return comparar(medido, [real], 4.0, .15)


def inicios_ciclo(ticks):
    # Mismo criterio que banco_lib.informe.ciclos: >=30 ticks cerrados.
    inicios = []
    cerradas = 30
    for i, x in enumerate(ticks):
        if x["a"][2] == 1:
            if cerradas >= 30:
                inicios.append(i)
            cerradas = 0
        else:
            cerradas += 1
    return inicios


def asociar_resumen(resumenes, comienzo, final):
    # El tick del contenido identifica el ciclo; el de recepcion puede atrasarse.
    candidatos = [r for r in resumenes if comienzo < r["tick"] <= final]
    if len(candidatos) != 1:
        raise ValueError(f"Se esperaba una R unica entre {comienzo} y {final}: {len(candidatos)}.")
    return candidatos[0]


def redondear_positivo(x):
    return int(math.floor(x+.5))


def referencias_meseta(r, parametros, telemetria, ticks_por_k):
    # R se emite al ultimo tick del ciclo, antes de comenzar el siguiente.
    duracion = redondear_positivo(600000/(parametros["fr_x10"]*DT_MS))
    inicio = r["tick"]-duracion+1
    ti = inicio+redondear_positivo(duracion*10/(10+parametros["ie_x10"]))
    fase = [t for t in telemetria if inicio <= t["tick"] <= r["tick"]]
    i = next((i for i, t in enumerate(fase) if t["fase"] == "P"), None)
    if i is None or i == 0:
        raise ValueError("No hay transicion I->P observable.")
    previa, primera = fase[i-1], fase[i]
    if previa["fase"] != "I" or not 1 <= primera["tick"]-previa["tick"] <= 4:
        raise ValueError("La telemetria no acota el comienzo de pausa a cuatro ticks.")
    muestras = []
    pausas_cortas = 0
    for comienzo in range(previa["tick"]+1, primera["tick"]+1):
        if ti-comienzo < 5:
            pausas_cortas += 1
            continue
        muestra = min(comienzo+15, ti)
        # S(k) se obtuvo del modelo al terminar k-1, antes de aplicar A(k).
        if muestra-1 not in ticks_por_k:
            raise ValueError(f"Falta verdad previa a S({muestra}).")
        valor = ticks_por_k[muestra-1]["verdad"]["paw"]
        muestras.append((muestra, valor))
    return muestras, pausas_cortas


def analizar(ruta, descartar=5, duracion_minima=300):
    ticks, resumenes, telemetria, parametros = [], [], [], []
    presentaciones, fin, inicio = [], None, None
    errores = []
    with ruta.open(encoding="utf-8-sig") as archivo:
        for linea in archivo:
            d = json.loads(linea)
            tipo = d.get("tipo")
            if tipo == "inicio":
                inicio = d
            elif tipo == "presentacion":
                presentaciones.append(d)
            elif tipo == "fin":
                fin = d
            elif tipo in ("ensayo_saturacion", "inyeccion_saturacion"):
                errores.append("Esta captura contiene una falla inyectada; usar las corridas normales.")
            elif tipo == "tick":
                ticks.append(d)
            elif tipo == "rx":
                destinos = {"R": resumenes, "T": telemetria, "P": parametros}
                if d.get("trama") in destinos:
                    destinos[d["trama"]].append(d["campos"])
    if not inicio or inicio.get("modo") != "prueba":
        errores.append("Falta inicio de modo prueba.")
    if not presentaciones or any(d.get("fw") not in VERSIONES for d in presentaciones):
        errores.append(f"Firmware no admitido; versiones: {sorted(VERSIONES)}.")
    if not fin or fin.get("motivo") != "FIN":
        errores.append("La corrida no termino con FIN.")
    if len(ticks)*DT_MS/1000 < duracion_minima:
        errores.append(f"La captura contiene menos de {duracion_minima} s.")
    if any(x["k"] != i for i, x in enumerate(ticks)):
        errores.append("Ticks omitidos, duplicados o fuera de orden en la captura.")
    if fin:
        if fin.get("ticks") != len(ticks):
            errores.append("La cantidad de ticks del cierre no coincide con la captura.")
        if fin.get("tramas_invalidas", 0) or fin.get("reinicios", 0):
            errores.append("La captura tiene tramas invalidas o reinicios.")
        if fin.get("plazos_vencidos", 0) > .05*len(ticks):
            errores.append("La captura excede el 5% de plazos vencidos.")
    if not parametros:
        errores.append("Falta trama P.")
    elif len({tuple(p.get(k) for k in ("vt_ml", "fr_x10", "ie_x10", "peep_x10", "plim_x10", "fio2_pct"))
              for p in parametros}) != 1:
        errores.append("Este verificador requiere consignas constantes durante la corrida.")
    if len({r["tick"] for r in resumenes}) != len(resumenes):
        errores.append("Hay resumenes R con tick duplicado.")
    if len({t["tick"] for t in telemetria}) != len(telemetria):
        errores.append("Hay telemetria T con tick duplicado.")
    if errores:
        raise ValueError(" ".join(dict.fromkeys(errores)))

    por_k = {x["k"]: x for x in ticks}
    comienzos = inicios_ciclo(ticks)
    filas = []
    for n, (a, b) in enumerate(zip(comienzos, comienzos[1:]), 1):
        if n <= descartar:
            continue
        segmento = ticks[a:b]
        k0, k1 = segmento[0]["k"], segmento[-1]["k"]
        fila = {"ciclo": n, "inicio_tick": k0, "final_tick": k1}
        try:
            r = asociar_resumen(resumenes, k0, k1)
        except ValueError as e:
            fila.update({"error_ciclo": str(e), "medidas": {
                m: {"estado": "FALTA_RESUMEN", "error_abs_max": None, "referencias": []}
                for m in METRICAS}})
            filas.append(fila)
            continue
        fila["resumen_tick"] = r["tick"]
        p = next((p for p in reversed(parametros) if p["tick"] <= k0), None)
        if p is None:
            raise ValueError(f"Ciclo {n}: no tiene parametros vigentes.")
        # Referencia de VTe usada por el informe docente, con su redondeo a 0.1 mL.
        v0 = segmento[0]["verdad"]["v_pulmon"]
        volumen_real = round(max(x["verdad"]["v_pulmon"] for x in segmento)-v0, 1)
        pico_real = max(x["verdad"]["paw"] for x in segmento)
        pico_medido = r["ppico_x10"]/10 if numero(r.get("ppico_x10")) else None
        meseta_medida = r["pmeseta_x10"]/10 if numero(r.get("pmeseta_x10")) else None
        fila.update({"vte_informado_ml": r.get("vte_ml"), "vte_referencia_banco_ml": volumen_real,
                     "pico_informado_cmH2O": pico_medido, "pico_real_cmH2O": pico_real,
                     "meseta_informada_cmH2O": meseta_medida,
                     "maximo_alveolar_diagnostico_cmH2O": max(x["verdad"]["palv"] for x in segmento)})
        medidas = {"vte": comparar_vte(r.get("vte_ml"), volumen_real),
                   "pico": comparar(pico_medido, [pico_real], 2, .04)}
        try:
            muestras, cortas = referencias_meseta(r, p, telemetria, por_k)
            referencias = [valor for _, valor in muestras]
            if not muestras and cortas:
                medidas["meseta"] = {"estado": "PAUSA_CORTA_CORRECTA" if meseta_medida is None else "FALLA",
                                      "error_abs_max": None, "referencias": []}
            else:
                medidas["meseta"] = comparar(meseta_medida, referencias, 2, .04)
                if cortas and medidas["meseta"]["estado"] == "OK":
                    medidas["meseta"]["estado"] = "INDETERMINADO"
            if muestras:
                fila["meseta_muestra_tick_min"] = min(t for t, _ in muestras)
                fila["meseta_muestra_tick_max"] = max(t for t, _ in muestras)
        except ValueError as e:
            medidas["meseta"] = {"estado": "SIN_REFERENCIA", "error_abs_max": None,
                                  "referencias": [], "motivo": str(e)}
        fila["medidas"] = medidas
        filas.append(fila)

    if not filas:
        raise ValueError("No hay ciclos completos suficientes despues del descarte.")
    estadisticas = {}
    for metrica in METRICAS:
        medidas = [(f["ciclo"], f["medidas"][metrica]) for f in filas]
        estados = {}
        for _, m in medidas:
            estados[m["estado"]] = estados.get(m["estado"], 0)+1
        con_error = [(n, m) for n, m in medidas if m.get("error_abs_max") is not None]
        peor = max(con_error, key=lambda x: x[1]["error_abs_max"]) if con_error else None
        estadisticas[metrica] = {"ok": all(m["estado"] == "OK" for _, m in medidas),
                                 "estados": estados,
                                 "error_abs_max": peor[1]["error_abs_max"] if peor else None,
                                 "ciclo_peor_error": peor[0] if peor else None,
                                 "tolerancia_en_peor_error": peor[1].get("tolerancia_en_peor_error") if peor else None}
    resultado = {"ok": all(m["ok"] for m in estadisticas.values()),
                 "captura": str(ruta.resolve()), "sha256_captura": hashlib.sha256(ruta.read_bytes()).hexdigest(),
                 "firmware": presentaciones[0]["fw"], "escenario": inicio.get("escenario"),
                 "paciente": inicio.get("paciente"), "parametros": parametros[0],
                 "duracion_s": len(ticks)*DT_MS/1000,
                 "ciclos_completos": max(0, len(comienzos)-1), "ciclos_descartados": descartar,
                 "ciclos_evaluados": len(filas), "metricas": estadisticas,
                 "plazos_vencidos": fin.get("plazos_vencidos", 0),
                 "referencia_meseta": "paw antes de S al final de pausa; todas las muestras compatibles con T",
                 "detalle": filas}
    return resultado


def escribir_csv(ruta, filas):
    salida = []
    for fila in filas:
        plana = {k: v for k, v in fila.items() if k != "medidas"}
        for nombre, m in fila["medidas"].items():
            for k in ("estado", "error_abs_max", "tolerancia_en_peor_error", "motivo"):
                plana[nombre+"_"+k] = m.get(k)
            refs = m.get("referencias", [])
            plana[nombre+"_referencia_min"] = min(refs) if refs else None
            plana[nombre+"_referencia_max"] = max(refs) if refs else None
        salida.append(plana)
    columnas = list(dict.fromkeys(k for f in salida for k in f))
    with ruta.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columnas)
        writer.writeheader()
        writer.writerows(salida)


def seleccionar_captura(entrada):
    if entrada.is_file():
        return entrada
    candidatas = list(entrada.glob("banco_*.jsonl"))
    if not candidatas:
        raise ValueError(f"No hay banco_*.jsonl en {entrada}.")
    return max(candidatas, key=lambda p: p.stat().st_mtime)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capturas", type=Path, nargs="+", required=True,
                        help="Archivos JSONL o carpetas (se usa la captura mas reciente).")
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    resultados, usadas = [], set()
    for entrada in args.capturas:
        try:
            ruta = seleccionar_captura(entrada)
            if ruta.resolve() in usadas:
                raise ValueError("La misma captura fue seleccionada mas de una vez.")
            usadas.add(ruta.resolve())
            print("Captura:", ruta)
            r = analizar(ruta)
            detalle = r.pop("detalle")
            csv_path = args.salida / (ruta.stem+"_precision.csv")
            escribir_csv(csv_path, detalle)
            r["detalle_csv"] = str(csv_path)
            print("OK" if r["ok"] else "PENDIENTE", entrada.name,
                  "ciclos:", r["ciclos_evaluados"],
                  "; ".join(f"{m}={r['metricas'][m]['estados']}" for m in METRICAS))
            resultados.append(r)
        except (OSError, ValueError, KeyError, TypeError, IndexError, ZeroDivisionError) as e:
            resultados.append({"ok": False, "entrada": str(entrada), "error": str(e)})
            print("FALLO", entrada, str(e))
    global_ok = bool(resultados) and all(r["ok"] for r in resultados)
    documento = {"ok": global_ok, "criterios": {
        "vte": "error <= 4 + 0.15*VT_real mL; VT_real > 50 mL; referencia del banco",
        "pico": "error <= 2 + 0.04*abs(pico_real) cmH2O",
        "meseta": "error <= 2 + 0.04*abs(paw_real_fin_pausa) cmH2O para todas las muestras compatibles",
        "descarte": "primeros 5 ciclos; ultimo ciclo incompleto excluido"},
        "capturas": resultados}
    resumen = args.salida / "verificacion_mediciones.json"
    resumen.write_text(json.dumps(documento, indent=2, ensure_ascii=True)+"\n", encoding="utf-8")
    print("Resumen:", resumen)
    print("OK: precision por ciclo verificada en todas las capturas." if global_ok else
          "VALIDACION PENDIENTE: hay fallos, datos ausentes o referencias indeterminadas.")
    return 0 if global_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
