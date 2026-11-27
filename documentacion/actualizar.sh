#!/usr/bin/env bash
# Copia en documentacion/ los informes y documentos de los tres carriles, para
# juntarlos después en el informe final. Son copias: los originales siguen en su
# lugar y se editan allá. Volver a correrlo pisa las copias con la versión actual.
#
# No copia el registro de decisiones y de uso de IA (Diseño/registro_decisiones_ia.md)
# ni el registro de uso de IA de la jornada física (registro-uso-IA-preparacion.txt).
#
# Uso, desde Git Bash:  bash documentacion/actualizar.sh
set -euo pipefail

DEST="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$DEST/.." && pwd)"
RAIZ="$(cd "$REPO/.." && pwd)"          # C:/OBL2 - Biomed
DISENO="$RAIZ/Diseño"
NOTAS="$RAIZ/notas_diseno_documentacion"
RAMA="main"   # firmware, procesamiento y pruebas, integrados en main el 27/11

copiar() {  # copiar <origen> <destino relativo a documentacion/>
  mkdir -p "$DEST/$(dirname "$2")"
  cp -p "$1" "$DEST/$2"
}
de_rama() {  # de_rama <ruta en la rama> <destino relativo a documentacion/>
  mkdir -p "$DEST/$(dirname "$2")"
  git -C "$REPO" show "$RAMA:$1" > "$DEST/$2"
}

# 1. Carril de diseño y documentación (fuera de git, en Diseño/)
for f in fase1_diseno.md fase8_diseno.md fase8_esquema_electrico.md \
         fase8_esquema_neumatico.md revision_fase1.md revision_fase8.md \
         revision_final.md clase06_formulas_y_guias_diseno.md; do
  copiar "$DISENO/$f" "diseno/$f"
done
for f in "$NOTAS"/*.md; do
  copiar "$f" "diseno/notas/$(basename "$f")"
done

# 1b. Lista de materiales: sale de dos secciones de las notas de la fase 8
extraer() {  # extraer <archivo> <título inicial> <título siguiente> <destino> <descripción>
  mkdir -p "$DEST/materiales"
  {
    echo "<!-- Extraído por documentacion/actualizar.sh de $5. No editar acá. -->"
    echo
    awk -v ini="$2" -v fin="$3" 'index($0, ini) == 1 {p = 1} index($0, fin) == 1 {p = 0} p' "$1"
  } > "$DEST/materiales/$4"
  grep -q . <(sed -n '3p' "$DEST/materiales/$4") || { echo "sin sección '$2' en $1" >&2; exit 1; }
}
extraer "$DISENO/fase8_esquema_electrico.md" "## 12. " "## 13. " \
  lista_materiales_electrica.md "Diseño/fase8_esquema_electrico.md, sección 12"
extraer "$DISENO/fase8_esquema_neumatico.md" "## 8. Lista de materiales" "## 9. " \
  lista_materiales_neumatica.md "Diseño/fase8_esquema_neumatico.md, sección 8"
cp -p "$REPO/informe/latex/anexos/a2_lista_materiales.tex" "$DEST/materiales/a2_lista_materiales.tex"

# 2. Carril de firmware (rama de integración)
de_rama firmware/README.md             firmware/README.md
de_rama firmware/ENSAYO_UART.md        firmware/ENSAYO_UART.md
de_rama docs/estado-firmware.txt       firmware/estado-firmware.txt
de_rama docs/revision-fase2-2026-11-18.md          firmware/revision-fase2-2026-11-18.md
de_rama docs/fase3-compensaciones-y-recalibracion.md firmware/fase3-compensaciones-y-recalibracion.md
de_rama docs/ensayo-watchdog-wokwi.md  firmware/ensayo-watchdog-wokwi.md
git -C "$REPO" ls-tree --name-only "$RAMA" docs/avances/ | while read -r f; do
  de_rama "$f" "firmware/avances/$(basename "$f")"
done
git -C "$REPO" ls-tree --name-only "$RAMA" docs/firmware/ | grep '\.txt$' | while read -r f; do
  de_rama "$f" "firmware/notas/$(basename "$f")"
done
for f in LEEME-diagnostico-pc0124.txt LEEME-uno-fisico0124.txt LEEME-watchdog-usb0124.txt \
         COMANDOS-diagnostico-pc0124.txt COMANDOS-uno-fisico0124.txt COMANDOS-watchdog-usb0124.txt; do
  de_rama "$f" "firmware/instrucciones/$f"
done

# 3. Protocolo control–procesamiento (contrato UART3)
de_rama protocolo-procesamiento-v3.txt protocolo/protocolo-procesamiento-v3.txt
de_rama LEEME-protocolo011.txt         protocolo/LEEME-protocolo011.txt

# 4. Carril de procesamiento
for f in PINOUT.md PLAN.md PREVISION_IA.md PROTOCOLO_RPI.md RASPBERRY.md; do
  de_rama "procesamiento/$f" "procesamiento/$f"
done
de_rama ANALISIS_GIT.md procesamiento/ANALISIS_GIT.md

# 5. Pruebas físicas e integración (sin el registro de uso de IA)
git -C "$REPO" ls-tree -r --name-only "$RAMA" docs/pruebas/ \
  | grep -v 'registro-uso-IA' | while read -r f; do
  de_rama "$f" "pruebas/${f#docs/pruebas/}"
done

# Origen de esta copia
{
  echo "Copia hecha el $(date '+%d/%m/%Y %H:%M')."
  echo "Rama $RAMA en $(git -C "$REPO" rev-parse --short "$RAMA")."
  echo "Diseño/ y notas_diseno_documentacion/: copia de los archivos con su fecha de modificación."
} > "$DEST/ORIGEN.txt"
echo "listo: $DEST"
