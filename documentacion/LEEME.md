# Documentación reunida para el informe final

Esta carpeta junta los informes y documentos de los tres carriles, para escribir a partir de ellos el informe final (`informe/latex/`). Son **copias**: los originales siguen en su lugar y se editan allá. Para traer la versión actual se corre, desde Git Bash en la raíz del repositorio:

```
bash documentacion/actualizar.sh
```

`ORIGEN.txt` dice cuándo se hizo la copia y de qué commit de la rama de integración salió.

No se copiaron:

- `Diseño/registro_decisiones_ia.md`, el registro de decisiones y de uso de IA.
- `docs/pruebas/jornada_uart0124/registro-uso-IA-preparacion.txt`, el registro de uso de IA de la jornada física.
- Las evidencias (`docs/evidencias/`, `resultados/`, `salida/`), el código, las hojas de datos y el material del curso.

## Origen de cada carpeta

| Carpeta | Carril | Original |
|---|---|---|
| `diseno/` | Diseño y documentación (Santiago) | `Diseño/`, fuera de git |
| `diseno/notas/` | Diseño y documentación | `notas_diseno_documentacion/`, fuera de git |
| `materiales/` | Diseño y documentación | Lista de materiales: sección 12 de `Diseño/fase8_esquema_electrico.md` (electrónica, válvulas, regulador E/P y sensores), sección 8 de `Diseño/fase8_esquema_neumatico.md` (neumática) y el anexo 2 del informe, que todavía está vacío |
| `firmware/` | Firmware (Agustina) | rama `integracion/fw0124-procesamiento`: `firmware/*.md`, `docs/*.md`, `docs/estado-firmware.txt` |
| `firmware/avances/` | Firmware | `docs/avances/` |
| `firmware/notas/` | Firmware | `docs/firmware/*.txt` |
| `firmware/instrucciones/` | Firmware | `LEEME-*.txt` y `COMANDOS-*.txt` de la raíz |
| `protocolo/` | Firmware y procesamiento | `protocolo-procesamiento-v3.txt` y `LEEME-protocolo011.txt` de la raíz |
| `procesamiento/` | Procesamiento (Mateo) | `procesamiento/*.md` y `ANALISIS_GIT.md` |
| `pruebas/` | Integración | `docs/pruebas/` |

## Qué alimenta cada sección del informe

| Sección del informe | Documentos |
|---|---|
| 01 Introducción | `diseno/notas/01_informe_tecnico.md`, `diseno/notas/00_indice.md` |
| 02 Requisitos clínicos | `diseno/fase1_diseno.md`, `diseno/revision_fase1.md`, `diseno/notas/02_fase1_diseno_clinico_neumatico.md`, `diseno/notas/07_rmvs001.md`, `diseno/clase06_formulas_y_guias_diseno.md` |
| 03 Diseño neumático | `diseno/fase1_diseno.md`, `diseno/fase8_esquema_neumatico.md`, `diseno/notas/04_fase8_esquema_neumatico_y_materiales.md` |
| 04 Acondicionamiento | `diseno/fase8_diseno.md`, `diseno/revision_fase8.md`, `diseno/notas/03_fase8_acondicionamiento_ltspice.md` |
| 05 Esquema eléctrico | `diseno/fase8_esquema_electrico.md`, `procesamiento/PINOUT.md` |
| 06 Firmware | `firmware/README.md`, `firmware/estado-firmware.txt`, `firmware/avances/` (fases 2 y 4, congelamiento 0.12.4), `firmware/notas/` (modo clínico, PAW_BAJA, gases, volumen), `firmware/ensayo-watchdog-wokwi.md` |
| 07 Alarmas | `firmware/notas/paw-baja0122-pruebas.txt`, `firmware/notas/gases-fio2-0123-pruebas.txt`, `firmware/avances/cierre-fase4-2026-11-20.md` |
| 08 Protocolo | `protocolo/protocolo-procesamiento-v3.txt`, `procesamiento/PROTOCOLO_RPI.md`, `firmware/ENSAYO_UART.md`, `firmware/avances/validacion-protocolo011-20261125.txt`, `firmware/avances/integracion-uart-0124-2026-11-26.txt` |
| 09 Procesamiento | `procesamiento/PLAN.md`, `procesamiento/RASPBERRY.md`, `procesamiento/PREVISION_IA.md` |
| 10 Calibraciones | `firmware/avances/calibracion-*.md`, `firmware/avances/cierre-fase3-2026-11-19.md`, `firmware/fase3-compensaciones-y-recalibracion.md` |
| 11 Resultados | `firmware/avances/fase4-*.md`, `firmware/avances/cierre-validacion-prueba02-2026-11-19.md`, `firmware/notas/bateria-final-0121*.txt`, `pruebas/integracion_fisica_20261127/registro.md`, `diseno/notas/05_fase9_resultados_rmvs.md` |
| 12 RMVS001 | `diseno/notas/07_rmvs001.md`, `diseno/revision_final.md` |
| 13 Alcance y limitaciones | `diseno/revision_final.md`, `pruebas/integracion_fisica_20261127/registro.md` (pendientes), `firmware/avances/pruebas-fisicas-0124-2026-11-26.txt` |
| Anexo 2 Lista de materiales | `materiales/lista_materiales_electrica.md`, `materiales/lista_materiales_neumatica.md`. Falta la parte del módulo de procesamiento (Raspberry Pi 4, pantalla táctil y parlante), que le toca a Mateo: ningún documento de su carril la tiene |
| 14 IA y trabajo futuro | `procesamiento/PREVISION_IA.md` (el registro de uso de IA queda aparte) |
| Interfaces entre carriles | `diseno/notas/06_interfaces_otros_carriles.md`, `firmware/notas/revision-procesamiento-2026-11-25.txt`, `procesamiento/ANALISIS_GIT.md` |

Los documentos de `firmware/instrucciones/` y `pruebas/ajuste_pc_usb0124/` son instrucciones de ensayo (comandos de PowerShell). Sirven para describir cómo se probó, no para copiar texto al informe.

Los documentos de cada carril reflejan su fecha. Algunos describen versiones viejas del firmware (0.4 a 0.12.4). Al pasar un dato al informe se comprueba contra la versión vigente, hoy la 0.12.7 (`pruebas/integracion_fisica_20261127/registro.md`).
