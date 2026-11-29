"""Builds the delivery ZIP (Obligatorio 2, p. 1 and 4): one file of at most 40 MB, with every text document in PDF.

Text files (.md, .txt) are converted to PDF with PyMuPDF; source code, data and drawings are copied as they are.
Nothing is uploaded. Usage (from the repo root):
    python procesamiento/armar_entrega.py --salida <folder outside the repo>/OBL2_entrega.zip
"""

from __future__ import annotations

import argparse
import html
import io
import sys
import zipfile
from pathlib import Path

import fitz  # PyMuPDF

REPO = Path(__file__).resolve().parents[1]
LIMITE = 40 * 1024 * 1024
TEXTO = {".md", ".txt"}
OMITIR_DIRS = {"__pycache__", ".pytest_cache", ".ruff_cache", "build", "registros", "node_modules", ".git"}
OMITIR_SUFIJO_DIR = "-backups"  # KiCad backup folders (esquema_electrico-backups, ...)
ORIGINAL_TAMBIEN = {"requirements.txt"}  # kept as .txt (for pip install -r) besides its PDF
# This builder itself (only needed to make the ZIP) and the launcher, which goes in the top folder instead.
OMITIR_ARCHIVOS = {"armar_entrega.py", "correr_interfaz.py"}
OMITIR_EXT = {".pyc", ".exe", ".o", ".log", ".aux", ".toc", ".out", ".synctex.gz", ".fls", ".fdb_latexmk"}

# Lean delivery: the rest (tests, results, calibration data, history) is in the public GitHub repo cited by the report.
# (source in the repo, path inside the ZIP, filename glob applied inside a folder)
RAIZ = "OBL2 Acosta Crosa Opertti"  # the top folder inside the ZIP
CONTENIDO = [
    ("informe/latex/main.pdf", "OBL2 Acosta Crosa Opertti.pdf", "*"),
    ("procesamiento/entrega/LEEME.pdf", "LEEME.pdf", "*"),  # how to run the app and load the firmware
    ("procesamiento/correr_interfaz.py", "Correr Interfaz.py", "*"),  # one command from the top folder
    ("informe/esquema_electrico/esquema_electrico.pdf", "Esquema Electrico KICAD.pdf", "*"),
    ("informe/esquema_neumatico/esquema_neumatico.pdf", "Esquema Neumatico.pdf", "*"),
    ("procesamiento/PINOUT.pdf", "PINOUT.pdf", "*"),  # rendered from PINOUT.md (tables, diagram)
    ("protocolo-procesamiento-v3.txt", "Protocolo.pdf", "*"),
    ("equipo.json", "equipo.json", "*"),
    ("ltspice", "LTSpice", "*.asc"),
    ("ltspice/esquema", "LTSpice/esquema", "*"),
    # The Arduino IDE needs the sketch in a folder named like its .ino: Firmware/Firmware.ino
    ("firmware/firmware_base", "Firmware", "*.[ch]*"),
    ("firmware/firmware_base/firmware_base.ino", "Firmware/Firmware.ino", "*"),
    ("procesamiento", "Interfaz", "*.py"),
    ("procesamiento/requirements.txt", "Interfaz/requirements.txt", "*"),
    # So the app runs from the ZIP: the bench's frame parser (protocolo.py imports it) and a run for arduino_falso.py
    ("banco_pruebas_estudiantes/banco_pruebas/banco_lib", "Interfaz/banco_lib", "*.py"),
    ("resultados/wokwi09_ajuste4_sano_300s/banco_2026-11-20_102450_sano.jsonl", "Interfaz/corrida_sano.jsonl", "*"),
    # Required by the assignment (p. 11): the processing app's log and the bench log of the integration test.
    *(
        (f"resultados/integracion_pc_20261128/{caso}", f"Logs integracion/{caso}", patron)
        for caso in ("sano", "sdra", "epoc")
        for patron in ("banco_*.jsonl", "procesamiento/log_procesamiento_*.jsonl", "comparar.txt")
    ),
]


