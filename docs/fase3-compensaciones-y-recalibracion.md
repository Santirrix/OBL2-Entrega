# Compensaciones y recalibración de sensores — versión 0.8

## Cambios de medición

Se convierte paw_mv a presión con el cero estimado en reposo y la pendiente
nominal del transductor del banco: 44,129925 mV por cmH2O.

La celda mide presión parcial. La concentración se obtiene con:

O2_comp [%] = (O2_GANANCIA × o2_uv + O2_OFFSET) /
             (1 + Paw[cmH2O] × 98,0665 / 101325).

Se conserva la lectura calculada sin recortarla a 0–100 %, para observar errores.
La densidad usa una fracción de mezcla acotada entre aire de referencia (20,95 %)
y O2 puro. La densidad relativa, a temperatura y presión de referencia iguales,
se estima por la masa molar de la mezcla respecto de la del aire.

La curva de flujo queda:
dp = a × Q + b × rho_rel(O2_medido) × Q × |Q|.

Se aplica la corrección al término cuadrático y se conserva el integrador por
trapecios con signo y calendario recibido del banco. La compensación de O2 se
calcula antes que la densidad. Se reutiliza la estimación actual de O2; el retardo
de respuesta de la celda sigue existiendo y requiere análisis en fase 4.

Estas ecuaciones corresponden a las definiciones del modelo del banco y a sus
condiciones de referencia. No se ha validado la compensación en hardware real.

## Constantes por juego

calibrar.py lee los JSONL completos de jeringa, calibracion_o2 y mezclador.
Comprueba juego, modo, FIN, equipo y continuidad de ticks. Extrae señales crudas
y comandos. No lee parámetros internos del juego ni columnas de verdad física.

Genera:
- calibracion_sensores.h, para el sketch.
- coeficientes.json, con constantes, resultados y archivos fuente con SHA-256.

Incluye ceros de dp, vía aérea y reservorio; a y b de flujo; ganancia/offset O2;
caudales de aire/O2 y subidas por tick para el mezclador. Los nombres deben caber
en la etiqueta ASCII del diagnóstico, hasta 37 caracteres imprimibles.

El banco no registra la semilla en su metadata. Conservar los comandos de
adquisición para documentar qué semilla se usó.

El generador reproduce lote01 en aproximadamente 0,5 s. Esto mide solo el
cálculo, no las adquisiciones ni las compilaciones. El objetivo de recalibración
en menos de 15 minutos requiere medir el procedimiento completo.

## Validación realizada al preparar el paquete

- Casos C++ de presión a 0/30/60 cmH2O y O2 de 20,95/60/100 %.
- Flujo ±50 L/min en tres mezclas e integración durante 1 s.
- Prueba de telemetría del sketch, incluido D con el juego activo.
- Reconstrucción del módulo de flujo con las 7200 muestras originales:
  18 emboladas dentro de ±3 %, máximo 0,076 %.
- Cinco pruebas de generación, repetibilidad del encabezado, validación y rechazo
  de juego/equipo erróneos con datos sintéticos de parámetros conocidos.
- Generación real desde las tres adquisiciones originales de lote01.
- Compilación host del modo mezclador y de la regresión base.

Windows bloqueó ejecutar el binario de regresión base y el de reproducción
completa de ambas mediciones en esta sesión. Los comandos están disponibles.
Compilación AVR y validaciones Wokwi de 0.8 pendientes.

## Primera comprobación con lote01

El paquete trae instaladas las constantes lote01 y:
ENSAYO_CALIBRACION_FLUJO=1, ENSAYO_CALIBRACION_O2=1,
ENSAYO_CALIBRACION_MEZCLADOR=0 y ENSAYO_BLOQUEO_WATCHDOG=false.

Exportar el sketch correcto para Uno, revisar el HEX y reiniciar Wokwi desde
cero antes de cada corrida. En modo medición las válvulas permanecen cerradas.

Desde la raíz del repo:

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --modo jeringa --sensores lote01 --semilla 2 --sin-procesamiento --rapido --salida .\resultados\lote01_08_jeringa
~~~

