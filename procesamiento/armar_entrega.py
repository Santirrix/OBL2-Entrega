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
OMITIR_EXT = {".pyc", ".exe", ".o", ".log", ".aux", ".toc", ".out", ".synctex.gz", ".fls", ".fdb_latexmk"}

# (source in the repo, path inside the ZIP)
CONTENIDO = [
    ("informe/latex/main.pdf", "01_informe/Informe_OBL2.pdf"),
    ("informe/esquema_electrico", "02_esquema_electrico"),
    ("ltspice", "03_ltspice"),
    ("firmware/firmware_base", "04_firmware/firmware_base"),
    ("firmware/tests", "04_firmware/tests"),
    ("firmware/README.md", "04_firmware/README.md"),
    ("firmware/ENSAYO_UART.md", "04_firmware/ENSAYO_UART.md"),
    ("procesamiento", "05_procesamiento"),
    ("protocolo-procesamiento-v3.txt", "06_protocolo/protocolo-procesamiento-v3.txt"),
    ("dimensionado", "07_dimensionado"),
    ("calibracion", "08_calibracion"),
    ("equipo.json", "09_equipo/equipo.json"),
    ("resultados/integracion_pc_20261128", "10_logs/integracion_pc_20261128"),
    ("resultados/bateria0128_s3/resumen_bateria.json", "10_logs/bateria_0128/semilla3_resumen_bateria.json"),
    ("resultados/bateria0128_s3/LEER_RESULTADO.txt", "10_logs/bateria_0128/semilla3_LEER_RESULTADO.txt"),
    ("resultados/bateria0128_s4/resumen_bateria.json", "10_logs/bateria_0128/semilla4_resumen_bateria.json"),
    ("resultados/bateria0128_s4/LEER_RESULTADO.txt", "10_logs/bateria_0128/semilla4_LEER_RESULTADO.txt"),
    ("resultados/bateria0128_gases_s3/resumen_bateria.json", "10_logs/bateria_0128/gases_semilla3_resumen.json"),
    ("resultados/bateria0128_gases_s4/resumen_bateria.json", "10_logs/bateria_0128/gases_semilla4_resumen.json"),
    ("resultados/bateria0128_s3/prueba02_sano/captura_001.zip", "10_logs/bateria_0128/semilla3_sano_banco.zip"),
    ("resultados/bateria0128_s3/prueba02_sdra/captura_001.zip", "10_logs/bateria_0128/semilla3_sdra_banco.zip"),
    ("resultados/bateria0128_s3/prueba02_epoc/captura_001.zip", "10_logs/bateria_0128/semilla3_epoc_banco.zip"),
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


def archivos(origen: Path):
    if origen.is_file():
        yield origen, Path()
        return
    for f in sorted(origen.rglob("*")):
        rel = f.relative_to(origen)
        carpetas = rel.parts[:-1]
        if any(c in OMITIR_DIRS or c.endswith(OMITIR_SUFIJO_DIR) for c in carpetas):
            continue
        if f.is_file() and f.suffix.lower() not in OMITIR_EXT:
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
        for fuente, dentro in CONTENIDO:
            origen = REPO / fuente
            if not origen.exists():
                print("FALTA", fuente, file=sys.stderr)
                return 1
            for f, rel in archivos(origen):
                nombre = Path(dentro) / rel if rel != Path() else Path(dentro)
                if f.suffix.lower() in TEXTO:
                    z.writestr(nombre.with_suffix(nombre.suffix + ".pdf").as_posix(), texto_a_pdf(f))
                    convertidos += 1
                    if f.name in ORIGINAL_TAMBIEN:
                        z.write(f, nombre.as_posix())
                else:
                    z.write(f, nombre.as_posix())
        if a.video:  # already compressed: stored as is
            z.write(a.video, f"11_video/video_integracion{a.video.suffix.lower()}", compress_type=zipfile.ZIP_STORED)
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
