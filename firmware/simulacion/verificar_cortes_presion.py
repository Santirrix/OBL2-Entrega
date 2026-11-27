"""Valida la separacion prev/corte y su correspondencia con el motivo de fin."""
import argparse
import itertools
import json
from pathlib import Path
import re

VERSIONES = {"0.9.1-presion", "0.9.11-com"}
PATRON = re.compile(r"^prev=([01]) corte=([01]) fin=([0-6]) pulso=([01]) autopeep=([01])(?: cont=([01]))?$")


def analizar_cortes(ruta, esperar_corte=False, descartar=5):
    resumenes, diagnosticos, errores = {}, {}, []
    version, fin = None, None
    with Path(ruta).open(encoding="utf-8-sig") as f:
        for linea in f:
            d = json.loads(linea)
            if d.get("tipo") == "presentacion":
                version = d["fw"]
            if d.get("tipo") == "fin":
                fin = d
            if d.get("tipo") != "rx":
                continue
            c = d["campos"]
            if d["trama"] == "R":
                if c["tick"] in resumenes:
                    errores.append("R duplicada")
                resumenes[c["tick"]] = c
            if d["trama"] == "D" and c.get("texto", "").startswith("prev="):
                m = PATRON.fullmatch(c["texto"])
                if not m:
                    errores.append(f"D de presion invalida: {c}")
                    continue
                if c["tick"] in diagnosticos:
                    errores.append("D de presion duplicada")
                diagnosticos[c["tick"]] = dict(zip(
                    ("prev", "corte", "fin", "pulso", "autopeep"), map(int, m.groups()[:5])))
    if version not in VERSIONES:
        errores.append(f"Version inesperada: {version}")
    if not fin or fin.get("motivo") != "FIN":
        errores.append("La corrida no termino con FIN")
    if fin and (fin.get("tramas_invalidas", 0) or fin.get("reinicios", 0)):
        errores.append("Hay tramas invalidas o reinicios")
    if set(resumenes) != set(diagnosticos):
        errores.append("No hay exactamente un D de presion por R")
    for tick, d in diagnosticos.items():
        if bool(d["corte"]) != (d["fin"] in (4, 6)):
            errores.append(f"Tick {tick}: corte y motivo inconsistentes")
        if d["corte"] and not d["prev"]:
            errores.append(f"Tick {tick}: corte sin proteccion preventiva")
    seleccion = [(k, diagnosticos[k]) for k in sorted(resumenes)[descartar:]
                 if k in diagnosticos]
    if not seleccion:
        errores.append("Sin ciclos suficientes tras descarte")
    consecutivos = max_consecutivos = 0
    for _, d in seleccion:
        consecutivos = consecutivos+1 if d["corte"] else 0
        max_consecutivos = max(max_consecutivos, consecutivos)
    cortes = [k for k, d in seleccion if d["corte"]]
    if esperar_corte and max_consecutivos < 2:
        errores.append("No se verificaron dos cortes efectivos consecutivos")
    if not esperar_corte and cortes:
        errores.append("Hubo corte efectivo en un caso normal")
    return {"ok": not errores, "firmware": version, "ciclos_evaluados": len(seleccion),
            "bloqueos_preventivos": sum(d["prev"] for _, d in seleccion),
            "cortes_efectivos": len(cortes), "ticks_corte": cortes,
            "consecutivos_max": max_consecutivos,
            "motivos_fin": {str(i): sum(d["fin"] == i for _, d in seleccion) for i in range(7)},
            "errores": errores}


def comparar_referencia(actual, referencia):
    def registros(ruta, tipo):
        with Path(ruta).open(encoding="utf-8-sig") as f:
            for linea in f:
                d = json.loads(linea)
                if tipo == "tick" and d.get("tipo") == "tick":
                    yield {k: d[k] for k in ("k", "s", "a", "verdad")}
                elif tipo == "R" and d.get("tipo") == "rx" and d.get("trama") == "R":
                    yield d["campos"]
    diferencias = []
    contadores = {}
    for tipo in ("tick", "R"):
        total = 0
        for a, b in itertools.zip_longest(registros(actual, tipo), registros(referencia, tipo)):
            total += 1
            if a != b:
                diferencias.append(f"{tipo} registro {total}: distinto a referencia")
                break
        contadores[tipo] = total
    return {"ok": not diferencias, "comparados": contadores, "errores": diferencias}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captura", type=Path)
    parser.add_argument("--esperar-corte", action="store_true")
    parser.add_argument("--referencia", type=Path)
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    r = analizar_cortes(args.captura, args.esperar_corte)
    if args.referencia:
        r["regresion"] = comparar_referencia(args.captura, args.referencia)
        r["ok"] = r["ok"] and r["regresion"]["ok"]
    if args.salida:
        args.salida.write_text(json.dumps(r, indent=2)+"\n", encoding="utf-8")
    print("OK" if r["ok"] else "FALLO", json.dumps(r))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
