"""Estima caudales y subida por tick desde pulsos y pres_mv del CSV."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev

def analizar(ruta, equipo_path):
    equipo = json.loads(equipo_path.read_text(encoding="utf-8-sig"))
    v_res = float(equipo["volumen_reservorio_l"])
    if v_res <= 0:
        raise ValueError("Volumen de reservorio inválido.")
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    if len(filas) < 500 or any(int(f["tick"]) != i for i, f in enumerate(filas)):
        raise ValueError("Se requiere una corrida completa de al menos 5 s, ticks consecutivos.")
    cero = mean(float(f["pres_mv"]) for f in filas[:200])
    pres = [(float(f["pres_mv"]) - cero) / 4500 for f in filas]
    if any(int(f["vinsp"]) for f in filas):
        raise ValueError("La inspiración debe estar cerrada durante este ensayo.")
    if any(int(f["vaire"]) and int(f["vo2"]) for f in filas):
        raise ValueError("Ambas líneas abiertas simultáneamente.")
    if max(pres) >= .802:
        raise ValueError("La presión alcanzó el límite de 0,8 bar.")
    pulsos = []
    i = 200
    while i < len(filas):
        gas = "aire" if int(filas[i]["vaire"]) else "o2" if int(filas[i]["vo2"]) else None
        if gas is None:
            i += 1
            continue
        inicio = i
        while i < len(filas) and int(filas[i]["vaire" if gas == "aire" else "vo2"]):
            i += 1
        if i - inicio != 5:
            continue  # El llenado inicial es más largo que los pulsos medidos.
        if inicio < 5 or i + 5 > len(filas):
            raise ValueError("Faltan muestras de reposo alrededor de un pulso.")
        if any(int(f["vaire"]) or int(f["vo2"]) for f in filas[inicio-5:inicio] + filas[i:i+5]):
            raise ValueError("Se requieren ventanas con ambas líneas cerradas.")
        p0, p1 = mean(pres[inicio-5:inicio]), mean(pres[i:i+5])
        delta = p1 - p0
        if delta <= 0:
            raise ValueError("Pulso sin incremento positivo de presión.")
        pulsos.append({"gas": gas, "tick_inicio": inicio, "ticks_abierto": 5,
                       "pres_inicial_bar": p0, "pres_final_bar": p1,
                       "subida_bar_tick": delta / 5,
                       "caudal_lmin": v_res * delta / 1.01325 * 60 / .05})
    resultado = {"origen": str(ruta), "volumen_reservorio_l": v_res,
                 "cero_pres_mv": cero, "pres_max_bar": max(pres), "pulsos": pulsos,
                 "condiciones": "Caudal equivalente a 1,01325 bar absolutos y la temperatura del ensayo."}
    for gas in ("aire", "o2"):
        grupo = [p for p in pulsos if p["gas"] == gas]
        if len(grupo) != 3:
            raise ValueError(f"Se esperaban tres pulsos de {gas}; se encontraron {len(grupo)}.")
        q = [p["caudal_lmin"] for p in grupo]
        resultado[gas] = {"caudal_lmin": mean(q), "desviacion_lmin": stdev(q),
                          "dispersion_relativa_pct": max(abs(v-mean(q)) for v in q) / mean(q) * 100,
                          "subida_bar_tick": mean(p["subida_bar_tick"] for p in grupo)}
    return resultado

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("--equipo", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    args = p.parse_args()
    try:
        resultado = analizar(args.csv, args.equipo)
    except (OSError, ValueError, KeyError) as error:
        p.exit(1, f"Calibracion fallida: {error}\n")
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(resultado, indent=2), encoding="utf-8")
    for gas in ("aire", "o2"):
        r = resultado[gas]
        print(f"{gas}: {r['caudal_lmin']:.2f} L/min; {r['subida_bar_tick']:.6f} bar/tick; dispersion {r['dispersion_relativa_pct']:.2f}%")
    print("Se obtuvieron tres mediciones por línea. Comparar con diseño y revisar diagnóstico mix=FIN.")

if __name__ == "__main__":
    main()
