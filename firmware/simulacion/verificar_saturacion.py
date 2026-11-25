"""Comprueba S saturada, R.VTe ausente y recuperacion en la misma captura."""
import argparse
import json
from pathlib import Path


def verificar(ruta):
    inyecciones = {}
    muestras = {}
    resumenes = []
    fin = None
    version = None
    with Path(ruta).open(encoding="utf-8-sig") as archivo:
        for linea in archivo:
            d = json.loads(linea)
            tipo = d.get("tipo")
            if tipo == "presentacion":
                version = d.get("fw")
            elif tipo == "inyeccion_saturacion":
                inyecciones[d["k"]] = d
            elif tipo == "tick":
                muestras[d["k"]] = d["s"][0]
            elif tipo == "rx" and d.get("trama") == "R":
                resumenes.append(d["campos"])
            elif tipo == "fin":
                fin = d

    errores = []
    if version not in ("0.9-control-aj4", "0.9.1-presion", "0.9.11-com"):
        errores.append(f"Version inesperada: {version!r}.")
    if not inyecciones:
        errores.append("No hay inyecciones: este ensayo no prueba la saturacion.")
    for tick, d in inyecciones.items():
        if muestras.get(tick) != -30000 or d.get("dp_inyectado") != -30000:
            errores.append(f"Tick {tick}: no se registro la S saturada esperada.")
        if d.get("fase_observada") != "E":
            errores.append(f"Tick {tick}: no se documento fase espiratoria.")
        if not 0 < tick - d.get("tick_fase", tick) <= 4:
            errores.append(f"Tick {tick}: la evidencia de fase esta desactualizada.")
    anterior = -1
    cubiertas = set()
    afectados = []
    normales = []
    for r in resumenes:
        tick = r["tick"]
        dentro = {k for k in inyecciones if anterior < k <= tick}
        if dentro:
            cubiertas.update(dentro)
            afectados.append(tick)
            if not isinstance(r.get("vti_ml"), int):
                errores.append(f"R tick {tick}: VTi invalido; no se aislo una falla espiratoria.")
            if r.get("vte_ml", "campo_ausente") is not None:
                errores.append(f"R tick {tick}: VTe debe ser vacio, recibido {r.get('vte_ml')}.")
        else:
            if not isinstance(r.get("vte_ml"), int):
                errores.append(f"R tick {tick}: VTe ausente sin inyeccion en el ciclo.")
            else:
                normales.append(tick)
        anterior = tick
    if cubiertas != set(inyecciones):
        errores.append("Hay muestras inyectadas sin resumen R posterior.")
    if afectados:
        if not any(k < min(afectados) for k in normales):
            errores.append("Falta un VTe numerico antes de la falla.")
        if sum(k > max(afectados) for k in normales) < 2:
            errores.append("Faltan dos ciclos con VTe numerico despues de la falla.")
    else:
        errores.append("No hay respiraciones afectadas comprobadas.")
    if not fin or fin.get("motivo") != "FIN":
        errores.append("La corrida no termino con FIN.")
    if fin:
        for campo in ("tramas_invalidas", "reinicios"):
            if fin.get(campo, 0):
                errores.append(f"La captura registra {campo}: {fin[campo]}.")
        if fin.get("plazos_vencidos", 0) > .05 * fin.get("ticks", 0):
            errores.append("Plazos vencidos por encima del 5%.")
    return {"ok": not errores, "firmware": version,
            "muestras_inyectadas": sorted(inyecciones),
            "resumenes_vte_vacio": afectados,
            "resumenes_vte_numerico": normales,
            "errores": errores}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captura", type=Path)
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    resultado = verificar(args.captura)
    if args.salida:
        args.salida.write_text(json.dumps(resultado, indent=2) + "\n", encoding="utf-8")
    print("OK" if resultado["ok"] else "FALLO", json.dumps(resultado, ensure_ascii=True))
    return 0 if resultado["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
