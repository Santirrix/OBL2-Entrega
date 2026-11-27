# Cierre de fase 4: control y mediciones en simulacion

Fecha: 2026-11-20. Firmware de referencia: **0.9-control-aj4**. Juego de sensores: **prueba02**. Semilla de las corridas Wokwi: **2**.

## Estado y alcance del cierre

**Control y mediciones de la fase 4 validados en PC y Wokwi.** Este cierre corresponde al bloque de control y medicion en modo ingenieria, con las consignas, escenarios y criterios indicados abajo. No equivale al cumplimiento total de las metas del proyecto ni a una validacion fisica o clinica.

Quedan expresamente pendientes la alarma de desconexion en <=3 segundos, incluida en la tabla de metas del documento Fase1_para_carril_firmware.pdf y prevista para la fase 5 de alarmas, y los ensayos fisicos y temporales con Arduino Uno. No se declararan cumplidas esas metas a partir de estas simulaciones.

La fase 5 no se inicia en esta entrega; se retomara en otra jornada.

## Implementacion entregada

- Control respiratorio por fases de entrega, pausa y espiracion, con reparto pulsado, pausa inspiratoria y resumen R por respiracion.
- Limite predictivo de presion conservado del ajuste 3: distingue reapertura y flujo continuo, con margen de 1 cmH2O.
- Ajuste 4: adaptacion inicial de volumen acotada, tratamiento de cuantizacion y cuota de ticks abiertos por respiracion para impedir un pulso adicional.
- Uso de mediciones calibradas y constantes del juego prueba02; no se modificaron las calibraciones de fase 3 para ajustar estos resultados.
- VTe vacio al saturar dp en espiracion y recuperacion numerica en los ciclos posteriores.
- Verificadores de saturacion inyectada y precision por ciclo, con pruebas de regresion.

## Matriz Wokwi: seis corridas de 300 segundos

En las corridas de precision se descartan solo los primeros cinco ciclos completos por estabilizacion y el ultimo ciclo incompleto. Los plazos vencidos se conservan en las evidencias.

| Caso | VT mL / rpm / I:E / PEEP / Plim / FiO2 | Ciclos evaluados | VT real minimo-maximo mL | Pico maximo de toda la captura cmH2O | Plazos vencidos / 30000 |
|---|---|---:|---:|---:|---:|
| sano | 400 / 20 / 1:2 / 15 / 35 / 100 | 94 | 399.2-403.0 | 30.510 | 0 |
| sdra | 300 / 20 / 1:2 / 10 / 35 / 60 | 94 | 292.5-308.4 | 33.500 | 1 |
| epoc | 400 / 12 / 1:3 / 5 / 35 / 40 | 54 | 406.8-409.2 | 32.529 | 0 |
| adicional1 | 400 / 16 / 1:2 / 8 / 35 / 50 | 74 | 394.4-397.5 | 29.325 | 0 |
| adicional2 | 400 / 12 / 1:3 / 5 / 35 / 80 | 54 | 393.0-409.9 | 32.932 | 4 |
| limitado por presion (SDRA) | 400 / 20 / 1:2 / 15 / 35 / 100 | 94 | 241.3-244.1 | 34.597 | 2 |

Los cinco casos que exigen VT cumplieron +/-10 mL respecto a su consigna. En SDRA la consigna ensayada fue 300 mL; este resultado no demuestra entrega de 400 mL en ese paciente bajo el mismo limite de presion. El caso limitado por presion exige respetar Plim y admite volumen inferior a la consigna; su pico absoluto fue 34.597 cmH2O frente al limite de 35.

Los seis informes terminaron FIN, con cero tramas invalidas y cero reinicios, telemetria de 25 Hz y FiO2 estabilizada segun el criterio del banco. Los plazos vencidos de cada corrida quedaron por debajo del limite del 5%. La simulacion se ejecuto con --rapido; no acredita cumplimiento temporal en hardware real.

## Precision por ciclo

El usuario ejecuto verificar_mediciones.py sobre las seis capturas. Se confirmaron el JSON, sus huellas SHA-256 y los estados individuales: **464 ciclos aprobados para VTe, pico y meseta**.

| Magnitud | Criterio | Error absoluto maximo observado |
|---|---|---:|
| VTe informado | <=4 mL + 15% del real, para real >50 mL | 7.5 mL |
| Presion pico informada | <=2 cmH2O + 4% del real absoluto | 0.185 cmH2O |
| Meseta informada | <=2 cmH2O + 4% del real absoluto | 0.512 cmH2O |

VTe utiliza la referencia vt_real_ml del banco, con su misma delimitacion y redondeo. Meseta se compara con paw al final de pausa, no con el maximo alveolar de todo el ciclo. La resolucion de T deja varios instantes posibles: se exige cumplir la tolerancia frente a todos; una referencia ambigua no se cuenta como aprobada. Los CSV conservan mediciones, referencias, tolerancias y errores por ciclo.

