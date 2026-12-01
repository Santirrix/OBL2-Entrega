# Integración física con el firmware 0.12.9 — 30/11/2026

Primer ensayo de la 0.12.9 en el Uno físico. La 0.12.9 solo cambia opciones del compilador
(`firmware_base/optimizacion_tamano.h`) para que el programa entre en el Arduino Uno estándar del IDE,
y en la PC da ciclos idénticos a la 0.12.8 (informe, sección 6.7). Este ensayo comprueba que en el
Uno real también cumple los tiempos.

## Montaje

| Elemento | Detalle |
|---|---|
| Firmware | 0.12.9-vol, `firmware/firmware_base` sin cambios salvo los seis valores por defecto del perfil de paciente (y el bloqueo del watchdog en PF-06). Placa `arduino:avr:uno` estándar: 30782 B de flash, 1299 B de SRAM. Hash del HEX y cada grabación en `_firmware/`; `firmware_0129_sano.hex` es el binario del perfil sano |
| Placa | Uno con FTDI FT232R en COM7, grabado con avrdude a 115200 con verificación |
| UART3 | CP2102 en COM12, 19200 8N1, D8/D9, GND común, buzzer en D7 |
| Banco | Original, sin cambios. `equipo.json` de la raíz, juego `prueba02`, semilla 3, tiempo real |
| Procesamiento | `procesamiento/interfaz.py` en la misma PC, `--sin-api` |

Perfiles (VT / FR / I:E / PEEP / Plim / FiO2): sano 400/20/1:2/15/35/100, SDRA 300/20/1:2/10/35/60,
EPOC 400/12/1:3/5/35/40. Las herramientas están en `_herramientas_ensayo/`: `fw.py` compila una copia y
graba, `corrida.py` lanza interfaz, banco y `comparar_logs`, y `resumen.py` arma la tabla.

## Resultados

| Corrida | Plazos vencidos | VT fuera de ±10 mL | Pico (cmH2O) | Alarmas | `comparar_logs` |
|---|---|---|---|---|---|
| `rep_sano300` | 12 / 30000 | 1 / 94 (VT 400,4 mL) | 30,5 | PAW_BAJA de arranque | OK |
| `rep_sdra300` | 10 / 30000 | 0 / 94 (VT 302,4 mL) | 33,1 | ninguna | OK |
| `rep_epoc300` | 8 / 30000 | 0 / 54 (VT 407,5 mL) | 32,5 | ninguna | OK |
| `epoc120_fuga` (`fuga@40`, `fin_evento@80`) | 1 / 12000 | 8 / 18 (fuga) | 32,5 | VT_BAJO a 11,1 s, resuelta a 16,1 s | OK |
| `pf06_watchdog` | 156 / 3000 (hueco del reinicio) | — | 30,2 | `E WATCHDOG` a 2,1 s, 1 reinicio, buzzer registrado por el banco; el grupo confirmó de oído que el buzzer de D7 sonó | OK |
| `pf06_post_watchdog_sano30` | 0 / 3000 | 0 / 4 | 30,2 | PAW_BAJA de arranque | OK |

Sin tramas inválidas en el banco, sin reinicios inesperados y con 25 T/s. Son los mismos resultados que
con la 0.12.7 el 27/11 (6, 25 y 1 plazos vencidos en sano, SDRA y EPOC; VT_BAJO a 11,2 y 16,1 s; watchdog
a 2,1 s con 158 vencidos).

`tiempos_sano60` es el sano de 60 s con `ENSAYO_TIEMPOS_MCU=1` (31504 B). Cada 64 ticks, una trama D
informa el máximo de cada tiempo, contado desde que llega la S completa:

| Tiempo (µs) | Mediana | p90 | Máximo |
|---|---|---|---|
| Cálculo (antes de la A) | 2320 | 2600 | 2628 |
| Hasta enviar la A | 3904 | 4228 | 4248 |
| Tick completo, con las T/R/L ya enviadas | 5640 | 7636 | 9284 |

## Corridas descartadas: carga en la PC

Hubo una primera serie entre las 16:19 y las 16:45, en `salida/integracion_20261130_fw0129/`, carpeta
que no se versiona. En esa serie, el sano y el SDRA dieron 867 y 578 plazos vencidos, 35/93 y 42/94
ciclos fuera de ±10 mL, GAS_FALLA espuria y, en el SDRA, un pico de 41,9 cmH2O. Las corridas coincidieron
con trabajo pesado en la misma PC: exportación del esquema con KiCad, comparación de PDF y compilación del
informe. Esto se comprobó así:

- En esas corridas el banco leyó juntas tramas T de ticks separados por 40 ms o más. El Uno no puede
  generarlas así, porque solo recibir las S intermedias lleva 1,4 ms cada una, así que el que se había
  trabado era el banco. Con la PC sin otra carga, eso no ocurrió en ninguna corrida.
- Los atrasos se concentran en los minutos de esa carga. El sano tuvo 478 en el primer minuto, durante la
  exportación de KiCad.
- Repetida con la PC libre y con el mismo binario, la 0.12.9 dio 12, 10 y 8 plazos vencidos.
- Como control, la 0.12.8 compilada con el perfil compacto dio 35 en el mismo montaje, el mismo día.

El banco mide cada trama A contra un plazo absoluto. Si la PC se atrasa, la A llega fuera de término aunque
el Uno responda a tiempo, y el banco mantiene los actuadores anteriores. De ahí los ciclos con volumen
erróneo, las GAS_FALLA espurias y el pico por encima de Plim. Conclusión práctica: durante una corrida del
banco en tiempo real no hay que usar la PC para nada pesado.

En la misma carpeta quedó una variante exploratoria, solo `no-inline-functions-called-once` (31608 B),
que se probó mientras se buscaba la causa. No se adoptó: la causa no era el firmware.

## Herramientas y uso de IA

Corridas, scripts, análisis y este LEEME preparados con Claude Code (Claude Opus 5.5) el 30/11/2026. El
banco y el firmware no se modificaron: las variantes se compilaron desde una copia.
