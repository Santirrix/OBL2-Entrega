"""Ajusta dp=a*Q+b*Q*abs(Q) usando emboladas de referencia de 1 L."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev

def plan_jeringa():
    inicio = 2.0
    plan = []
    for duracion in (3.0, 1.5, 1.0):
        for repeticion in range(3):
            for sentido in (1, -1):
                plan.append((inicio, duracion, repeticion, sentido))
                inicio += duracion + 2.0
    return plan

def flujo(dp, a, b):
    magnitud = 2 * abs(dp) / (a + math.sqrt(a * a + 4 * b * abs(dp)))
    return math.copysign(magnitud, dp)

def volumen(puntos, a, b):
    total = 0.0
    for (t0, dp0), (t1, dp1) in zip(puntos, puntos[1:]):
        total += (flujo(dp0, a, b) + flujo(dp1, a, b)) * 0.5 * (t1 - t0) / 60
    return total

def ajustar(csv_path, escala, dt):
    with csv_path.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        necesarios = {"tick", "dp", "paw_mv", "pres_mv"}
        if not necesarios.issubset(lector.fieldnames or []):
            raise ValueError("Faltan columnas de lecturas crudas.")
        filas = [{k: float(fila[k]) for k in necesarios} for fila in lector]
    if len(filas) != 7200 or any(f["tick"] != i for i, f in enumerate(filas)):
        raise ValueError("Se requiere una corrida completa de jeringa de 7200 ticks consecutivos.")
    ceros = [f for f in filas if f["tick"] * dt < 2]
    cero = mean(f["dp"] for f in ceros) / escala
    puntos = [(f["tick"] * dt, f["dp"] / escala - cero) for f in filas]
    emboladas = []
    for inicio, duracion, repeticion, sentido in plan_jeringa():
        # Incluye un tick previo y 0,5 s de reposo posterior como el informe del banco.
        seleccion = [(t, dp) for t, dp in puntos if inicio - dt - 1e-7 <= t <= inicio + duracion + 0.5 + 1e-7]
        emboladas.append((seleccion, repeticion, sentido, duracion))
    entrenamiento = [(p, sentido) for p, rep, sentido, _ in emboladas if rep < 2]

    def evaluar(log_r):
        r = math.exp(log_r)
        integrales = [sentido * volumen(p, 1, r) for p, sentido in entrenamiento]
        # Q(dp,a,r*a*a)=Q(dp,1,r)/a.
        a = sum(v*v for v in integrales) / sum(integrales)
        error = sum((v / a - 1)**2 for v in integrales)
        return error, a, r * a * a

    izquierda, derecha = -12.0, 0.0
    proporcion = (math.sqrt(5) - 1) / 2
    for _ in range(90):
        x1 = derecha - proporcion * (derecha - izquierda)
        x2 = izquierda + proporcion * (derecha - izquierda)
        if evaluar(x1)[0] < evaluar(x2)[0]:
            derecha = x2
        else:
            izquierda = x1
    _, a, b = evaluar((izquierda + derecha) / 2)
    resumen = []
    for numero, (p, rep, sentido, duracion) in enumerate(emboladas, 1):
        v_ml = volumen(p, a, b) * 1000
        resumen.append({"embolada": numero, "sentido": sentido, "duracion_s": duracion,
                        "uso": "ajuste" if rep < 2 else "verificacion",
                        "volumen_ml": v_ml, "error_pct": (sentido * v_ml - 1000) / 10})
    return {
        "origen": str(csv_path), "escala_dp": escala, "dt_s": dt,
        "dp_cero_pa": cero, "dp_ruido_sd_pa": stdev(f["dp"] / escala for f in ceros),
        "paw_offset_mv": mean(f["paw_mv"] for f in ceros) - 200,
        "pres_offset_mv": mean(f["pres_mv"] for f in ceros) - 200,
        "a_pa_por_lmin": a, "b_pa_por_lmin_cuadrado": b,
        "max_dp_abs_pa": max(abs(dp) for _, dp in puntos), "emboladas": resumen
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--escala-dp", type=float, default=60)
    parser.add_argument("--dt-ms", type=float, default=10)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    if args.escala_dp <= 0 or args.dt_ms != 10:
        parser.error("Usar escala positiva y dt=10 ms para el plan de jeringa de este banco.")
    try:
        resultado = ajustar(args.csv, args.escala_dp, args.dt_ms / 1000)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error de calibracion: {error}\n")
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(resultado, indent=2), encoding="utf-8")
    print(json.dumps(resultado, indent=2))

if __name__ == "__main__":
    main()
