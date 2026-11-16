#!/usr/bin/env python3
# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
"""
Prueba de integración – Obligatorio 2, Opción A (sección 9.2 del manual).

Cruza el registro del banco de pruebas con el log del módulo de procesamiento
(JSON Lines, formato de la sección 9.1) e informa:
  - alarmas informadas por el módulo de control que faltan en el log del
    módulo de procesamiento, o que aparecen con otro tick o estado;
  - demora entre la recepción de cada alarma en el banco y su registro en el
    módulo de procesamiento;
  - cambios de parámetros registrados por el módulo de procesamiento que no se
    reflejaron en una trama P del módulo de control, y a la inversa.

Uso:
  python comparar_logs.py --banco salida/banco_..._sano.jsonl --procesamiento log_procesamiento.jsonl
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys

ESTADOS = {1: "activa", 0: "resuelta", 2: "silenciada"}
CAMPOS_OBLIGATORIOS = {"fecha", "tick", "origen", "tipo", "codigo", "estado", "detalle", "usuario"}
TOLERANCIA_TICKS = 50          # 0,5 s
VENTANA_PARAMETROS = 3.0       # s


def fecha(texto):
    try:
        return dt.datetime.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


def leer_jsonl(ruta, nombre):
    filas, errores = [], []
    try:
        with open(ruta, encoding="utf-8") as f:
            for n, linea in enumerate(f, 1):
                linea = linea.strip()
                if not linea:
                    continue
                try:
                    filas.append((n, json.loads(linea)))
                except json.JSONDecodeError as e:
                    errores.append(f"{nombre}, línea {n}: no es JSON válido ({e.msg})")
    except OSError as e:
        sys.exit(f"No se pudo leer {ruta}: {e}")
    return filas, errores


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compara el registro del banco con el log del módulo de procesamiento.")
    ap.add_argument("--banco", required=True, help="Registro del banco (banco_*.jsonl)")
    ap.add_argument("--procesamiento", required=True, help="Log del módulo de procesamiento (JSON Lines)")
    args = ap.parse_args(argv)

    banco, err_b = leer_jsonl(args.banco, "banco")
    proc, err_p = leer_jsonl(args.procesamiento, "procesamiento")

    # --- Banco
    alarmas_banco, parametros_banco = [], []
    for _, r in banco:
        if r.get("tipo") != "rx":
            continue
        c = r.get("campos", {})
        if r.get("trama") == "L":
            alarmas_banco.append({"tick": c["tick"], "codigo": c["codigo"], "estado": ESTADOS.get(c["estado"]),
                                  "fecha": fecha(r.get("fecha"))})
        elif r.get("trama") == "P":
            parametros_banco.append({"tick": c["tick"], "fecha": fecha(r.get("fecha")), "campos": c})

    # --- Procesamiento
    formato = list(err_p)
    alarmas_proc, cambios_proc = [], []
    for n, r in proc:
        faltan = CAMPOS_OBLIGATORIOS - set(r)
        if faltan:
            formato.append(f"procesamiento, línea {n}: faltan campos {', '.join(sorted(faltan))}")
        f = fecha(r.get("fecha"))
        if r.get("fecha") is not None and f is None:
            formato.append(f"procesamiento, línea {n}: fecha no está en formato ISO 8601")
        if r.get("tipo") == "alarma":
            alarmas_proc.append({"linea": n, "tick": r.get("tick"), "codigo": r.get("codigo"),
                                 "estado": r.get("estado"), "fecha": f, "usada": False})
        elif r.get("tipo") == "usuario" and r.get("codigo") == "CAMBIO_PARAMETRO":
            cambios_proc.append({"linea": n, "fecha": f, "detalle": r.get("detalle"), "usada": False})

    L = ["PRUEBA DE INTEGRACIÓN – COMPARACIÓN DE LOGS", "=" * 60,
         f"Banco: {args.banco}", f"Procesamiento: {args.procesamiento}", ""]

    # --- Alarmas
    L.append(f"ALARMAS: {len(alarmas_banco)} cambios de estado informados por el módulo de control")
    demoras, faltantes, distintas = [], [], []
    for a in alarmas_banco:
        exacta = next((p for p in alarmas_proc if not p["usada"] and p["codigo"] == a["codigo"]
                       and p["estado"] == a["estado"] and p["tick"] == a["tick"]), None)
        if exacta:
            exacta["usada"] = True
            if exacta["fecha"] and a["fecha"]:
                demoras.append((exacta["fecha"] - a["fecha"]).total_seconds())
            continue
        cercana = next((p for p in alarmas_proc if not p["usada"] and p["codigo"] == a["codigo"]
                        and isinstance(p["tick"], int) and abs(p["tick"] - a["tick"]) <= TOLERANCIA_TICKS), None)
        if cercana:
            cercana["usada"] = True
            distintas.append(f"  tick {a['tick']}: {a['codigo']} {a['estado']} registrada con tick "
                             f"{cercana['tick']} y estado {cercana['estado']} (línea {cercana['linea']})")
        else:
            faltantes.append(f"  tick {a['tick']}: {a['codigo']} {a['estado']}")
    ok = len(alarmas_banco) - len(faltantes) - len(distintas)
    L.append(f"  Registradas correctamente: {ok}")
    if demoras:
        L.append(f"  Demora banco → procesamiento: media {sum(demoras) / len(demoras) * 1000:.0f} ms, "
                 f"máxima {max(demoras) * 1000:.0f} ms")
        L.append("  (la demora solo es válida si el banco y el módulo de procesamiento tienen la hora sincronizada)")
    if distintas:
        L.append(f"  Con tick o estado distinto: {len(distintas)}")
        L.extend(distintas[:20])
    if faltantes:
        L.append(f"  FALTANTES en el log del módulo de procesamiento: {len(faltantes)}")
        L.extend(faltantes[:20])
    sobrantes = [p for p in alarmas_proc if not p["usada"]]
    if sobrantes:
        L.append(f"  Registradas en procesamiento sin una trama L correspondiente en el banco: {len(sobrantes)}")
        for p in sobrantes[:20]:
            L.append(f"    línea {p['linea']}: {p['codigo']} {p['estado']} tick {p['tick']}")
    L.append("")

    # --- Parámetros
    L.append(f"CAMBIOS DE PARÁMETROS: {len(cambios_proc)} en procesamiento, "
             f"{max(len(parametros_banco) - 1, 0)} tramas P posteriores a la inicial en el banco")
    p_usadas = set()
    for c in cambios_proc:
        if c["fecha"] is None:
            continue
        p = next((i for i, x in enumerate(parametros_banco[1:], 1) if i not in p_usadas and x["fecha"]
                  and 0 <= (x["fecha"] - c["fecha"]).total_seconds() <= VENTANA_PARAMETROS), None)
        if p is None:
            L.append(f"  Línea {c['linea']}: cambio {c['detalle']} sin trama P del control en {VENTANA_PARAMETROS:.0f} s")
        else:
            p_usadas.add(p)
    for i, x in enumerate(parametros_banco[1:], 1):
        if i not in p_usadas:
            L.append(f"  Trama P en el tick {x['tick']} sin un cambio de parámetro registrado en procesamiento")
    L.append("")

    if formato or err_b:
        L.append("FORMATO DEL LOG")
        L.extend("  " + e for e in (err_b + formato)[:30])
        L.append("")

    print("\n".join(L))
    return 0 if not faltantes and not distintas and not formato else 1


if __name__ == "__main__":
    sys.exit(main())
