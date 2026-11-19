"""Decodifica SOFT_TX de Wokwi y verifica la carga UART a 38400 baudios."""
import argparse
from bisect import bisect_right
from pathlib import Path
import re

def transiciones(ruta, canal):
    texto = ruta.read_text(encoding="ascii")
    escala = re.search(r"\$timescale\s+(\d+)\s*(s|ms|us|ns|ps|fs)\s+\$end", texto)
    if not escala:
        raise ValueError("Falta timescale en el VCD.")
    unidad = {"s": 1, "ms": 1e-3, "us": 1e-6, "ns": 1e-9, "ps": 1e-12, "fs": 1e-15}
    factor = int(escala[1]) * unidad[escala[2]]
    codigo = None
    for var in re.finditer(r"\$var\s+\S+\s+1\s+(\S+)\s+(\S+)\s+\$end", texto):
        if var[2] == canal:
            codigo = var[1]
    if codigo is None:
        raise ValueError(f"No se encontró el canal {canal}.")
    cambios = []
    instante = 0
    for linea in texto.splitlines():
        linea = linea.strip()
        if linea.startswith("#"):
            instante = int(linea[1:]) * factor
        elif linea and linea[0] in "01xXzZ" and linea[1:] == codigo:
            valor = int(linea[0]) if linea[0] in "01" else None
            if cambios and cambios[-1][0] == instante:
                cambios[-1] = (instante, valor)
            else:
                cambios.append((instante, valor))
    return cambios, instante

def decodificar(cambios, fin, baudios):
    tiempos = [t for t, _ in cambios]
    valores = [v for _, v in cambios]
    bit = 1 / baudios
    limite = 0
    anterior = None
    datos = []

    def nivel(t):
        i = bisect_right(tiempos, t) - 1
        return valores[i] if i >= 0 else None

    for t, valor in cambios:
        inicio = anterior == 1 and valor == 0
        anterior = valor
        if not inicio or t < limite:
            continue
        if t + 9.5 * bit > fin:
            raise ValueError("Captura terminada en medio de un byte.")
        if nivel(t + 0.5 * bit) != 0 or nivel(t + 9.5 * bit) != 1:
            raise ValueError(f"Error de encuadre UART en t={t:.6f}s.")
        byte = 0
        for i in range(8):
            v = nivel(t + (1.5 + i) * bit)
            if v is None:
                raise ValueError("Nivel indeterminado en UART.")
            byte |= v << i
        datos.append(byte)
        limite = t + 9.75 * bit
    return datos

def verificar(datos, ticks):
    if len(datos) != ticks * 4:
        raise ValueError(f"Se esperaban {ticks * 4} bytes y se decodificaron {len(datos)}.")
    for tick in range(ticks):
        trama = datos[tick * 4:tick * 4 + 4]
        esperado = [0xa5, tick & 255, (tick >> 8) & 255]
        esperado.append(esperado[0] ^ esperado[1] ^ esperado[2])
        if trama != esperado:
            raise ValueError(f"Trama {tick} inválida: {trama}, esperada {esperado}.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vcd", type=Path)
    parser.add_argument("--ticks", type=int, required=True)
    parser.add_argument("--canal", default="SOFT_TX")
    parser.add_argument("--baudios", type=int, default=38400)
    args = parser.parse_args()
    if args.ticks <= 0 or args.baudios <= 0:
        parser.error("--ticks y --baudios deben ser positivos.")
    try:
        cambios, fin = transiciones(args.vcd, args.canal)
        datos = decodificar(cambios, fin, args.baudios)
        verificar(datos, args.ticks)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Captura fallida: {error}\n")
    print(f"OK: {args.ticks} tramas UART, {len(datos)} bytes, secuencia y XOR correctos.")

if __name__ == "__main__":
    main()
