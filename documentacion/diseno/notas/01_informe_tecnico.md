# Informe técnico: qué tiene que cubrir

Lo armás y lo cerrás en la fase 9 (27 al 30 nov), pero cada fase deja escrita su sección [R]. Este archivo reúne los requisitos generales del informe. Los de cada sección técnica están en el archivo de la fase que la produce.

## Contexto que fija la consigna [C p.5]

- Respirador mecánico **de emergencia**, para **adultos**, en modo **volumen controlado**, fabricable con componentes del país o de proveedores habituales.
- No es un respirador de terapia intensiva completo. Es "un ventilador básico, seguro y confiable, capaz de sostener al paciente hasta que se libere un respirador convencional".
- Esta etapa es de diseño y simulación. Después se construirá y se ensayará con un pulmón de prueba, así que **cada decisión debe pensarse para su implementación real**.
- Es un desarrollo académico y no está destinado al uso en pacientes [C p.11].

## Parámetros que ajusta el operador [C p.5]

Volumen corriente, frecuencia respiratoria, relación I:E, PEEP, límite de presión inspiratoria pico y FiO2.

## Monitoreo y alarmas mínimas [C p.5-6]

El equipo monitorea presión, flujo, volumen y concentración de O2. Las alarmas mínimas son:

| Alarma de la consigna | Código del banco [M §4.7] | Unidad de valor y límite |
|---|---|---|
| Presión alta | `PAW_ALTA` | cmH2O × 10 |
| Presión baja o desconexión | `PAW_BAJA` | cmH2O × 10 |
| PEEP no alcanzada | `PEEP_BAJA` | cmH2O × 10 |
| Apnea | `APNEA` | s × 10 |
| Volumen corriente fuera de rango | `VT_ALTO` / `VT_BAJO` | mL |
| FiO2 alta o baja | `FIO2_ALTA` / `FIO2_BAJA` | % |
| Falla de suministro de gas | `GAS_FALLA` | en el campo valor: 1 = aire, 2 = oxígeno |
| Falla de alimentación eléctrica | `ALIM_FALLA` | — |
| Falla de comunicación | `COM_FALLA` | — |

- **El grupo define y justifica la prioridad de cada alarma** (A alta, M media, B baja) [M §4.7]. Esa justificación va en el informe.
- Las alarmas clínicas suenan en el buzzer del procesamiento con los patrones por prioridad de la **IEC 60601-1-8** [C p.8].
- El buzzer propio del control queda reservado para fallas del sistema (pérdida de comunicación con el procesamiento, watchdog, cualquier evento no esperado) y suena con un **pitido continuo** [C p.8].
- En la interfaz, la franja de alarmas usa **rojo para prioridad alta y amarillo para media** [C p.9].

## Requisitos clínicos del diseño [C p.6]

> "El grupo debe aplicar una estrategia de **ventilación protectora** y justificar cada decisión de diseño en términos clínicos: rangos de volumen corriente según **peso ideal**, PEEP, límites de presión **pico y meseta**, y tiempos inspiratorio y espiratorio adecuados al paciente asignado."

### Pacientes publicados [M §6.1, B escenarios.py]

La presión de red es de 3,5 bar manométricos para los dos gases.

| Escenario | Descripción | Paciente | R [cmH2O/(L/s)] | C [mL/cmH2O] | Peso ideal (fórmula del banco) | τ = R·C (derivado) |
|---|---|---|---|---|---|---|
| `sano` | Adulto sin patología pulmonar, sedado | Hombre, 175 cm | 5 | 50 | **70,6 kg** | 0,25 s |
| `sdra` | SDRA moderado, complacencia baja | Mujer, 165 cm | 10 | 20 | **57,0 kg** | 0,20 s |
| `epoc` | EPOC exacerbado, resistencia alta | Hombre, 170 cm | 25 | 60 | **66,0 kg** | 1,50 s |

