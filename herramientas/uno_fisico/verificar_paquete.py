"""Integridad de los archivos añadidos para la jornada del Uno físico."""
import hashlib
import json
from pathlib import Path


def main():
    raiz = Path(__file__).resolve().parents[2]
    m = json.loads((raiz/"MANIFIESTO-uno-fisico0124.json").read_text(encoding="utf-8"))
    errores = []
    for n, digest in m["archivos_sha256"].items():
        f = raiz/n
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != digest:
            errores.append(n)
    if errores:
        raise SystemExit("PAQUETE NO VERIFICADO: "+", ".join(errores))
    print(f"OK: {len(m['archivos_sha256'])}/{len(m['archivos_sha256'])} archivos del paquete.")
    print("Herramientas de PC; no contiene firmware ni modifica el contrato UART3.")


if __name__ == "__main__":
    main()
