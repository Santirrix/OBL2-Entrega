# Calibración inicial de flujo — lote01

Fecha: 18/11/2026. Fuente: muestras_2026-11-18_222018_jeringa.csv.
Banco en modo jeringa, 7200 lecturas, escala 60 cuentas/Pa y paso 10 ms.

## Adquisición

FIN a 72 s, 18 emboladas de 1 L. Telemetría 25 T/s, 11 plazos vencidos,
6 A atrasadas y 0 reinicios. El firmware informó tres rechazos de entrada
agrupados en dos eventos TRAMA_INVALIDA. La reconstrucción del CSV usa todas
las lecturas del banco; la recepción efectiva y las pérdidas deben verificarse
en la nueva corrida del firmware.

## Método

El cero usa tick*0,01 < 2 s. La columna t del CSV corresponde al final del
paso; las lecturas S se generaron al inicio. Se ajustó dp=a*Q+b*Q*abs(Q),
con dp en Pa y Q en L/min. Los coeficientes positivos se obtienen minimizando
el error de volumen de 1 L integrado por trapecios. No se usaron columnas
de flujo real, estados del modelo ni parámetros internos del juego.

Se usaron las primeras dos repeticiones de cada velocidad y sentido para
ajustar (12 emboladas). Las terceras repeticiones se reservaron para verificar
(6 emboladas de la misma adquisición). Falta una corrida independiente.
Se incluyó un tick previo y 0,5 s posterior a cada embolada, en concordancia
con la ventana de evaluación del banco.

## Resultados

- Cero dp: -0.252750 Pa.
- Desviación de dp en reposo: 0.190270 Pa.
- a: 1.521000981 Pa/(L/min).
- b: 0.018685612 Pa/(L/min)^2.
- Offset paw respecto de 200 mV: 16.765 mV.
- Offset de reservorio respecto de 200 mV: -24.275 mV.

| Embolada | Duración s | Sentido | Uso | Volumen mL | Error de magnitud % |
| --- | --- | --- | --- | --- | --- |
| 1 | 3.0 | +1 | ajuste | 999.410 | -0.0590 |
| 2 | 3.0 | -1 | ajuste | -1000.758 | +0.0758 |
| 3 | 3.0 | +1 | ajuste | 999.771 | -0.0229 |
| 4 | 3.0 | -1 | ajuste | -1000.180 | +0.0180 |
| 5 | 3.0 | +1 | verificacion | 999.523 | -0.0477 |
| 6 | 3.0 | -1 | verificacion | -1000.330 | +0.0330 |
| 7 | 1.5 | +1 | ajuste | 999.438 | -0.0562 |
| 8 | 1.5 | -1 | ajuste | -1000.434 | +0.0434 |
| 9 | 1.5 | +1 | ajuste | 999.567 | -0.0433 |
| 10 | 1.5 | -1 | ajuste | -1000.227 | +0.0227 |
| 11 | 1.5 | +1 | verificacion | 999.828 | -0.0172 |
| 12 | 1.5 | -1 | verificacion | -1000.430 | +0.0430 |
| 13 | 1.0 | +1 | ajuste | 999.723 | -0.0277 |
| 14 | 1.0 | -1 | ajuste | -1000.202 | +0.0202 |
| 15 | 1.0 | +1 | ajuste | 1000.302 | +0.0302 |
| 16 | 1.0 | -1 | ajuste | -999.985 | -0.0015 |
| 17 | 1.0 | +1 | verificacion | 999.690 | -0.0310 |
| 18 | 1.0 | -1 | verificacion | -999.893 | -0.0107 |

## Firmware 0.5-flujo

Se incorpora medicion_flujo.cpp con inversión cuadrática estable e integración
por trapecios con signo. El volumen se reinicia al iniciar una nueva sesión,
no entre emboladas. La base de tiempo procede de tick y dt_ms negociado.
En caso de muestras omitidas interpola linealmente entre las recibidas.

En la telemetría T se informan flujo y volumen integrados. La presión se deja
vacía hasta incorporar su conversión. La fase I/E identifica el signo de flujo
en este ensayo de jeringa. Los actuadores permanecen cerrados.

ENSAYO_CALIBRACION_FLUJO=1 habilita este modo. Los coeficientes son para lote01
con aire de referencia. La corrección por densidad de una mezcla de O2 queda
pendiente. Recalibrar al cambiar el juego de sensores.

## Validación realizada

El ajuste Python reconstruye las seis emboladas reservadas con error de
magnitud entre -0,048 % y +0,043 %. El código C++ de medición se reprodujo
sobre las 7200 lecturas usando float: las 18 emboladas quedan dentro de
±0,076 %. Se verificaron signo, reinicio del integrador y tick duplicado.
La regresión de protocolo y UART pasa con el modo de flujo desactivado.

Se adopta provisionalmente ±3 % por embolada como criterio de desarrollo,
basado en el ejemplo del roadmap. El equipo debe confirmar ese criterio.
La validación de T y del volumen emitido por el Uno simulado sigue pendiente.
La compilación AVR debe realizarse en Arduino IDE.

## Siguiente ensayo

Reemplazar firmware/ con el paquete, abrir el sketch correcto, exportar el HEX
y reiniciar Wokwi desde cero. Confirmar versión 0.5-flujo. Ejecutar otra corrida
de jeringa con semilla 2 para separar la nueva validación del ruido del ajuste.
El script ajustar_flujo.py permite reproducir el ajuste original, pero no se
deben cambiar los coeficientes usando los resultados de verificación.

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --modo jeringa --sensores lote01 --semilla 2 --sin-procesamiento --rapido --salida .\resultados\jeringa_validacion_05
~~~

Esperado: FIN, sin reinicios, comunicación dentro de límites y cambios de
volumen cercanos a +1000 y -1000 mL en las 18 emboladas. Registrar cualquier
TRAMA_INVALIDA, RAM y tiempo del paso. Falta ajustar la celda O2 y los caudales
de las líneas del mezclador para cerrar la fase 3.

## Uso de IA

Codex preparó el ajuste y el código. Agustín realizó la adquisición con Wokwi.
El equipo debe revisar método, unidades y criterio para la defensa.