- El banco calcula el peso ideal así [B simulacion.py, `Paciente.peso_ideal`]: `base + 0,91·(talla_cm − 152,4)`, con base 50 para hombres y 45,5 para mujeres (fórmula de Devine/ARDSNet), redondeado a 0,1 kg. El informe del banco imprime el peso ideal de cada corrida.
- **(derivado)** Con τ = R·C se justifican los tiempos. La espiración necesita unos 3 a 5 τ para vaciar el pulmón. En EPOC (τ = 1,5 s) eso son 4,5 a 7,5 s, así que la I:E y la frecuencia mandan sobre la auto-PEEP. En SDRA la presión de meseta (≈ Vt/C + PEEP) es la que limita.
- En la evaluación se usan **pacientes no publicados** (otros R, C, talla y sexo) [M §6.5]. El criterio clínico tiene que expresarse como reglas (mL/kg de peso ideal, metas de meseta y driving pressure, I:E según τ) y no como números fijos para estos tres casos.

### Circuito del paciente [C p.6]

- Circuito de **una sola rama** con **válvula espiratoria activa junto al paciente**, comandada por **línea piloto**: cerrada en la inspiración y, en la espiración, con la presión que fija la PEEP.
- **Sensor de flujo y toma de presión en posición proximal**, junto al paciente.
- La consigna describe la inspiración (flujo hacia el paciente, válvula espiratoria cerrada o regulada) y la espiración (la válvula abre o modula y la presión baja hasta la PEEP).

## Arquitectura que el informe debe describir [C p.8-9]

- **Módulo 1, acondicionamiento de señales**: ver [03_fase8_acondicionamiento_ltspice.md](03_fase8_acondicionamiento_ltspice.md).
- **Módulo 2, control (Arduino Uno)**, en tiempo real:
  - control del mezclador (llenado del reservorio y proporción de la mezcla)
  - válvulas on-off y línea piloto
  - **volumen por tiempo de apertura con flujo conocido, verificado y corregido ciclo a ciclo con el sensor de flujo**
  - regulación de la PEEP y límite de presión
  - **alarmas críticas independientes del procesamiento**
  - buzzer propio
- **Módulo 3, procesamiento (Raspberry Pi con pantalla táctil)**: GUI, curvas, valores, alarmas, configuración y log. **Si el procesamiento falla, el control sigue ventilando** (la separación es intencional).
- La GUI tiene una distribución fija [C p.9]:
  - arriba, una franja de alarmas con colores
  - a la izquierda, los valores medidos
  - en el centro, las curvas de presión, flujo y volumen apiladas
  - a la derecha, los comandos (iniciar, detener, silenciar y límites de alarma)
  - abajo, los parámetros ajustables, cada uno con un botón que se toca, se modifica y se confirma
- El firmware tiene **modo clínico y modo ingeniería con un flag**. La lectura de sensores y el accionamiento de válvulas van separados del algoritmo de control, para que pasar a hardware real no requiera tocar el control [C p.10; M §10.1].

## Para cada escenario [C p.11]

> "Para cada escenario, el grupo debe **ajustar la ventilación**, **analizar las curvas y las alarmas explicando su causa**, y **proponer y justificar al menos una modificación del diseño** a partir de sus resultados."

Escenarios exigidos [C p.10-11]:

- **Paciente sano de referencia**: verificación de la entrega de volumen y PEEP.
- **SDRA con complacencia baja**: respuesta del límite de presión y aplicación de ventilación protectora.
- **EPOC o asma grave con resistencia alta**: presión pico elevada, atrapamiento aéreo y auto-PEEP según la I:E.
- **Eventos**: fuga, desconexión, aumento brusco de la resistencia, caída de O2, caída de aire y falla de alimentación.

El detalle de eventos y verificación está en [05_fase9_resultados_rmvs.md](05_fase9_resultados_rmvs.md).

## Alcance y limitaciones [C p.11; M §10.2]

La consigna pide documentar:

- qué cubre la validación en simulación y qué no
- qué supuestos hace el control
- qué falta para un ensayo con pulmón de prueba

