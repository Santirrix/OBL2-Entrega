# Congelamiento funcional del firmware 0.12.4

**Fecha:** 26/11/2026. **Versión:** `0.12.4-vol`.

Se congela esta versión como base de integración del Arduino Uno con el módulo
de procesamiento. El congelamiento identifica una implementación y sus evidencias;
la integración con la aplicación real y la aceptación en placa física siguen abiertas.
La etiqueta de Git propuesta es `firmware-0.12.4`, creada después del commit.

## Alcance y referencias

- La consigna requiere un Arduino Uno real conectado por USB al banco de paciente
  virtual, sin sensores ni válvulas físicos para ese ensayo. Wokwi fue una herramienta
  de desarrollo mientras no estuvo disponible la placa; no es un entregable obligatorio.
- El firmware tiene modos ingeniería y clínico, con adquisición/salidas separadas
  del control. El enlace con la Raspberry Pi usa UART por software.
- El PDF del carril de diseño actualizado el 23/11/2026 complementa la consigna
  con decisiones de control, ADC, alarmas, protecciones y asignación de pines.
- El contrato implementado por firmware está en
  [`protocolo-procesamiento-v3.txt`](../../protocolo-procesamiento-v3.txt).
  Su compatibilidad con la aplicación real debe confirmarse con el compañero.

## Implementado y comprobado en los alcances registrados

| Bloque | Contenido |
|---|---|
| Base | Firmware modular; parser, sesión, checksum, tramas incompletas/inválidas y recuperación; handshake y respuesta A por muestra. |
| Sensores y calibración | Capa ADC común con ingeniería; DP digital; ceros de presión; calibraciones de flujo, O₂ y mezclador; constantes por juego; compensación de presión de O₂ y densidad del flujo. |
| Ventilación | Volumen, frecuencia, I:E, PEEP y FiO₂; pausa/meseta; predictor y límite de presión; reparto pulsado; integración de flujo y tratamiento de campos inválidos. |
| R2/R6 | Pausa recortada y validez de meseta; compensación de PEEP e inhibiciones; VTe vacío cuando corresponde. |
| Alarmas | PAW_ALTA, PAW_BAJA, PEEP_BAJA, VT_ALTO, VT_BAJO, APNEA, GAS_FALLA, FIO2_ALTA, FIO2_BAJA, ALIM_FALLA y COM_FALLA; persistencias, recuperación e inhibiciones. |
| Equipo | Watchdog, buzzer técnico, retención/apagado, riel de válvulas y V_INSP trabada, con ensayos de software/simulación. |
| Procesamiento | Telemetría, resúmenes, alarmas/eventos, parámetros, confirmaciones, heartbeat y resincronización, probados con un receptor simulado. |
| Modo clínico | Planificador autónomo de 10 ms, adquisición ADC/I²C y salidas GPIO/PWM; validación de simulación desde 0.12.1 y regresiones posteriores. |

Esta tabla no declara que todos esos bloques hayan sido ensayados físicamente
ni que exista una prueba completa Arduino–aplicación Raspberry Pi.

## Evidencias que respaldan el congelamiento

Las ejecuciones de escritorio del usuario están en
`outputs/volumen0124_20261125_222848/semilla3` y `semilla4`, fuera de OneDrive.

| Comprobación | Resultado |
|---|---|
| Banco, prueba02, semilla 3 | 34/34 casos; 300 s simulados por caso; cero criterios incumplidos. |
| Banco, prueba02, semilla 4 | 34/34 casos; 300 s simulados por caso; cero criterios incumplidos. |
| Pruebas incluidas en cada batería | 13/13 unitarias; 5/5 clínicas; 8/8 de enlace; 14/14 regresiones. |
| Oráculos Python | 17/17; comprobaciones negativas para evitar aprobaciones sin evidencia. |
| Compilación comunicada por Agustín | Uno OBL2 compacto, banco/SDRA: flash 31.918/32.256 bytes; SRAM global 1.301/2.048 bytes. |
| Fuentes de MCU | Manifiesto de 70 archivos, normalizando finales de línea; permite comprobar el perfil normal antes del commit. |

La matriz anterior pertenece a `prueba02`. Las calibraciones previas de `lote01`
y `prueba02` no equivalen a una matriz completa de control con ambos juegos.

### Correcciones finales

- **0.12.2:** desconexión detectada en 2 s simulados en sano, SDRA y EPOC,
  según los ensayos de Wokwi aprobados por el usuario; predictor conservado.
- **0.12.3:** recuperación de las líneas de gas con confirmaciones frescas y
  manejo del transitorio de O₂. Agustín informó aprobación de escritorio y
  Wokwi para aire y O₂, estados `[1,0]` y errores vacíos.
