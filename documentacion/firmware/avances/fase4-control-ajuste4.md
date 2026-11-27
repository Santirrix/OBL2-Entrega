# Control 0.9, ajuste 4

Fecha: 2026-11-20. Identificación emitida por el firmware: `0.9-control-aj4`.

## Resultado

La matriz en PC de 300 segundos por escenario, juego prueba02, semilla 2, terminó sin incumplimientos de los criterios de VT y presión incluidos en esta matriz. Se mantienen las mismas consignas, tolerancia de ±10 mL y exclusión de solo los primeros cinco ciclos. No se modificó el banco.

Los tres incumplimientos del caso sano y el incumplimiento de adicional2 del ajuste 3 quedaron corregidos en esta corrida. La matriz completa también pasó en SDRA, EPOC, adicional1 y el caso llamado saturacion. El caso limitado por presión sigue sin exigir VT: se comprueba que respete Plim.

| Caso | Consigna mL | VT mínimo–máximo mL | Fuera de ±10 mL | Pico de toda la corrida cmH2O |
|---|---:|---:|---:|---:|
| sano | 400 | 399.2–403.0 | 0/94 | 30.510 |
| sdra | 300 | 292.5–308.5 | 0/94 | 33.167 |
| epoc | 400 | 406.8–409.2 | 0/54 | 32.529 |
| adicional1 | 400 | 394.4–397.5 | 0/74 | 29.325 |
| adicional2 | 400 | 393.0–409.9 | 0/54 | 32.932 |
| saturacion | 400 | 394.8–395.5 | 0/94 | 19.856 |
| limite_presion | 400 | 241.3–244.1 | 94/94 | 34.597 |

Todos los ensayos finalizaron FIN, con cero tramas inválidas y cero atrasadas. Las fuentes de las evidencias coinciden por SHA-256 con las incluidas en este parche. Se excluyen archivos HEX del hash de fuentes para evitar confundir un binario exportado local con el código C++ ensayado.

Comprobación adicional con semilla 3 en sano y adicional2: cero ciclos fuera de ±10 mL en ambos. Rangos 399.2–403.3 mL y 393.5–409.9 mL, respectivamente. No se presenta como una matriz completa con semilla 3.

## Cambios de firmware

- Se conserva sin cambios el bloque del predictor de presión del ajuste 3, incluido el margen de 1 cmH2O y la distinción entre reapertura y flujo continuo.
- La adaptación de volumen espera una PEEP medida a no más de 2 cmH2O de la consigna para evitar aprender del llenado inicial.
- Se anticipa una caída gradual del Vti entre ciclos válidos. Se descartan como tendencia los saltos de medio pulso o más, y la anticipación está limitada a un cuarto de pulso.
- El cambio de objetivo por respiración está limitado a 0.3 pulso al aumentar y 0.4 al reducir. Una subentrega significativa mueve al menos 0.15 pulso para que la corrección no llegue tarde a la cuantización. El acumulador total queda limitado a medio pulso, en lugar de ±100 mL.
- El cierre anticipa el 55% del volumen aprendido de un pulso futuro. Una cuota de ticks abiertos por respiración, calculada con ceil(objetivo/volumen por tick abierto), impide un pulso extra cuando el flujo del paciente todavía está completando la entrega. La cuota se usa únicamente en modo pulsado y con un ciclo válido previo.
- La banda interna inferior del integrador es min(2 mL, 0.15 pulso); la superior es min(11 mL, un pulso), con confirmación de cruces pequeños del borde superior. Es una histéresis del integrador: no cambia el umbral externo del banco de ±10 mL. La ganancia normal sigue siendo 2 y la pulsada 0.3 veces la normal antes de los límites y la cuantización.
- Se descarta el historial de Vti al reiniciar la sesión, cambiar parámetros o invalidar el ciclo. No se modificaron las constantes de calibración de los sensores.

## Verificación y alcance

Compilación C++11 con -Wall -Wextra -Werror y prueba unitaria OK. La prueba incluye presión, cierre con caudal cero, saturación, huecos, temporización, parámetros atómicos y una nueva comparación del primer ciclo después de reiniciar tras haber acumulado adaptación.

La matriz verifica la versión realmente recibida en H, guarda SHA-256 de archivos .cpp/.h/.ino y evalúa la presión máxima de todos los ticks, incluidos los primeros cinco ciclos. La evaluación de VT conserva los ciclos y redondeo del banco original. Evidencias: `docs/evidencias/matriz09_ajuste4/`.

Esto valida estos criterios en el ensayo de PC. No acredita compilación AVR, tiempos físicos ni funcionamiento en hardware. El caso llamado saturacion no demuestra por su nombre una saturación efectiva del sensor. Las verificaciones restantes de fase 4 y la repetición en Wokwi siguen pendientes.

## Repetir

Extraer el ZIP sobre la raíz del repositorio, reemplazando los archivos incluidos. Es un parche sobre el ajuste 3 ya instalado; no reemplaza la configuración local de Wokwi ni los juegos de calibración.

Desde la raíz del repo, en PowerShell independiente:

```powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
python .\firmware\tests\matriz_host.py --repo . --duracion 300 --salida .\resultados\matriz09_ajuste4
```

El comando compila el firmware de escritorio y la prueba unitaria, ejecuta los siete escenarios y deja `resumen_matriz.json`. La salida esperada es cero incumplimientos en los seis casos de VT; en limite_presion se espera VT menor que la consigna y presión dentro del límite. La línea final esperada es `OK: criterios de VT y pico de esta matriz. Quedan otras verificaciones de fase 4.`
