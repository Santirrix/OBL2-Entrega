"""Una corrida física: interfaz real de procesamiento (UART3, COM12) + banco original (USB, COM7) + comparar_logs.

Deja en <raiz>/<nombre>/: banco/ (salidas del banco), procesamiento/ (log JSONL y curvas de la interfaz),
banco_stdout.txt, interfaz_*.txt, comparar*.txt, intermediario.jsonl (si se usó) y corrida.json (comandos y horas).
"""
import argparse, json, os, subprocess, sys, time
os.environ["PYTHONIOENCODING"] = "utf-8"  # comparar_logs imprime flechas: la consola cp1252 no las tiene
from datetime import datetime
from pathlib import Path

REPO = Path(r"D:\Biomed\OBL2-Biomed\OBL2-Entrega")
BANCO = REPO / "banco_pruebas_estudiantes" / "banco_pruebas"
PY = r"D:\Biomed\.venv_obl2\Scripts\python.exe"
AQUI = Path(__file__).resolve().parent
RAIZ = REPO / "salida" / "integracion_20261130_fw0129"


def ahora():
    return datetime.now().isoformat(timespec="milliseconds")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nombre", required=True)
    ap.add_argument("--escenario", default="sano")
    ap.add_argument("--duracion", type=float, default=300)
    ap.add_argument("--evento", action="append", default=[])
    ap.add_argument("--interfaz", choices=["directa", "intermediario", "ninguna"], default="directa")
    ap.add_argument("--plan", type=Path)
    ap.add_argument("--cerrar-interfaz", type=float, help="segundos desde el inicio del banco")
    ap.add_argument("--relanzar-interfaz", type=float, help="segundos desde el inicio del banco")
    ap.add_argument("--nota", default="")
    a = ap.parse_args()

    out = RAIZ / a.nombre
    if out.exists():
        sys.exit(f"{out} ya existe: elegir otro nombre (no se sobrescriben corridas)")
    out.mkdir(parents=True)
    reg = dict(nombre=a.nombre, nota=a.nota, inicio=ahora(), comandos=[], hitos=[])
    procs = []

    def lanzar(cmd, archivo, cwd=None):
        reg["comandos"].append(dict(hora=ahora(), cmd=cmd))
        f = open(out / archivo, "w", encoding="utf-8")
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=cwd)
        procs.append(p)
        return p

    inter = None
    if a.interfaz == "intermediario":
        cmd = [PY, str(AQUI / "intermediario.py"), "--puerto", "COM12", "--salida", str(out), "--duracion",
               str(a.duracion + 60)]
        if a.plan:
            cmd += ["--plan", str(a.plan)]
            (out / "plan_intermediario.json").write_text(a.plan.read_text(), encoding="utf-8")
        inter = lanzar(cmd, "intermediario_stdout.txt")
        time.sleep(1.5)
    puerto_if = "COM12" if a.interfaz == "directa" else "socket://127.0.0.1:7000"
    cmd_if = [PY, str(REPO / "procesamiento" / "interfaz.py"), "--puerto", puerto_if, "--registros",
              str(out / "procesamiento"), "--usuario", "ensayo_fisico", "--sin-api"]
    interfaz = None
    if a.interfaz != "ninguna":
        interfaz = lanzar(cmd_if, "interfaz_1.txt")
        # Que la interfaz ya esté recibiendo S (su log lo dice con SIN_MEDIDAS o DATOS_OK) antes de abrir el USB:
        # tarda ~5 s en cargar Qt y abrir el puerto, y si el banco arranca antes se pierde las primeras L.
        limite = time.monotonic() + 40
        while time.monotonic() < limite:
            logs = list((out / "procesamiento").glob("log_procesamiento_*.jsonl"))
            if logs and any(k in logs[0].read_text(encoding="utf-8") for k in ('"SIN_MEDIDAS"', '"DATOS_OK"')):
                break
            time.sleep(0.2)
        else:
            sys.exit("la interfaz no recibió ningún S en 40 s")
        reg["hitos"].append(dict(hora=ahora(), hito="interfaz_recibiendo_S"))
        time.sleep(2)

    cmd_b = [PY, str(BANCO / "banco.py"), "--puerto", "COM7", "--equipo", str(REPO / "equipo.json"),
             "--escenario", a.escenario, "--sensores", "prueba02", "--semilla", "3", "--duracion", str(a.duracion),
             "--salida", str(out / "banco")]
    for e in a.evento:
        cmd_b += ["--evento", e]
    if a.interfaz == "ninguna":
        cmd_b.append("--sin-procesamiento")
    # Purga del USB (pendiente 1 del registro del 27/11): con COM7 cerrado, el driver FTDI acumula las H del Uno, y si
    # el último que abrió el puerto fue avrdude a 115200 llegan al banco como miles de "tramas inválidas" en k=0.
    # Se abre a 250000 con DTR/RTS bajos (así el Uno NO se reinicia: probado, la H sigue llegando cada 500 ms),
    # se vacía la cola y se cierra justo antes del banco. No toca el banco ni el firmware.
    import serial
    s = serial.Serial(); s.port, s.baudrate, s.timeout, s.dtr, s.rts = "COM7", 250000, 0.05, False, False
    # Se lee hasta que la línea quede callada 150 ms (la H viva es 1 cada 500 ms) o 8 s como máximo: con 0,3 s fijos
    # quedaban H viejas, y el banco las contaba como reinicios en k=0 o hacía el handshake con una H vieja.
    s.timeout = 0.15
    s.open(); s.reset_input_buffer(); fin = time.monotonic() + 8
    purgados = 0
    while time.monotonic() < fin:
        n = len(s.read(65536))
        purgados += n
        if n == 0:
            break
    s.close()
    reg["purga_COM7_bytes"] = purgados
    reg["hitos"].append(dict(hora=ahora(), hito="purga_COM7"))
    t_banco = time.monotonic()
    reg["hitos"].append(dict(hora=ahora(), hito="inicio_banco"))
    banco = lanzar(cmd_b, "banco_stdout.txt", cwd=str(BANCO))

    cerrada = relanzada = False
    while banco.poll() is None:
        dt = time.monotonic() - t_banco
        if a.cerrar_interfaz is not None and not cerrada and dt >= a.cerrar_interfaz and interfaz:
            interfaz.terminate(); interfaz.wait(5); cerrada = True
            reg["hitos"].append(dict(hora=ahora(), hito="interfaz_cerrada", t_banco_s=round(dt, 2)))
        if a.relanzar_interfaz is not None and cerrada and not relanzada and dt >= a.relanzar_interfaz:
            interfaz = lanzar(cmd_if, "interfaz_2.txt"); relanzada = True
            reg["hitos"].append(dict(hora=ahora(), hito="interfaz_relanzada", t_banco_s=round(dt, 2)))
        time.sleep(0.05)
    reg["codigo_banco"] = banco.returncode
    reg["hitos"].append(dict(hora=ahora(), hito="fin_banco"))
    time.sleep(2)
    for p in procs:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                p.kill()

    # comparar_logs con cada log de la interfaz y con su unión (si se relanzó)
    jsonl = sorted((out / "banco").glob("banco_*.jsonl"))
    logs = sorted((out / "procesamiento").glob("log_procesamiento_*.jsonl")) if (out / "procesamiento").exists() else []
    reg["comparar"] = []
    if jsonl and logs:
        candidatos = list(logs)
        if len(logs) > 1:
            union = out / "procesamiento" / "union_log_procesamiento.jsonl"
            union.write_text("".join(l.read_text(encoding="utf-8") for l in logs), encoding="utf-8")
            candidatos.append(union)
        for i, log in enumerate(candidatos):
            cmd = [PY, str(BANCO / "comparar_logs.py"), "--banco", str(jsonl[-1]), "--procesamiento", str(log)]
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            nombre = "comparar.txt" if len(candidatos) == 1 else f"comparar_{log.stem}.txt"
            (out / nombre).write_text(r.stdout + r.stderr, encoding="utf-8")
            reg["comparar"].append(dict(log=log.name, codigo=r.returncode, archivo=nombre))
            reg["comandos"].append(dict(hora=ahora(), cmd=cmd))
    reg["fin"] = ahora()
    (out / "corrida.json").write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(dict(codigo_banco=reg["codigo_banco"], comparar=reg["comparar"]), ensure_ascii=False))


if __name__ == "__main__":
    main()
