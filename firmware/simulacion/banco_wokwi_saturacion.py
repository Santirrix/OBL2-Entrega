"""Ejecuta el banco con falla de dp inyectada, registrada en el JSONL."""
import argparse
import sys

from banco_wokwi import banco, TransporteWokwi
from saturacion_sensor import crear_prueba_saturada


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--sat-desde", type=float, default=12.0)
    parser.add_argument("--sat-hasta", type=float, default=18.0)
    args, resto = parser.parse_known_args()
    banco.Prueba = crear_prueba_saturada(banco.Prueba, args.sat_desde, args.sat_hasta)
    banco.TransporteSerie = TransporteWokwi
    sys.argv = [sys.argv[0], *resto]
    print("ENSAYO DE FALLA INYECTADA: dp=-30000 una vez por espiracion elegible,",
          f"entre {args.sat_desde:g} y {args.sat_hasta:g} s.")
    return banco.main()


if __name__ == "__main__":
    sys.exit(main())
