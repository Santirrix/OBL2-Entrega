"""Curves of the report from the 0.12.8 final battery (resultados/bateria0128_s3 and _s4).

Reads muestras_*.csv inside each case's captura_001.zip, as written by the bench, and plots pressure, flow and
lung volume. Same style as curvas.py (0.12.4 freeze).
Usage: python curvas_0128.py <repo>/resultados <repo>/informe/latex/figuras
"""
import csv
import io
import sys
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

src = Path(sys.argv[1])
out = Path(sys.argv[2])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})


def leer(bateria, caso):
    z = zipfile.ZipFile(src / bateria / f"prueba02_{caso}" / "captura_001.zip")
    n = [x for x in z.namelist() if x.startswith("muestras")][0]
    return list(csv.DictReader(io.TextIOWrapper(z.open(n), encoding="utf-8")))


def grafico(filas, t0, t1, nombre, titulo, marcas=()):
    sel = [f for f in filas if t0 <= float(f["t"]) <= t1]
    t = [float(f["t"]) for f in sel]
    paw = [float(f["paw"]) for f in sel]
    q = [float(f["q_paciente"]) for f in sel]
    v = [float(f["v_pulmon"]) for f in sel]
    fig, ax = plt.subplots(3, 1, figsize=(7.0, 4.6), sharex=True)
    ax[0].plot(t, paw, color="#1f4e79", lw=0.9)
    ax[0].set_ylabel("Presión\n[cmH$_2$O]")
    ax[1].plot(t, q, color="#1f4e79", lw=0.9)
    ax[1].axhline(0, color="0.6", lw=0.5)
    ax[1].set_ylabel("Flujo\n[L/min]")
    ax[2].plot(t, v, color="#1f4e79", lw=0.9)
    ax[2].set_ylabel("Vol. pulmonar\n[mL]")
    ax[2].set_xlabel("Tiempo [s]")
    for a in ax:
        a.grid(True, lw=0.3, color="0.85")
        for tm, _ in marcas:
            a.axvline(tm, color="#c00000", lw=0.8, ls="--")
    for tm, txt in marcas:
        ax[0].text(tm, ax[0].get_ylim()[1], " " + txt, color="#c00000", va="top", fontsize=8)
    fig.suptitle(titulo, fontsize=9)
    fig.tight_layout()
    fig.savefig(out / nombre, dpi=200)
    plt.close(fig)
    print(nombre, len(sel), "muestras; paw max", max(paw), "v max", max(v))


S3, S4 = "bateria0128_s3", "bateria0128_s4"
for caso, titulo in [
    ("sano", "Sano: 400 mL, 20 rpm, I:E 1:2, PEEP 15, FiO2 100 %"),
    ("sdra", "SDRA: 300 mL, 20 rpm, I:E 1:2, PEEP 10, FiO2 60 %"),
    ("epoc", "EPOC: 400 mL, 12 rpm, I:E 1:3, PEEP 5, FiO2 40 %"),
]:
    grafico(leer(S3, caso), 100.0, 110.0, f"curvas_{caso}.png", titulo)

grafico(leer(S4, "sano_encadenados"), 55.0, 110.0, "curvas_eventos.png",
        "Sano con eventos encadenados: aumento de R ×5 y caída de O2 (semilla 4)",
        marcas=[(60.21, "R×5"), (65.53, "O2=0"), (95.53, "fin O2"), (100.21, "fin R")])

# Isolated events of the healthy patient (seed 3): start 60 + (i % 3)·0.37 s, end 30 s later (bateria_final.plan).
for caso, inicio, titulo in [
    ("sano_desconexion", 60.37, "Sano: desconexión"),
    ("sano_fuga", 60.0, "Sano: fuga con R = 20"),
    ("sano_caida_aire", 60.37, "Sano: caída del aire a 0 bar"),
    ("sano_falla_alimentacion", 60.74, "Sano: falla de alimentación"),
]:
    grafico(leer(S3, caso), inicio - 5, inicio + 40, f"curvas_{caso}.png", f"{titulo} (semilla 3)",
            marcas=[(inicio, "evento"), (inicio + 30, "fin")])