- **0.12.4:** cuota de pulsos redondeada y extrapolación de VTi limitada al
  arranque; banda interna de adaptación ajustada manteniendo VT real ±10 mL.
  `VT_BAJO` durante aumento de resistencia se acepta como secundaria solo con
  evidencia de dos resúmenes bajos, corte efectivo y recuperación. No se
  suprimió esa alarma ni se sustituyó la detección principal de PAW_ALTA.

### Lo que Wokwi todavía no acredita

Las corridas largas de `adicional2` con 0.12.4 se interrumpieron por falta de A:
ticks 5321, 4472 y 4274, este último con ventana funcional de PC de 10 s.
Son capturas incompletas. No acreditan los 300 s ni permiten evaluar criterios
finales. La causa del silencio no quedó identificada.

El modo clínico 0.12.1 tuvo una corrida aprobada de unos 21,5 s con lectura I²C,
CRC, telemetría y eventos. Es evidencia histórica de ese bloque; no una corrida
completa de control de volumen en 0.12.4.

Las esperas ampliadas de PC y los perfiles de rendimiento no certifican el plazo
oficial de comunicación ni la ejecución física de 10 ms. Para cerrar cobertura,
las corridas pendientes pueden hacerse en el Uno real con el banco equivalente.

## Pendientes prioritarios de firmware e integración

1. **Integración con procesamiento real:** acordar el mismo contrato en ambos
   extremos y registrar telemetría/curvas, alarmas, cambios de parámetros,
   heartbeat, pérdida/recuperación y apagado. Comparar logs del banco y la app.
2. **Arduino Uno físico:** aceptación con el banco original, plazos y carga UART;
   watchdog/bootloader, buzzer y comprobaciones eléctricas básicas. Verificar
   adaptación de niveles Arduino–Raspberry Pi.
3. **Cobertura de calibración final:** comprobar el control con el segundo juego
   recalibrado y preparar la aplicación de las constantes del juego de evaluación.
4. **Entrega reproducible:** compilar ambos perfiles desde un clon limpio, usar
   constantes identificadas, conservar evidencias seleccionadas y aportar al
   informe/matriz RMVS el alcance, decisiones, resultados y limitaciones.

GUI, LTspice, esquemas y lista de materiales se coordinan con sus responsables;
no se consideran terminados por el cierre del firmware.

## Regla de congelamiento

- Se conserva 0.12.4 como candidata única y 0.12.3 como referencia histórica.
- Se agregan cambios de MCU solo ante un incumplimiento reproducible, un requisito
  pendiente o una necesidad acordada de integración. Se registra el motivo y se
  repiten las comprobaciones afectadas.
- Herramientas de diagnóstico/rendimiento de PC son auxiliares. Sus cambios no
  obligan por sí solos a repetir todas las matrices ni a aumentar la funcionalidad.
- El código se guarda en perfil clínico normal: `MODO_INGENIERIA=0`, parámetros
  `400/200/20/150/350/100`. Los preparadores reproducen los perfiles de banco.
  La medida de flash/SRAM anterior corresponde al perfil banco/SDRA, no a una
  nueva compilación de ese perfil clínico.

## Evidencia archivada para Git

En [`docs/evidencias/congelamiento0124`](../evidencias/congelamiento0124):

- Resúmenes completos de las dos matrices y sus manifiestos de fuentes.
- Un ZIP con informes, ciclos y resultados de los 68 casos, y precisión cuando existe.
- Cinco capturas completas originales: sano, SDRA y EPOC de semilla 3;
  `adicional2` y `sano_encadenados` de semilla 4.
- Índice con SHA-256 de las 68 capturas completas y su ubicación local.
- Resúmenes y diagnóstico de las corridas Wokwi incompletas, sin presentarlas como aprobadas.
- Compilación comunicada por el usuario y manifiesto de las fuentes MCU.

Las 68 capturas completas originales permanecen en sus carpetas de `outputs`;
no se eliminan. Esta selección para Git no define por sí sola el paquete final
de evaluación, que debe incluir las evidencias elegidas por el equipo.

Para preparar el commit: restaurar el perfil normal, ejecutar
`calibracion/verificar_congelamiento0124.py`, revisar el diff y crear la etiqueta
`firmware-0.12.4` después del commit. Las rutas locales de Wokwi, los binarios
de compilación y los perfiles temporales no forman parte del congelamiento.
Los pasos de Git están en
[`congelamiento-0124-git.txt`](../firmware/congelamiento-0124-git.txt).
