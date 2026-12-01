"""Tabla resumen de las corridas de salida/integracion_20261130_fw0129 (lee las salidas del banco y comparar_logs)."""
import csv, glob, json, re, sys
from pathlib import Path

RAIZ = Path(r"D:\Biomed\OBL2-Biomed\OBL2-Entrega\resultados\integracion_fisica_20261130")
filas = []
for d in sorted(p for p in RAIZ.iterdir() if p.is_dir() and not p.name.startswith("_")):
    jl = glob.glob(str(d / "banco" / "banco_*.jsonl"))
    if not jl:
        continue
    fin = alarmas = None
    eventos_e = []
    with open(jl[0], encoding="utf-8") as f:
        for l in f:
            if l.startswith('{"tipo": "fin"'):
                fin = json.loads(l)
    inf = Path(glob.glob(str(d / "banco" / "informe_*.txt"))[0]).read_text(encoding="utf-8")
    pico = re.search(r"máxima ([\d.]+) cmH2O", inf)
    tasa = re.search(r"Telemetría \(T\): ([\d.]+)", inf)
    al = sorted(set(re.findall(r"\b(PAW_ALTA|PAW_BAJA|PEEP_BAJA|APNEA|VT_ALTO|VT_BAJO|FIO2_ALTA|FIO2_BAJA|GAS_FALLA|ALIM_FALLA|COM_FALLA)\b", inf)))
    ev = re.findall(r"t = +([\d.]+) s  (WATCHDOG|TRAMA_INVALIDA)", inf)
    ciclos = list(csv.DictReader(open(glob.glob(str(d / "banco" / "ciclos_*.csv"))[0], encoding="utf-8")))
    estables = [c for c in ciclos if int(c["n"]) > 5]
    fuera = sum(abs(float(c["vt_real_ml"]) - float(c["vt_ajustado"])) > 10 for c in estables if c["vt_real_ml"])
    corrida = json.loads((d / "corrida.json").read_text(encoding="utf-8"))
    comp = ", ".join(f"{c['codigo']}" for c in corrida.get("comparar", [])) or "—"
    filas.append(dict(corrida=d.name, fin=fin["motivo"], ticks=fin["ticks"], vencidos=fin["plazos_vencidos"],
                      invalidas=fin["tramas_invalidas"], reinicios=fin["reinicios"], t_hz=tasa.group(1) if tasa else "",
                      vt_fuera=f"{fuera}/{len(estables)}", pico=pico.group(1) if pico else "",
                      alarmas=" ".join(al) or "ninguna", eventos_e=" ".join(f"{n}@{t}" for t, n in ev),
                      comparar=comp, nota=corrida.get("nota", "")))
cols = list(filas[0])
with open(RAIZ / "resumen_corridas.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(filas)
for r in filas:
    print(" | ".join(str(r[c]) for c in cols if c != "nota"))
