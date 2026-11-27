"""Verifica el O2 informado en D, sin recalcular los coeficientes."""
import argparse
import json
from pathlib import Path
import re


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl", type=Path)
    p.add_argument("--tolerancia-pp", type=float, default=3)
    args = p.parse_args()
    if args.tolerancia_pp <= 0:
        p.error("Usar tolerancia positiva.")
    try:
        registros = [json.loads(l) for l in args.jsonl.open(encoding="utf-8-sig")]
        if not any(r.get("tipo") == "presentacion" and r.get("fw") == "0.6-o2" for r in registros):
            raise ValueError("El registro no identifica firmware 0.6-o2.")
        if not any(r.get("tipo") == "fin" and r.get("motivo") == "FIN" for r in registros):
            raise ValueError("La corrida no finalizó con FIN.")
        muestras = []
        for r in registros:
            c = r.get("campos", {})
            if r.get("trama") == "D":
                m = re.search(r"(?:^| )o2_x100=(-?\d+)(?: |$)", c.get("texto", ""))
                if m:
                    muestras.append((c["tick"] * .01, int(m[1]) / 100))
        for inicio, fin, referencia in [(40, 60, 20.95), (130, 150, 100), (190, 210, 20.95)]:
            valores = [v for t, v in muestras if inicio <= t < fin]
            if len(valores) != 20:
                raise ValueError(f"Ventana {inicio}-{fin}s: se esperaban 20 D y hay {len(valores)}.")
            max_error = max(abs(v - referencia) for v in valores)
            print(f"{inicio}-{fin}s: media={sum(valores)/len(valores):.3f}%; error max={max_error:.3f} pp")
            if max_error > args.tolerancia_pp:
                raise ValueError("La ventana supera la tolerancia seleccionada.")
    except (OSError, ValueError, KeyError) as error:
        p.exit(1, f"Verificacion fallida: {error}\n")
    print("OK: las tres mesetas cumplen la tolerancia, sin reajustar coeficientes.")


if __name__ == "__main__":
    main()