def texto_a_pdf(origen: Path) -> bytes:
    """A monospaced PDF of a text file, A4, wrapped lines. Markdown is kept as its source text."""
    contenido = origen.read_text(encoding="utf-8", errors="replace")
    cuerpo = f"<h3>{html.escape(origen.name)}</h3><pre>{html.escape(contenido)}</pre>"
    estilo = "pre { font-family: monospace; font-size: 8pt; white-space: pre-wrap; } h3 { font-family: sans-serif; }"
    story = fitz.Story(html=cuerpo, user_css=estilo)
    pagina = fitz.paper_rect("a4")
    buffer = io.BytesIO()
    escritor = fitz.DocumentWriter(buffer)
    hay_mas = True
    while hay_mas:
        dispositivo = escritor.begin_page(pagina)
        hay_mas, _ = story.place(pagina + (36, 36, -36, -36))
        story.draw(dispositivo)
        escritor.end_page()
    escritor.close()
    return buffer.getvalue()


def archivos(origen: Path, patron: str = "*"):
    if origen.is_file():
        yield origen, Path()
        return
    for f in sorted(origen.glob(patron)):  # only that folder: subfolders are listed on their own
        rel = f.relative_to(origen)
        carpetas = rel.parts[:-1]
        if any(c in OMITIR_DIRS or c.endswith(OMITIR_SUFIJO_DIR) for c in carpetas):
            continue
        if f.is_file() and f.suffix.lower() not in OMITIR_EXT and f.name not in OMITIR_ARCHIVOS:
            yield f, rel


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--video", type=Path, help="integration video (Uno + PC with USB-UART in place of the RPi)")
    a = ap.parse_args()
    if a.video and not a.video.is_file():
        ap.error(f"video not found: {a.video}")
    destino = a.salida.resolve()
    if REPO in destino.parents:
        ap.error("the ZIP has to go outside the repository")
    destino.parent.mkdir(parents=True, exist_ok=True)
    convertidos = 0
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for fuente, dentro, patron in CONTENIDO:
            origen = REPO / fuente
            lista = list(archivos(origen, patron)) if origen.exists() else []
            if not lista:
                print("FALTA", fuente, patron, file=sys.stderr)
                return 1
            for f, rel in lista:
                nombre = Path(RAIZ) / dentro / rel if rel != Path() else Path(RAIZ) / dentro
                if f.suffix.lower() in TEXTO:
                    pdf = nombre if nombre.suffix == ".pdf" else nombre.with_suffix(nombre.suffix + ".pdf")
                    z.writestr(pdf.as_posix(), texto_a_pdf(f))
                    convertidos += 1
                    if f.name in ORIGINAL_TAMBIEN:
                        z.write(f, nombre.as_posix())
                else:
                    z.write(f, nombre.as_posix())
        if a.video:  # already compressed: stored as is
            z.write(a.video, f"{RAIZ}/Video/video_integracion{a.video.suffix.lower()}", compress_type=zipfile.ZIP_STORED)
    tam = destino.stat().st_size
    with zipfile.ZipFile(destino) as z:
        malos = z.testzip()
        textos = [n for n in z.namelist() if Path(n).suffix.lower() in TEXTO and Path(n).name not in ORIGINAL_TAMBIEN]
        n = len(z.namelist())
    print(f"{destino.name}: {tam / 1024 / 1024:.1f} MB, {n} archivos, {convertidos} textos convertidos a PDF")
    if malos or textos or tam > LIMITE:
        print("NO CUMPLE:", "CRC" if malos else "", textos[:5], "excede 40 MB" if tam > LIMITE else "")
        return 1
    print("OK: 40 MB o menos, sin .md ni .txt sueltos (salvo requirements.txt), CRC verificado")
    if not a.video:
        print(f"Sin video: quedan {(LIMITE - tam) / 1024 / 1024:.1f} MB para el video bajo el limite de 40 MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