Simplificaciones del banco que hay que trasladar al informe [M §10.2]:

- Pulmón de **un solo compartimiento**, **sin esfuerzo inspiratorio** del paciente y sin no linealidades de la mecánica respiratoria. El paciente está sedado [M §3.2].
- Gas **ideal**, a **temperatura constante**, **sin humedad**.
- **Válvulas ideales y sin retardo**, que cambian solo al comienzo de cada tick (resolución de 10 ms).
- **Jeringa virtual ideal**, sin fugas ni errores de volumen.
- **Sensores que no envejecen** durante una prueba.
- Mezcla perfecta en el reservorio [M §3.1].
- El manual advierte que un firmware que funciona en el banco es "un buen punto de partida, pero no garantiza su comportamiento en el prototipo real" [M §10.2].
- La resolución de 10 ms de los actuadores obliga a **evaluar su efecto sobre la exactitud del volumen** [M §3.4]. **(derivado)** A 60 L/min, un tick son 10 mL.

## Previsión para inteligencia artificial [C p.11]

Hay que cubrir cuatro puntos:

- El procesamiento debe **registrar las curvas de presión, flujo y volumen en un formato estructurado y con una frecuencia de muestreo definida**.
- Debe prever un **punto de conexión (API)** para un módulo de análisis externo.
- El grupo debe **proponer y describir funciones** y justificar cómo las soporta la arquitectura. La consigna da como ejemplos la detección de asincronías, la estimación continua de complacencia y resistencia, la detección de auto-PEEP y la sugerencia de ajustes de ventilación protectora.
- **Regla de seguridad**: estas funciones **solo pueden sugerir**. Nunca comandan el módulo de control, y el operador siempre confirma cualquier cambio.

## Verificación contra RMVS001 [C p.11]

El grupo debe **buscar** la especificación RMVS001 de la MHRA, identificar los requisitos que se pueden verificar en simulación y entregar una **matriz de cumplimiento con su justificación**. Ver [05_fase9_resultados_rmvs.md](05_fase9_resultados_rmvs.md).

## Uso de IA [C p.1, p.2, p.12]

- Se permite y se alienta. El grupo es responsable de comprender, verificar y defender cada decisión.
- Hay que **citar la fuente y la forma de uso** cada vez que se usa IA para generar contenido.
- Hay que verificar lo generado y conocer los riesgos: alucinaciones, privacidad, propiedad intelectual, sesgos y contenido falso.
- Conviene incluir en el informe una sección o anexo de "Uso de herramientas de IA" que diga qué herramienta se usó, para qué y cómo se verificó.

## Estructura del informe según el roadmap [R fase 9]

El roadmap fija este orden. Entre paréntesis va qué fase produce cada sección y quién la escribe.

1. Requisitos clínicos (fase 1, vos)
2. Diseño neumático (fases 1 y 8, vos)
3. Sensores y acondicionamiento (fase 8, vos)
4. Firmware (fases 2 y 4, carril firmware)
5. Alarmas (fase 5, carril firmware): la tabla con condición, umbral, persistencia, resolución, prioridad y respuesta "va tal cual al informe" [R]
6. Protocolo (fase 6, carril procesamiento)
7. Módulo de procesamiento (fase 6, carril procesamiento)
8. Calibraciones (fase 3, carril firmware)
9. Resultados (fase 9, vos), incluida la integración de la fase 7
10. RMVS001 (fase 9, vos)
11. Alcance (fase 9, vos)
12. IA futura (fase 9, vos)
13. Materiales (fase 8, vos)
14. Uso de herramientas de IA (fase 9, vos, a partir del registro de todos)

Antes de cerrar hay que pasar dos controles [R]:

- **Lectura cruzada**: cada integrante lee las secciones que no escribió y marca lo que no podría defender.
- **Trazabilidad**: cada afirmación numérica del informe apunta a un archivo de `resultados/`, y los tres pueden explicar cualquier sección.
