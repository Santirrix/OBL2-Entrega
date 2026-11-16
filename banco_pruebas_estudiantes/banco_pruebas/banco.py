#!/usr/bin/env python3
"""
Banco de pruebas del respirador – Obligatorio 2, Opción A
Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026

Simula el equipo neumático, los sensores y un paciente virtual, y se conecta
por USB al módulo de control (Arduino Uno). Ver el "Manual de diseño del banco
de pruebas" para el modelo, el protocolo y los escenarios.

Ejemplos:
  python banco.py --puerto COM3 --equipo equipo.json --escenario sdra --sensores lote01
  python banco.py --puerto /dev/tty.usbmodem14101 --equipo equipo.json --escenario sano \\
                  --evento desconexion@60 --evento fin_evento@90
  python banco.py --puerto COM3 --equipo equipo.json --modo jeringa --sensores lote01
  python banco.py --listar-puertos
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit("El banco requiere Python 3.9 o superior.")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from banco_lib import informe                                  # noqa: E402
from banco_lib.escenarios import (PUBLICADOS, ErrorEscenario,   # noqa: E402
                                  cargar_externos, parsear_evento)
from banco_lib.nucleo import Prueba                            # noqa: E402
from banco_lib.sensores import JuegoSensores                   # noqa: E402
from banco_lib.simulacion import Equipo, ErrorConfiguracion    # noqa: E402
from banco_lib.transporte import TransporteMemoria, TransporteSerie  # noqa: E402


def listar_puertos():
    try:
        from serial.tools import list_ports
    except ImportError:
        sys.exit("Falta pyserial. Instalalo con:  pip install pyserial")
    puertos = list(list_ports.comports())
    if not puertos:
        print("No se encontraron puertos serie.")
    for p in puertos:
        print(f"  {p.device:<28} {p.description}")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Banco de pruebas del respirador (Obligatorio 2, Opción A).",
        formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split("Ejemplos:")[1])
    ap.add_argument("--puerto", help="Puerto serie del Arduino (COM3, /dev/tty.usbmodem..., /dev/ttyACM0)")
    ap.add_argument("--baudios", type=int, default=250000, help=argparse.SUPPRESS)
    ap.add_argument("--equipo", help="Archivo de configuración del equipo del grupo (equipo.json)")
    ap.add_argument("--escenario", default="sano", help="Paciente: sano, sdra, epoc (o uno de --escenarios)")
    ap.add_argument("--escenarios", help="Archivo JSON con escenarios adicionales (variantes de evaluación)")
    ap.add_argument("--evento", action="append", default=[], help="Evento con la forma nombre[:parámetro]@segundos")
    ap.add_argument("--duracion", type=float, default=300, help="Duración de la prueba en segundos (300)")
    ap.add_argument("--sensores", default="lote01", help="Nombre del juego de sensores (lote01)")
    ap.add_argument("--modo", choices=["prueba", "jeringa", "calibracion_o2"], default="prueba")
    ap.add_argument("--sin-procesamiento", action="store_true",
                    help="El módulo de procesamiento no está conectado: COM_FALLA es esperable")
    ap.add_argument("--salida", default="salida", help="Carpeta de resultados (salida)")
    ap.add_argument("--rapido", action="store_true",
                    help="No espera el tiempo real: avanza en cuanto llega cada trama A")
    ap.add_argument("--semilla", type=int, default=None, help="Semilla del ruido de los sensores")
    ap.add_argument("--listar-puertos", action="store_true", help="Muestra los puertos serie disponibles")
    ap.add_argument("--controlador-referencia", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--ref", default="", help=argparse.SUPPRESS)   # p. ej. vt=340,peep=10,fio2=60
    args = ap.parse_args(argv)

    if args.listar_puertos:
        listar_puertos()
        return 0
    if not args.equipo:
        ap.error("falta --equipo")
    if not args.puerto and not args.controlador_referencia:
        ap.error("falta --puerto (usá --listar-puertos para verlos)")

    try:
        equipo = Equipo.desde_archivo(args.equipo)
        escenarios = dict(PUBLICADOS)
        if args.escenarios:
            escenarios.update(cargar_externos(args.escenarios))
        if args.escenario not in escenarios:
            ap.error(f"escenario desconocido: {args.escenario}. Disponibles: {', '.join(escenarios)}")
        escenario = escenarios[args.escenario]
        eventos = [parsear_evento(t) for t in list(escenario.eventos) + args.evento]
    except (ErrorConfiguracion, ErrorEscenario) as e:
        print(f"Error: {e}")
        return 2

    if args.controlador_referencia:
        try:
            from docente.controlador_referencia import ControladorReferencia
        except ImportError:
            print("El controlador de referencia no está incluido en esta distribución.")
            return 2
        parametros = {}
        for par in filter(None, args.ref.split(",")):
            clave, _, valor = par.partition("=")
            parametros[clave.strip()] = float(valor)
        transporte = TransporteMemoria(ControladorReferencia(**parametros))
    else:
        transporte = TransporteSerie(args.puerto, args.baudios)

    print("Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026")
    print(f"Banco de pruebas – Opción A   ({getattr(transporte, 'descripcion', '')})")
    if args.modo == "prueba":
        p = escenario.paciente
        print(f"Escenario {escenario.nombre}: {p.descripcion}; talla {p.talla_cm:g} cm, sexo {p.sexo}, "
              f"peso ideal {p.peso_ideal:g} kg")
        for e in eventos:
            print(f"  Evento programado: {e.texto}")

    prueba = Prueba(transporte, equipo, escenario, JuegoSensores(args.sensores, args.semilla),
                    args.modo, args.duracion, eventos, Path(args.salida), rapido=args.rapido,
                    sin_procesamiento=args.sin_procesamiento)
    resultado = prueba.ejecutar()
    texto = informe.generar(resultado, prueba.ruta_informe, prueba.ruta_ciclos)
    print()
    print(texto)
    print()
    print(f"Registro: {prueba.ruta_log}")
    print(f"Muestras: {prueba.ruta_csv}")
    print(f"Informe:  {prueba.ruta_informe}")
    return 0 if resultado.motivo_fin == "FIN" else 1


if __name__ == "__main__":
    sys.exit(main())
