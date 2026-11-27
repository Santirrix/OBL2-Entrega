"""Ajuste de dos puntos de la celda O2 y verificación del retorno a aire."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev

def ajustar(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    if len(filas) != 21000 or any(int(f["tick"]) != i for i, f in enumerate(filas)):
        raise ValueError("Se requieren los 21000 ticks consecutivos del modo calibracion_o2.")
    ventanas = []
    for nombre, inicio, fin, referencia in (
        ("aire_ajuste", 40, 60, 20.95),
        ("oxigeno_ajuste", 130, 150, 100),
        ("aire_verificacion", 190, 210, 20.95),
    ):
        datos = [float(f["o2_uv"]) for f in filas if inicio <= int(f["tick"]) * .01 < fin]
        ventanas.append({"nombre": nombre, "inicio_s": inicio, "fin_s": fin,
                         "referencia_pct": referencia, "media_uv": mean(datos),
                         "desviacion_uv": stdev(datos), "muestras": len(datos)})
    aire, oxigeno, retorno = ventanas
    span = oxigeno["media_uv"] - aire["media_uv"]
    if span <= 0:
        raise ValueError("El punto de oxigeno debe superar al de aire.")
    ganancia = 79.05 / span
    offset = 20.95 - ganancia * aire["media_uv"]
    for ventana in ventanas:
        ventana["concentracion_pct"] = ganancia * ventana["media_uv"] + offset
        ventana["error_pp"] = ventana["concentracion_pct"] - ventana["referencia_pct"]
    return {"origen": str(ruta), "ganancia_pct_por_uv": ganancia, "offset_pct": offset,
            "ventanas": ventanas,
            "alcance": "Aire y oxigeno de referencia a presion atmosferica; lote01."}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("--salida", type=Path, required=True)
    args = p.parse_args()
    try:
        resultado = ajustar(args.csv)
    except (ValueError, KeyError, OSError) as error:
        p.exit(1, f"Error de calibracion: {error}\n")
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(resultado, indent=2), encoding="utf-8")
    print(json.dumps(resultado, indent=2))

if __name__ == "__main__":
    main()
