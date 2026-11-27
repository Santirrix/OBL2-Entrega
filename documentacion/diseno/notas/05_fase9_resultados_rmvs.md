# Fase 9 — Resultados, RMVS001 e informe (27 al 30 nov)

**Objetivo [R]:** congelar el firmware, generar los resultados definitivos y cerrar el informe técnico.

**Listo cuando [R]:** cada afirmación numérica del informe apunta a un archivo de `resultados/` y los tres integrantes pueden explicar cualquier sección.

## Corridas finales [R]

- **Congelar el firmware** con una etiqueta de versión, que es el campo `fw` de la trama H, y no tocarlo salvo errores.
- Correr los **tres escenarios sin eventos y con cada evento**, de 300 s, con `--semilla` registrada.
- Guardar los cuatro archivos de `salida/` de cada corrida en `resultados/`, **junto con el comando usado**.
- Los archivos que genera cada corrida [M §8]:
  - `banco_*.jsonl`: todo lo que pasó en la corrida (valores reales, lecturas, actuadores, tramas, eventos y errores).
  - `muestras_*.csv`: una fila por tick. Columnas: tick, t, paw, palv, v_pulmon, q_sensor, q_paciente, q_insp, q_esp, q_fuga, p_res, x_res, x_linea, p_piloto, etc. [B nucleo.py]
  - `ciclos_*.csv`: un ciclo por fila, con lo real contra lo informado por el firmware.
  - `informe_*.txt`: la verificación automática.
- El informe automático "no asigna una nota: es la base objetiva del análisis que el grupo hace en su informe técnico" [M §8].

Comandos de referencia, que se corren desde `banco_pruebas_estudiantes/banco_pruebas/`:

```
python banco.py --puerto COMx --equipo equipo.json --escenario sano --sensores lote01 --semilla 1
python banco.py --puerto COMx --equipo equipo.json --escenario sdra --evento desconexion@60 --evento fin_evento@90 --semilla 1
```

Cada corrida de evento lleva su `fin_evento` 30 s después [R fase 5]. Para COM_FALLA sin el procesamiento conectado se usa `--sin-procesamiento`.

**Corridas de robustez** (agregado el 20/11, RF-27). La evaluación usa otro juego de sensores, pacientes no publicados y otros tiempos de evento [M §6.5]. Antes de congelar el firmware, conviene correr también:

```
python banco.py --puerto COMx --equipo equipo.json --modo jeringa --sensores lote02
python banco.py --puerto COMx --equipo equipo.json --modo calibracion_o2 --sensores lote02
python banco.py --puerto COMx --equipo equipo.json --escenario sdra --sensores lote02 --semilla 2
python banco.py --puerto COMx --equipo equipo.json --escenarios ../../Diseño/escenarios_variantes.json --escenario var_epoc_grave --sensores lote02 --semilla 3
python banco.py --puerto COMx --equipo equipo.json --escenarios ../../Diseño/escenarios_variantes.json --escenario var_red_baja --sensores lote02 --semilla 4
python banco.py --puerto COMx --equipo equipo.json --escenario sano --sensores lote01 --sin-procesamiento --semilla 5
```

- **Segundo juego (`lote02`, o cualquier otro nombre):** las constantes de calibración valen solo para el nombre del juego [M §6.4]. Hay que recalibrar con la jeringa y la celda **con ese nombre** antes de las corridas, igual que con el juego de la evaluación.
- **`Diseño/escenarios_variantes.json`:** cuatro pacientes inventados (SDRA grave R 12 / C 15, EPOC R 35 / C 70, C 35 con fuga a los 120 s, red de aire en 2,0 bar con desconexión a los 90 s), en el formato de `escenarios.cargar_externos`; se cargó sin errores con el banco. No son los de la evaluación: sirven para mostrar que nada está ajustado a sano, sdra y epoc.
- **`--sin-procesamiento`:** cuando la RPi no está conectada; el banco deja de contar COM_FALLA como no explicada.
- Los eventos de las corridas finales, en tiempos distintos de los de prueba (por ejemplo, desconexión en 73 s y no siempre en 60).

## Escenarios que exige la consigna y qué mostrar en cada uno [C p.10-11; R]

| Escenario | Foco | Qué tiene que mostrar el análisis |
|---|---|---|
| **sano** | Entrega de volumen y PEEP | Error de Vt, PEEP real contra ajustada |
| **sdra** | Respuesta del límite de presión y ventilación protectora | Pico contra Plím, meseta, Vt por kg de peso ideal |
| **epoc** | Pico elevado, atrapamiento aéreo y auto-PEEP según I:E | Auto-PEEP medida y su relación con la I:E elegida |
| Eventos | Fuga, desconexión, aumento brusco de R, caída de O2, caída de aire y falla de alimentación | Curvas alrededor del evento, alarma y su demora, resolución |

En **cada** escenario hay que hacer tres cosas [C p.11]:

1. **ajustar la ventilación**, explicando qué se eligió y por qué
2. **analizar curvas y alarmas explicando su causa**
3. **proponer y justificar al menos una modificación del diseño** a partir de los resultados

