# Calibración O2 validada y preparación del mezclador — 19/11/2026

## Oxígeno

Corrida: resultados/o2_validacion_06/informe_2026-11-19_080958_calibracion_o2.txt.
Firmware 0.6-o2, lote01, semilla 2, 210 s rápidos, FIN.
0 tramas inválidas, 1 respuesta A atrasada, 0 reinicios y 25 T/s.
Verificador repetido sobre el JSONL:

| Ventana s | Media % | Error máximo de muestras pp |
| --- | --- | --- |
| 40–60 | 20,938 | 0,110 |
| 130–150 | 99,999 | 0,160 |
| 190–210 | 20,976 | 0,130 |

Las tres mesetas cumplen la tolerancia provisional de ±3 pp sin reajustar.
Se valida la conversión de lote01 a presión de referencia en simulación.
La compensación por presión parcial, ganancia definitiva del acondicionamiento
y comprobación física siguen pendientes.

## Firmware 0.7-mezclador

El modo se habilita con ENSAYO_CALIBRACION_MEZCLADOR=1. Watchdog activo, bloqueo
del ensayo desactivado y carga UART por software activa.

Secuencia del ensayo con el banco de 10 ms por tick:

1. 200 muestras iniciales con válvulas cerradas para el cero de pres_mv.
2. Llenado por aire hasta 0,4 bar manométricos.
3. Reposo de 20 ticks.
4. Pulso de cinco ticks de aire, repetido tres veces con reposos.
5. Pulso de cinco ticks de O2, repetido tres veces con reposos.
6. FIN interno, ambas líneas cerradas. vinsp y piloto permanecen en cero.

Una discontinuidad de tick, señal de presión inválida o presión ≥0,8 bar
lleva a ERROR y deja ambas líneas cerradas. El límite no permite certificar
seguridad física. El ensayo está preparado para el simulador y un reservorio
inicialmente vacío en presión manométrica.

D informa mix=CERO, LLENADO, PAUSA, PULSO, FIN o ERROR, y el número de pulsos
completados. El banco se sigue ejecutando hasta completar la duración solicitada.
El informe no evalúa automáticamente el caudal del mezclador.

## Cálculo reproducible

analizar_mezclador.py lee exclusivamente tick, pres_mv y comandos de actuadores
del CSV y el volumen de equipo.json. Identifica los seis pulsos de cinco ticks,
promedia cinco muestras cerradas antes/después y aplica:

- DeltaP [bar] = (media_mv_final - media_mv_inicial) / 4500.
- Referencia de subida [bar/tick] = DeltaP / 5.
- Q [L/min] = V_res [L] × DeltaP / 1,01325 × 60 / 0,05.

Se supone gas a temperatura constante y se expresa el caudal equivalente a
1,01325 bar absolutos a la temperatura del ensayo. Se guarda cada pulso y media,
desviación y dispersión relativa por línea. El cero se estima de las 200 muestras.

Con equipo.json actual, el rango aproximado de 0,4 a 0,78 bar se mantiene por
debajo del alivio y en régimen estrangulado de las restricciones con regulación
a 2,5 bar manométricos. Los caudales obtenidos se comparan con los valores de
diseño de 75,0 L/min para aire y 71,4 L/min para O2. Repetir el análisis si cambia
volumen, presión de regulación u orificios.

## Validación realizada

- Prueba C++: seis pulsos, exclusión mutua, inspiración cerrada, fin, salto de
  tick y límite de presión.
- Regresión de protocolo/UART: 30000 ticks con modos de calibración desactivados.
- Compilación host del conjunto con el modo mezclador activado.
- Controlador C++ conectado al modelo Python del banco, con lecturas pres_mv
  de lote01 y ruido semilla 1: FIN, aire 75,29 L/min, O2 71,37 L/min.
  La estimación usa señales crudas, no valores internos del sensor.
- Compilación AVR, recepción serial y corrida Wokwi pendientes.

Estas pruebas de escritorio no verifican interrupciones ni plazos físicos.

## Ensayo Wokwi

Exportar firmware 0.7 para Uno, revisar HEX y reiniciar Wokwi desde cero.
Conservar equipo.json del ensayo; la versión inicial no acciona válvulas reales.

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --escenario sano --sensores lote01 --semilla 1 --duracion 15 --sin-procesamiento --rapido --salida .\resultados\mezclador_cal_07
~~~

Después:

~~~powershell
$muestrasMezclador = Get-ChildItem .\resultados\mezclador_cal_07\muestras_*.csv | Sort-Object LastWriteTime -Descending | Select-Object -First 1
python .\calibracion\analizar_mezclador.py $muestrasMezclador.FullName --equipo .\equipo.json --salida .\resultados\mezclador_cal_07\caudales.json
~~~

Revisar informe, seis pulsos y D con mix=FIN pulsos=6. Si aparece ERROR, conservar
el JSONL y el CSV y revisar el motivo antes de aceptar los coeficientes.
Para confirmar repetibilidad independiente, repetir después con semilla 2.
El código entrega estimaciones; falta aceptar los resultados del ensayo antes
de incorporar referencias al control de mezcla y GAS_FALLA.
