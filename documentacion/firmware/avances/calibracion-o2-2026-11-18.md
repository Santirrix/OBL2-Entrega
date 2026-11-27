# Calibración de celda O2 — lote01, 18/11/2026

Fuente: muestras_2026-11-18_225338_calibracion_o2.csv, 21000 ticks.
La corrida 0.5-flujo terminó FIN, 0 plazos vencidos del modo rápido, 0 tramas
inválidas, 0 A atrasadas, 0 reinicios y 25 T/s.

## Ajuste y verificación

Se promedian 2000 muestras por ventana. Se usan tick y dt=10 ms para ubicar
las lecturas. Los últimos 20 s de las primeras dos mesetas definen dos puntos.
La tercera meseta se reserva para verificar el retorno a aire.

| Ventana s | Referencia % | Media uV | Desviación uV |
| --- | --- | --- | --- |
| 40–60 | 20,95 | 9221,530 | 19,805 |
| 130–150 | 100 | 44015,983 | 19,948 |
| 190–210 | 20,95 | 9226,446 | 20,071 |

Conversión a presión de referencia:
O2 [%] = 0,00227191385937 × o2_uv − 0,000521811623247.

El retorno reconstruido da 20,96117 %, error +0,01117 puntos porcentuales.
Los dos puntos usados para ajustar coinciden por construcción; el retorno es
la comprobación adicional dentro de la misma corrida. T90 observado desde
las lecturas: 12,00 s al subir y 11,95 s al bajar. Se obtuvo del primer cruce
del 90 % del cambio entre mesetas; es una estimación afectada por ruido.

Se usa la señal cruda o2_uv y las concentraciones de referencia del protocolo.
No se usaron parámetros internos del modelo de sensores. La conversión no
recorta valores a 0–100 %, para conservar los errores de ajuste observables.

## Firmware 0.6-o2

medicion_o2.cpp incorpora la función de conversión. Las tramas D cada 100 ticks
añaden o2_x100, concentración porcentual multiplicada por 100. Ejemplo:
o2_x100=2095 representa 20,95 %. T conserva el flujo y volumen previos.

La conversión vale para lote01 y las condiciones de referencia atmosféricas.
La compensación por presión parcial durante ventilación y la ganancia definitiva
del acondicionamiento eléctrico quedan pendientes. El firmware recibe uV del
banco; la implementación física requerirá su conversión desde ADC.

## Validación preparada

- Prueba C++ de los dos puntos aproximados, monotonicidad y salida completa del
  sketch: A, T, E y D con o2_x100=2095.
- Regresión previa con ambos modos de calibración desactivados, 30000 ticks.
- Compilación host del conjunto con calibración habilitada.
- Compilación AVR y corrida Wokwi de 0.6 pendientes.

El siguiente ensayo utiliza semilla 2 sin reajustar los coeficientes.
Se propone ±3 puntos porcentuales en mesetas estabilizadas como criterio
provisional de desarrollo. El equipo debe confirmar ese criterio.
verificar_o2_log.py comprueba las D emitidas en las tres ventanas, no vuelve
a calcular el ajuste desde las señales crudas.

## Comandos desde la raíz del repo

Después de exportar firmware 0.6 y reiniciar Wokwi desde cero:

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --modo calibracion_o2 --sensores lote01 --semilla 2 --sin-procesamiento --rapido --salida .\resultados\o2_validacion_06
~~~

Al finalizar, seleccionar el JSONL nuevo y verificar:

~~~powershell
$registroO2 = Get-ChildItem .\resultados\o2_validacion_06\banco_*.jsonl | Sort-Object LastWriteTime -Descending | Select-Object -First 1
python .\calibracion\verificar_o2_log.py $registroO2.FullName --tolerancia-pp 3
~~~

Conservar informe, CSV y JSONL. Luego quedan la calibración de las líneas del
mezclador y la integración de las correcciones de presión y densidad.