### Eventos y alarmas esperadas [M §6.2; B escenarios.py]

| Evento (sintaxis) | Efecto en la simulación | Parámetro por defecto | Alarma esperada |
|---|---|---|---|
| `fuga[:R]` | Conductancia a ambiente entre el sensor y el paciente | R = 80 cmH2O/(L/s), unos 15 L/min a 20 cmH2O | `PAW_BAJA` o `VT_BAJO` (`PEEP_BAJA` y `APNEA` no pueden activarse acá: el banco las contaría como no explicadas, D-067) |
| `desconexion` | El circuito se abre en la pieza en Y. El pulmón se vacía al ambiente | — | `PAW_BAJA` |
| `aumento_r[:factor]` | R × factor | × 3 | `PAW_ALTA` |
| `caida_o2[:bar]` | La red de O2 cae al valor indicado | 0 bar | `GAS_FALLA` y `FIO2_BAJA` |
| `caida_aire[:bar]` | La red de aire cae al valor indicado | 0 bar | `GAS_FALLA` |
| `falla_alimentacion` | El bit 0 de `din` pasa a 0 | — | `ALIM_FALLA` |
| `fin_evento` | Revierte el último evento | — | Resolución de la alarma |

## Lo que mide el informe automático [M §8; B informe.py]

Estos umbrales conviene conocerlos para interpretar los resultados.

- **Ciclo**: empieza cuando V_INSP abre tras estar cerrada **≥ 30 ticks (300 ms)**. Se **descartan los primeros 5 ciclos** (llenado del reservorio).
- **Segmentos**: los ciclos se separan en tramos por cada evento.
- **Por tramo**:
  - Vt real (máximo del volumen pulmonar menos el inicial) contra `vt_ml`, con error medio y máximo en %
  - presión pico real (media y máxima) contra `plim`
  - presión alveolar máxima, usada como meseta
  - PEEP real (Paw al final del ciclo) y auto-PEEP (Palv − Paw al final)
  - FiO2 real (media de `x_linea` en la inspiración)
  - `vte_ml` del firmware contra el Vt real, solo en ciclos con más de 50 mL
- **La trama R se asocia al ciclo** si su tick cae entre el inicio y hasta 30 ticks después del final.
- **FiO2 estable**: la fracción del reservorio queda dentro de **±3 %** (absoluto) del ajuste durante 30 s. Se informa el tiempo hasta lograrlo.
- **Consumo** medio de aire y O2 en L/min.
- **Alarmas**:
  - la esperada tiene que activarse dentro de **60 s** del evento y resolverse dentro de **60 s** de `fin_evento`
  - las activaciones fuera de la ventana de un evento se listan como "sin un evento que las explique"
  - COM_FALLA no se lista si se corrió con `--sin-procesamiento`
- **Comunicación**:
  - plazos vencidos ≤ **5 %**
  - tramas inválidas
  - tramas A atrasadas
  - reinicios del firmware
  - telemetría T ≥ **24/s**
  - cantidad de R, L y E
  - activaciones del buzzer

## Gráficas y tablas [R]

- **Gráficas** desde `muestras_*.csv`: presión, flujo y volumen de cada escenario, y el detalle de cada evento con el instante de la alarma marcado.
- **Tablas** desde `ciclos_*.csv` y del informe automático:
  - error de volumen, pico, meseta, PEEP, auto-PEEP
  - FiO2 y su tiempo de estabilización
  - consumo de aire y O2
  - demora de cada alarma
  - calidad de la comunicación
- **Efecto de la resolución de 10 ms** sobre el volumen entregado, con números medidos. Lo pide el manual [M §3.4].
- **Integración** (fase 7): incluir los archivos de `resultados/integracion/` (log del banco, log del procesamiento y salida de `comparar_logs.py`). Qué verifica esa herramienta está en [06_interfaces_otros_carriles.md](06_interfaces_otros_carriles.md).

## Matriz de cumplimiento RMVS001 [C p.11; R]

- La consigna dice: "El grupo debe **buscarla**, identificar los requisitos que se pueden **verificar en simulación** y entregar una **matriz de cumplimiento con su justificación**."
- El roadmap pide conseguir la **especificación vigente** de la MHRA y armar una tabla con estas columnas:

| Requisito (n.º y texto) | ¿Aplica? | ¿Verificable en simulación? | Evidencia (archivo o figura) | Estado | Justificación |
|---|---|---|---|---|---|

- Los rangos de la fase 1 y las metas numéricas de la fase 4 salen de RMVS001. Por eso conviene conseguirla **ya**, al inicio de la fase 1.
- Versión a citar: **RMVS001 v4.0, del 10/04/2020** (`Diseño/RMVS001_v4.pdf`).
- Los requisitos clasificados, los criterios de aceptación del Apéndice B y el esqueleto de la matriz están en [07_rmvs001.md](07_rmvs001.md).

## Alcance, limitaciones e IA

Las listas completas están en [01_informe_tecnico.md](01_informe_tecnico.md), secciones "Alcance y limitaciones" y "Previsión para inteligencia artificial".
