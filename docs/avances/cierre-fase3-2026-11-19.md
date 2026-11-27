# Auditoría de calibraciones — 19/11/2026

## Actualización para el commit de fase 3

Al preparar los comandos de Git se observó una recalibración posterior de
prueba02. El manifiesto actual usa corridas de 13:13, 13:15 y 13:24 y el
encabezado activo coincide con esa nueva generación. La validación independiente
revisada en este documento corresponde al encabezado anterior, usado a las 09:56
y 09:58. La validación actualizada del nuevo encabezado queda pendiente.

Para conservar la versión validada, se adjunta su encabezado y manifiesto en
calibracion/historico/prueba02-validado-0956/. Sus fuentes originales continúan
identificadas por sus SHA-256. Las constantes actuales se conservan como el
resultado de la recalibración cronometrada comunicado por el responsable.

El commit registra el estado y sus evidencias. Antes de usar las constantes
nuevas como base del control, repetir jeringa y O2 con ellas instaladas y otra
semilla. El cierre funcional previo de los dos juegos sigue respaldado por el
histórico; no se atribuyen aquellas corridas a la nueva revisión del encabezado.

## Revisión anterior

## Resultado funcional

La validación de la versión 0.8-medicion pasó para lote01 y prueba02 en Wokwi,
con los criterios provisionales de ±3 % por embolada y ±3 puntos porcentuales
en las mesetas de O2.

| Juego | Emboladas aprobadas | Máximo error de volumen | Máximo error O2 en mesetas |
| --- | --- | --- | --- |
| lote01 | 18/18 | 0,1 % | 0,17 pp |
| prueba02 | 18/18 | 0,2 % | 0,15 pp |

Los verificadores se repitieron sobre los JSONL. En las cuatro corridas no se
encontraron eventos de entrada inválida. Las corridas terminaron FIN y las
etiquetas del firmware coinciden con el juego de cada ensayo.

La comprobación con dos juegos distintos está completada en estas condiciones
de simulación. La corrección de presión y densidad cuenta además con casos C++
a presiones y mezclas no atmosféricas; las corridas de jeringa y calibración O2
se hicieron con las referencias impuestas por el banco.

## Trazabilidad

- Los seis SHA-256 de los manifiestos coinciden con sus JSONL de origen.
- Los tres registros de cada manifiesto identifican el mismo juego y equipo.
- Se ejecutó nuevamente calibrar.py para ambos juegos a partir de esas fuentes.
- Las once constantes de cada juego se reprodujeron con los valores guardados.
- Los dos encabezados regenerados coinciden con los originales, comparando texto.
- El encabezado activo del sketch coincide byte por byte con el de prueba02.

Las fuentes de ajuste son distintas de las fuentes utilizadas para validar las
mediciones. La semilla no está registrada por el banco dentro de la metadata;
su valor procede de los comandos ejecutados y comunicados por el responsable.

## Tiempo de recalibración de prueba02

| Adquisición | Inicio | Fin | Duración real |
| --- | --- | --- | --- |
| Jeringa | 09:29:15,685 | 09:32:00,771 | 2 min 45,086 s |
| O2 | 09:32:36,669 | 09:41:03,404 | 8 min 26,735 s |
| Mezclador | 09:44:29,149 | 09:45:11,175 | 42,026 s |

Las corridas suman 11 min 53,847 s de ejecución. Entre el primer inicio y el
último fin transcurrieron 15 min 55,490 s, incluidos 4 min 1,643 s entre corridas.
Este intervalo no incluye la generación e instalación posteriores del encabezado.

Los timestamps anteriores corresponden a la primera secuencia revisada.

En una nueva recalibración, Agustín informó el resultado:
Tiempo total: 12:30. Menos de 15 minutos: True.

Se registra el objetivo de tiempo cumplido según ese cronometraje comunicado
por el responsable. El agente no recibió los registros ni el método de ese
nuevo cronometraje. Las evidencias anteriores se conservan como historial.

## Estado y próximos pasos

La parte funcional de calibración con dos juegos está validada en simulación.
El tiempo de recalibración queda registrado como cumplido según el nuevo
cronometraje de 12 min 30 s comunicado por el responsable.

Antes del cierre definitivo:
- Conservar la salida del cronometraje de 12:30 y sus condiciones junto al repo.
- Confirmar con el equipo los criterios provisionales.
- Conservar fuentes, manifiestos, encabezados y resultados de verificación.
- Mantener identificados los pendientes de hardware y validación temporal.

Se puede cerrar la fase 3 en el alcance de simulación con los criterios
provisionales utilizados y avanzar a control de ventilación. Se mantienen las
limitaciones de validación en placa y la revisión de criterios con el equipo.

## Fuentes verificadas

- calibracion/juegos/lote01/coeficientes.json y calibracion_sensores.h.
- calibracion/juegos/prueba02/coeficientes.json y calibracion_sensores.h.
- firmware/firmware_base/calibracion_sensores.h.
- resultados/lote01_08_jeringa/banco_2026-11-19_090639_jeringa.jsonl.
- resultados/lote01_08_o2/banco_2026-11-19_091913_calibracion_o2.jsonl.
- resultados/prueba02_validacion_flujo/banco_2026-11-19_095603_jeringa.jsonl.
- resultados/prueba02_validacion_o2/banco_2026-11-19_095822_calibracion_o2.jsonl.
- Los seis registros de ajuste identificados en los manifiestos.