Después de reiniciar Wokwi:

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --modo calibracion_o2 --sensores lote01 --semilla 2 --sin-procesamiento --rapido --salida .\resultados\lote01_08_o2
~~~

Verificar las mediciones emitidas por el firmware:

~~~powershell
$flujoValidacion = Get-ChildItem .\resultados\lote01_08_jeringa\banco_*.jsonl | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$o2Validacion = Get-ChildItem .\resultados\lote01_08_o2\banco_*.jsonl | Sort-Object LastWriteTime -Descending | Select-Object -First 1
python .\calibracion\validar_juego.py --juego lote01 --flujo $flujoValidacion.FullName --o2 $o2Validacion.FullName --salida .\resultados\lote01_08_validacion.json
~~~

El verificador exige versión 0.8-medicion y etiqueta juego=lote01, comprueba
18 emboladas y tres mesetas. Las tolerancias predeterminadas siguen siendo
provisionales: ±3 % en volumen y ±3 pp en O2. También informa eventos de entrada
inválida para revisión. No reajusta coeficientes con los datos de validación.

## Recalibración de prueba02

Primero adquirir señales con semilla 1. Las constantes activas todavía pueden
ser las de lote01; los resultados calculados son provisionales durante esta
adquisición. El generador ajusta únicamente a partir de las lecturas crudas.

Con ENSAYO_CALIBRACION_MEZCLADOR=0, exportar y reiniciar para cada corrida:

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --modo jeringa --sensores prueba02 --semilla 1 --sin-procesamiento --rapido --salida .\resultados\prueba02_ajuste_flujo
~~~

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --modo calibracion_o2 --sensores prueba02 --semilla 1 --sin-procesamiento --rapido --salida .\resultados\prueba02_ajuste_o2
~~~

Para el mezclador, poner ENSAYO_CALIBRACION_MEZCLADOR=1, exportar y reiniciar.
El firmware debe identificar 0.8-mezclador:

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --escenario sano --sensores prueba02 --semilla 1 --duracion 15 --sin-procesamiento --rapido --salida .\resultados\prueba02_ajuste_mezclador
~~~

Generar las constantes desde los tres registros:

~~~powershell
$flujoAjuste = Get-ChildItem .\resultados\prueba02_ajuste_flujo\banco_*.jsonl | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$o2Ajuste = Get-ChildItem .\resultados\prueba02_ajuste_o2\banco_*.jsonl | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$mezcladorAjuste = Get-ChildItem .\resultados\prueba02_ajuste_mezclador\banco_*.jsonl | Sort-Object LastWriteTime -Descending | Select-Object -First 1
python .\calibracion\calibrar.py --juego prueba02 --flujo $flujoAjuste.FullName --o2 $o2Ajuste.FullName --mezclador $mezcladorAjuste.FullName --equipo .\equipo.json --salida .\calibracion\juegos\prueba02
~~~

Instalar el encabezado:

~~~powershell
Copy-Item .\calibracion\juegos\prueba02\calibracion_sensores.h .\firmware\firmware_base\calibracion_sensores.h
~~~

Poner ENSAYO_CALIBRACION_MEZCLADOR=0, exportar nuevamente y reiniciar Wokwi.
La etiqueta de diagnóstico debe ser juego=prueba02.

Repetir jeringa y O2 con --sensores prueba02 --semilla 2, guardando en carpetas
prueba02_validacion_flujo y prueba02_validacion_o2. Luego:

~~~powershell
$flujoValidacion = Get-ChildItem .\resultados\prueba02_validacion_flujo\banco_*.jsonl | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$o2Validacion = Get-ChildItem .\resultados\prueba02_validacion_o2\banco_*.jsonl | Sort-Object LastWriteTime -Descending | Select-Object -First 1
python .\calibracion\validar_juego.py --juego prueba02 --flujo $flujoValidacion.FullName --o2 $o2Validacion.FullName --salida .\resultados\prueba02_validacion.json
~~~

Conservar fuentes, comandos, encabezados, manifiestos y tiempos. La segunda
validación no debe reutilizarse para reajustar las constantes antes de aceptar
sus resultados. El cierre de fase 3 sigue pendiente de las pruebas en Wokwi,
ambos juegos y los criterios acordados por el equipo.