## Saturacion y recuperacion

Ensayo independiente de 60 segundos con falla inyectada en el banco mediante un envoltorio Python: dp=-30000 cuentas durante espiracion entre 12 y 18 segundos. Firmware y banco docente originales sin modificaciones para introducir la falla.

- Muestras inyectadas: ticks 1200, 1372 y 1672.
- R con VTe vacio: ticks 1264, 1564 y 1864.
- VTi numerico en las respiraciones afectadas y VTe numerico antes y despues de la falla.
- Resultado de verificar_saturacion.py: ok=true, sin errores.

Esta evidencia valida el tratamiento de una saturacion inyectada y la recuperacion; no demuestra saturacion fisica causada por el paciente. El escenario llamado saturacion de la matriz de PC no se usa como prueba de saturacion efectiva.

## Pruebas y trazabilidad

- Matriz C++ de escritorio: siete escenarios, 300 segundos por caso, con criterios de VT y pico aprobados en el ajuste 4.
- Prueba C++ unitaria de control: parametros atomicos, calendario, presion, cierre con caudal cero, saturacion, muestras omitidas, reinicio e historial adaptativo.
- Regresiones previas del parser/sesion y compensaciones de fase 3.
- Verificador de saturacion: cinco pruebas de regresion.
- Verificador de precision: diez pruebas de regresion y ejecucion sobre las seis capturas del usuario.

La primera corrida corta de Wokwi, informe 2026-11-20_100902, fallo por 266 plazos vencidos (8.9%) y volumen fuera de tolerancia. La repeticion 2026-11-20_101430 no tuvo atrasos y paso los criterios del ensayo corto. Se conservan ambas como diagnostico historico; no se atribuye causalidad al cambio de terminal. El cierre de control se respalda en las corridas largas posteriores.

## Archivos que respaldan este cierre

- firmware/firmware_base/: fuentes del firmware y configuracion final.
- firmware/tests/: pruebas C++ y matriz de escritorio.
- firmware/simulacion/: enlace Wokwi y verificadores de saturacion y precision.
- escenarios_fase4.json: pacientes adicionales R=7/C=35 y R=18/C=45.
- docs/avances/fase4-control-ajuste4.md, fase4-ensayo-saturacion.md y fase4-precision-por-ciclo.md: procedimientos y resultados.
- docs/evidencias/matriz09_ajuste4/, precision09_ajuste4/ y saturacion_inyectada_host/: evidencias entregadas con los paquetes.
- resultados/matriz09_ajuste4/resumen_matriz.json: resumen de la matriz de PC ejecutada por el usuario.
- resultados/wokwi09_ajuste4_30s/: primera corrida corta y repeticion.
- resultados/wokwi09_ajuste4_sano_300s/, wokwi09_ajuste4_sdra_300s/, wokwi09_ajuste4_epoc_300s/, wokwi09_ajuste4_adicional1_300s/, wokwi09_ajuste4_adicional2_300s/: capturas normales.
- resultados/wokwi09_limitadoporpresion_sdra_300s/: ensayo del limite.
- resultados/wokwi09_saturacion_inyectada_60s/: captura y verificacion de la falla.
- resultados/precision09_ajuste4/: verificacion_mediciones.json y CSV por ciclo.

Para Git se conservan JSONL originales, informes, CSV de ciclos y verificaciones. Los CSV de muestras se pueden regenerar desde el JSONL y no son necesarios para el paquete de cierre. No se agregan ejecutables, HEX, carpetas build, caches Python ni VCD generados.

La configuracion final queda en los valores base: VT400 mL, 20 rpm, I:E1:2, PEEP15, Plim35 y FiO2 100%; ENSAYO_UART_SOFTWARE=1 y ENSAYO_BLOQUEO_WATCHDOG=false. Las consignas particulares de cada ensayo se conservan en su trama P y en la tabla anterior.

La ruta firmware del wokwi.toml actual apunta a un directorio local arduino_build_196666. Al reproducir la simulacion en otro equipo, exportar el HEX y ajustar esa ruta; los binarios generados no se versionan.

## Pendientes para retomar

1. Implementar y ensayar las alarmas de fase 5, incluida la desconexion en <=3 segundos. La ausencia de tramas L en estas corridas no constituye validacion de alarmas.
2. Completar la tabla de alarmas con condiciones, umbrales, persistencia, resolucion, prioridad y tiempos de respuesta.
3. Repetir las comprobaciones pertinentes en Arduino Uno real y evaluar tiempos fisicos, carga UART y equivalencia de modos.
4. Mantener visibles las diferencias entre cierre del bloque simulado, cumplimiento de todas las metas del documento y validacion final del proyecto.

No se realizo commit ni push automaticamente desde esta asistencia. Se entregan el documento y comandos para que el integrante responsable los ejecute.
