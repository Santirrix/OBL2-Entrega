"""Estima ceros a partir de las lecturas crudas del CSV del modo jeringa."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev

def estimar(ruta, escala_dp):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        requeridos = {"t", "dp", "paw_mv", "pres_mv"}
        if not requeridos.issubset(lector.fieldnames or []):
            raise ValueError("El CSV debe contener t, dp, paw_mv y pres_mv.")
        filas = []
        for fila in lector:
            t = float(fila["t"])
            if 0 <= t < 2:
                filas.append({campo: float(fila[campo]) for campo in requeridos})
    if len(filas) < 100:
        raise ValueError("Se requieren al menos 100 lecturas en los primeros 2 segundos.")
    resultado = {"archivo": str(ruta), "muestras": len(filas), "escala_dp": escala_dp}
    for campo in ("dp", "paw_mv", "pres_mv"):
        valores = [fila[campo] for fila in filas]
        resultado[campo] = {"media": mean(valores), "desviacion": stdev(valores)}
    resultado["dp_cero_pa"] = resultado["dp"]["media"] / escala_dp
    resultado["paw_offset_mv"] = resultado["paw_mv"]["media"] - 200
    resultado["pres_offset_mv"] = resultado["pres_mv"]["media"] - 200
    return resultado

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--escala-dp", type=float, required=True,
                        help="Valor recibido en K; cuentas por Pa.")
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    if args.escala_dp <= 0:
        parser.error("--escala-dp debe ser positivo.")
    try:
        resultado = estimar(args.csv, args.escala_dp)
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, f"Error de calibracion: {error}\n")
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(resultado, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
