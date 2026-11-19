# Cierre de validación de prueba02 — 19/11/2026

Firmware: 0.8-medicion. Juego activo: prueba02.
Nueva validación con semilla 3, informada por el responsable, manteniendo las
constantes generadas con los registros de ajuste de las 13:13–13:24.

## Resultado

- Las 18 emboladas cumplen el criterio provisional ±3 %.
- Máximo error de volumen de las tramas T: 1 mL, equivalente a 0,1 %.
- O2: medias de 20,947 %, 100,013 % y 20,937 % en las tres mesetas.
- Error máximo de O2: 0,10 puntos porcentuales, dentro de ±3 pp.
- Las dos corridas terminaron FIN, con cero plazos vencidos en modo rápido,
  cero tramas inválidas, cero A atrasadas y cero reinicios.
- Telemetría: 25 T/s; cero eventos de entrada inválida.
- El verificador fue ejecutado nuevamente por el agente y pasó.

El verificador utiliza el tick emitido en T para ubicar el volumen. El informe
del banco ubica las muestras según su recepción; hay una diferencia puntual
de 1 mL entre ambos resúmenes que no altera los máximos ni la aceptación.

## Encabezado congelado para iniciar fase 4

El encabezado activo y el generado para prueba02 coinciden byte por byte.
SHA-256:
e59bc2a92367a2a990c55589d4b4f33f1d8087aee6d46540e14d70918285e30c

Los tres hashes de los archivos fuente del manifiesto siguen coincidiendo.
La verificación independiente corresponde ahora a esta revisión de las constantes.
La pendiente consignada en el PR sobre revalidar el encabezado regenerado queda
resuelta con estas corridas.

## Evidencia

- resultados/prueba02_cierre_flujo/banco_2026-11-19_135037_jeringa.jsonl
- resultados/prueba02_cierre_flujo/informe_2026-11-19_135037_jeringa.txt
- resultados/prueba02_cierre_o2/banco_2026-11-19_135310_calibracion_o2.jsonl
- resultados/prueba02_cierre_o2/informe_2026-11-19_135310_calibracion_o2.txt
- resultados/prueba02_cierre_validacion.json
- calibracion/juegos/prueba02/coeficientes.json
- calibracion/juegos/prueba02/calibracion_sensores.h

## Estado

Fase 3 cerrada en el alcance de simulación y con los criterios provisionales
utilizados, junto a la validación previa de lote01 y el tiempo de recalibración
de 12:30 informado por el responsable.

La validación física, los plazos de 10 ms en placa y los demás pendientes de
hardware conservan su condición. Las nuevas corridas de validación se guardan
como evidencia y no se reutilizan para reajustar el encabezado de referencia.

Próximo incremento: 0.9-control, ciclo ventilatorio y ensayo inicial del paciente
sano conforme al documento de traspaso de diseño.
