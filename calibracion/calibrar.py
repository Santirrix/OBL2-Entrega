"""Genera constantes trazables desde tres logs del mismo juego de sensores."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
import time
from ajustar_flujo import ajustar as ajustar_flujo
from ajustar_o2 import ajustar as ajustar_o2
from analizar_mezclador import analizar

def leer_log(ruta, juego, modo):
    with ruta.open(encoding="utf-8-sig") as archivo:
        registros = [json.loads(l) for l in archivo]
    if any((r.get("tipo") == "presentacion" and str(r.get("fw", "")).startswith("0.10")) or (r.get("trama") == "D" and r.get("campos", {}).get("texto", "").startswith("sens=adc1 ")) for r in registros):
        raise ValueError("Captura ADC: usar recalibrar_o2_adc.py para O2 y calibrar_fm_adc.py para flujo/mezclador; conservar las herramientas anteriores para evidencias historicas.")
    inicio = next((r for r in registros if r.get("tipo") == "inicio"), None)
    fin = next((r for r in reversed(registros) if r.get("tipo") == "fin"), None)
    if not inicio or inicio.get("juego_sensores") != juego or inicio.get("modo") != modo:
        raise ValueError(f"{ruta.name}: juego o modo incorrecto.")
    if not fin or fin.get("motivo") != "FIN":
        raise ValueError(f"{ruta.name}: falta FIN.")
    ticks = [r for r in registros if r.get("tipo") == "tick"]
    if any(r["k"] != i or len(r["s"]) != 5 or len(r["a"]) != 5 for i, r in enumerate(ticks)):
        raise ValueError(f"{ruta.name}: ticks discontinuos o campos incompletos.")
    if not ticks or any(not all(isinstance(v, (int,float)) and math.isfinite(v) for v in r["s"]+r["a"]) for r in ticks):
        raise ValueError(f"{ruta.name}: muestras vacías o valores no finitos.")
    esperados = {"jeringa":7200, "calibracion_o2":21000}
    if modo in esperados and len(ticks) != esperados[modo]:
        raise ValueError(f"{ruta.name}: cantidad de ticks incorrecta para {modo}.")
    return inicio, ticks

def escribir_csv(ruta, ticks):
    campos = ["tick", "dp", "paw_mv", "pres_mv", "o2_uv", "din",
              "vo2", "vaire", "vinsp", "piloto", "buzzer"]
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(campos)
        for r in ticks:
            escritor.writerow([r["k"], *r["s"], *r["a"]])

def literal(valor):
    texto = format(valor, ".11g")
    if "." not in texto and "e" not in texto:
        texto += ".0"
    return texto + "f"

def generar(juego, flujo_path, o2_path, mezcla_path, equipo_path, salida):
    if not re.fullmatch(r"[\x20-\x7e]{1,37}", juego):
        raise ValueError("Juego: usar 1 a 37 caracteres ASCII imprimibles para la etiqueta D.")
    rutas = {"flujo": flujo_path, "o2": o2_path, "mezclador": mezcla_path}
    equipo = json.loads(equipo_path.read_text(encoding="utf-8-sig"))
    inicio_f, flujo = leer_log(flujo_path, juego, "jeringa")
    inicio_o, o2 = leer_log(o2_path, juego, "calibracion_o2")
    inicio_m, mezcla = leer_log(mezcla_path, juego, "prueba")
    if any(i["equipo"] != equipo for i in (inicio_f, inicio_o, inicio_m)):
        raise ValueError("equipo.json no coincide con el equipo registrado en los tres logs.")
    if any(any(r["a"][:4]) for r in flujo + o2):
        raise ValueError("Flujo/O2 requieren entradas, inspiración y piloto cerrados.")
    # Los CSV son intermediarios locales y contienen exclusivamente lecturas y comandos.
    salida.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=salida) as temporal:
        carpeta = Path(temporal)
        for nombre, ticks in (("flujo", flujo), ("o2", o2), ("mezclador", mezcla)):
            escribir_csv(carpeta / f"{nombre}.csv", ticks)
        cf = ajustar_flujo(carpeta / "flujo.csv", 60, .01)
        co = ajustar_o2(carpeta / "o2.csv")
        cm = analizar(carpeta / "mezclador.csv", equipo_path)
    constantes = {
        "DP_CERO_PA": cf["dp_cero_pa"], "FLUJO_A": cf["a_pa_por_lmin"],
        "FLUJO_B": cf["b_pa_por_lmin_cuadrado"],
        "PAW_CERO_MV": 200 + cf["paw_offset_mv"],
        "PRES_CERO_MV": 200 + cf["pres_offset_mv"],
        "O2_GANANCIA": co["ganancia_pct_por_uv"], "O2_OFFSET": co["offset_pct"],
        "CAUDAL_AIRE_LMIN": cm["aire"]["caudal_lmin"],
        "CAUDAL_O2_LMIN": cm["o2"]["caudal_lmin"],
        "SUBIDA_AIRE_BAR_TICK": cm["aire"]["subida_bar_tick"],
        "SUBIDA_O2_BAR_TICK": cm["o2"]["subida_bar_tick"],
    }
    if not all(math.isfinite(v) for v in constantes.values()):
        raise ValueError("El ajuste produjo constantes no finitas.")
    positivos = ("FLUJO_A","FLUJO_B","O2_GANANCIA","CAUDAL_AIRE_LMIN","CAUDAL_O2_LMIN",
                 "SUBIDA_AIRE_BAR_TICK","SUBIDA_O2_BAR_TICK")
    if any(constantes[k] <= 0 for k in positivos):
        raise ValueError("El ajuste produjo coeficientes incompatibles con la curva o los pulsos.")
    procedencia = {nombre: {"archivo": str(ruta.resolve()),
                            "sha256": hashlib.sha256(ruta.read_bytes()).hexdigest()}
                   for nombre, ruta in rutas.items()}
    contenido = '#pragma once\n// Generado por calibrar.py, protocolo de banco 1: dt=10 ms, escala=60.\n'
    contenido += f'const char JUEGO_SENSORES[] = {json.dumps(juego)};\n'
    for nombre, valor in constantes.items():
        contenido += f"const float {nombre} = {literal(valor)};\n"
    # No conservar rutas efímeras de los CSV intermediarios.
    for resumen, clave in ((cf, "flujo"), (co, "o2"), (cm, "mezclador")):
        resumen["origen"] = procedencia[clave]["archivo"]
    manifiesto = {"juego": juego, "constantes": constantes, "fuentes": procedencia,
                  "equipo": equipo, "dt_ms": 10, "escala_dp": 60,
                  "flujo": cf, "o2": co, "mezclador": cm,
                  "estado": "ajuste generado; validacion con otra semilla pendiente"}
    for nombre, texto in (
        ("coeficientes.json", json.dumps(manifiesto, indent=2, ensure_ascii=False) + "\n"),
        ("calibracion_sensores.h", contenido),
    ):
        destino = salida / nombre
        temporal = salida / (nombre + ".tmp")
        with temporal.open("w", encoding="utf-8", newline="\n") as archivo:
            archivo.write(texto)
        temporal.replace(destino)
    return manifiesto

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--juego", required=True)
    parser.add_argument("--flujo", type=Path, required=True)
    parser.add_argument("--o2", type=Path, required=True)
    parser.add_argument("--mezclador", type=Path, required=True)
    parser.add_argument("--equipo", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    inicio = time.perf_counter()
    try:
        generar(args.juego, args.flujo, args.o2, args.mezclador, args.equipo, args.salida)
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, f"Calibracion fallida: {error}\n")
    print(f"Constantes de {args.juego} generadas en {args.salida} ({time.perf_counter()-inicio:.2f} s).")
    print("Copiar calibracion_sensores.h al sketch, recompilar y validar con otra semilla.")

if __name__ == "__main__":
    main()
