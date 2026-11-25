"""K limpia una FiO2 activa sin inventar resolucion al cerrar la sesion."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--repo", type=Path, required=True)
p.add_argument("--firmware", type=Path, required=True)
p.add_argument("--salida", type=Path, required=True)
a = p.parse_args()
fw = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(fw / "simulacion"))
sys.path.insert(0, str(a.repo.resolve() / "banco_pruebas_estudiantes/banco_pruebas"))
from banco_lib.protocolo import armar, parsear
from verificar_fio2 import constantes, CODIGOS
from verificar_gases import constantes as constantes_gas
cs, cg = constantes(fw), constantes_gas(fw)
datos = bytearray()
for n in (1800, 1600):
    datos.extend(armar("K", 1, 10, 60))
    for k in range(n):
        v = 50 if k < 500 else 60
        datos.extend(armar("S", k, round(cs["DP_CERO_PA"] * 60), round(cs["PAW_CERO_MV"] + 15 * 44.129925),
                           round(cg["PRES_CERO_MV"] + .81 * 4500),
                           round((v * (1 + 15 * 98.0665 / 101325) - cs["O2_OFFSET"]) / cs["O2_GANANCIA"]), 1))
    datos.extend(armar("X", n - 1, "FIN"))
out = subprocess.run([str(a.firmware.resolve()), "400", "200", "20", "150", "350", "50"], input=datos,
                     capture_output=True, check=True).stdout
tramas = [parsear(l.decode("ascii")) for l in out.splitlines()]
eventos = [c for t, c in tramas if t == "L" and c["codigo"] in CODIGOS]
assert [(c["tick"], c["codigo"], c["estado"]) for c in eventos] == [(1500, "FIO2_ALTA", 1)] * 2, eventos
assert sum(t == "P" for t, c in tramas) == 2
a.salida.mkdir(parents=True, exist_ok=True)
(a.salida / "transporte_recibido.txt").write_bytes(out)
(a.salida / "verificacion_sesion_fio2.json").write_text(json.dumps({"ok": True, "eventos": eventos}, indent=2) + "\n")
print("OK: FiO2 nueva sesion, sin resolucion ficticia en X/K ni estado heredado")
