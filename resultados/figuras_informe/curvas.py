"""Genera las figuras de curvas por escenario desde muestras_*.csv de las capturas del congelamiento 0.12.4."""
import csv, io, sys, zipfile
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src = Path(sys.argv[1])
out = Path(sys.argv[2])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})


def leer(zipname):
    z = zipfile.ZipFile(src / zipname)
    n = [x for x in z.namelist() if x.startswith("muestras")][0]
    filas = list(csv.DictReader(io.TextIOWrapper(z.open(n), encoding="utf-8")))
    return filas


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
        for tm, txt in marcas:
            a.axvline(tm, color="#c00000", lw=0.8, ls="--")
    for tm, txt in marcas:
        ax[0].text(tm, ax[0].get_ylim()[1], " " + txt, color="#c00000", va="top", fontsize=8)
    fig.suptitle(titulo, fontsize=9)
    fig.tight_layout()
    fig.savefig(out / nombre, dpi=200)
    plt.close(fig)
    print(nombre, len(sel), "muestras; paw max", max(paw), "q range", min(q), max(q), "v max", max(v))


for zipn, nombre, titulo in [
    ("semilla3_sano.zip", "curvas_sano.png", "Sano: 400 mL, 20 rpm, I:E 1:2, PEEP 15, FiO2 100 %"),
    ("semilla3_sdra.zip", "curvas_sdra.png", "SDRA: 300 mL, 20 rpm, I:E 1:2, PEEP 10, FiO2 60 %"),
    ("semilla3_epoc.zip", "curvas_epoc.png", "EPOC: 400 mL, 12 rpm, I:E 1:3, PEEP 5, FiO2 40 %"),
]:
    grafico(leer(zipn), 100.0, 110.0, nombre, titulo)

f = leer("semilla4_sano_encadenados.zip")
grafico(f, 55.0, 110.0, "curvas_eventos.png",
        "Sano con eventos encadenados: aumento de R ×5 y caída de O2 (semilla 4)",
        marcas=[(60.21, "R×5"), (65.53, "O2=0"), (95.53, "fin O2"), (100.21, "fin R")])
