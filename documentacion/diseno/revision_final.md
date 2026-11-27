# Revisión final del Obligatorio 2, Opción A (respirador de emergencia)

*Revisión del 20/11/2026, hecha con Claude Code (modelo Claude Opus 5.5). Solo revisa: el único archivo que se escribió en el proyecto es este. Los comandos que escriben archivos (`verificar_esquema.py`, LTspice) se corrieron sobre copias en el scratchpad de la sesión. Correr `verificacion_banco.py` deja `__pycache__` en `banco_pruebas/banco_lib/`, que el `.gitignore` excluye; el código del banco no se tocó (fechas del 13/11 sin cambios).*

**Alcance.** Se revisaron:

- la consigna (pp. 1–4 y 5–12), RMVS001 v4.0 completo (25 pp.) y el manual del banco RE-MDB-001 v1.1 completo (16 pp.);
- `Diseño/`: `fase1_diseno.md`, `fase8_diseno.md`, `fase8_esquema_electrico.md`, `fase8_esquema_neumatico.md`, `registro_decisiones_ia.md` (D-001 a D-066, IA-001 a IA-021), `revision_fase1.md`, `revision_fase8.md` (secciones 1 a 7), `dimensionado.py`, `verificacion_banco.py`, `neumatica_calculos.py`, `simulaciones_esquema/`, `kicad_scripts/verificar_*.py`, `Fase1_para_carril_*.pdf`, y 24 hojas de `datasheets/`;
- `notas_diseno_documentacion/` 00, 01, 04, 05, 06 y 07;
- `OBL2 - Entrega/`: `equipo.json`, `calibracion/`, `informe/` (los dos esquemas en KiCad, PDF y SVG), `ltspice/` (6 `.asc` y gráficas), `firmware/`, `procesamiento/`, `resultados/`;
- las tres copias de `equipo.json` y las dos copias del banco.

**Método.**

- **Autoridad:** consigna > RMVS001 v4.0 > manual del banco. Después, hojas de datos y el registro.
- **Textos de PDF** extraídos con pymupdf; las tablas que se desordenan (catálogo SMC, IRLZ44N, MD3100) se leyeron como imagen de página.
- **Números:** se corrieron todos los scripts y simulaciones citados y se compararon con los documentos (sección 5).
- **Conexiones** de los esquemas: netlist de kicad-cli contra `conexiones_previstas.json`. **Dibujo:** pasada visual de los PDF exportados (sección 4, RF-15 a RF-18).

**Abreviaturas.** C = consigna (página del PDF); M = manual del banco; S = RMVS001 v4.0 (página del PDF); F1 = `fase1_diseno.md`; D8 = `fase8_diseno.md`; E = `fase8_esquema_electrico.md`; N = `fase8_esquema_neumatico.md`; Reg = `registro_decisiones_ia.md`; N06/N07 = notas 06 y 07; PDF-FW = `Fase1_para_carril_firmware.pdf` (17/11).

---

## 1. Resumen

- **Lo que está listo en este carril, y verificado:** `equipo.json` (idéntico en las tres copias), el dimensionado de la fase 1, el acondicionamiento con LTspice, el esquema eléctrico (ERC 0/0, netlist idéntico al previsto) y el esquema neumático (24 redes idénticas a las previstas). **Todas las cifras de los scripts y de las simulaciones se reproducen**: grilla de 378 corridas, 195 corridas con eventos y 60 condiciones de App. B, todas OK. Los 12 `.log` de LTspice son idénticos a los entregados o coinciden con D8.
- **Lo que no existe y es bloqueante para entregar:** `firmware/`, `procesamiento/` y `resultados/` están vacíos. No hay firmware ni log del banco, ni app ni log de integración, ni especificación del protocolo, ni procedimientos de calibración: `calibracion/` solo tiene los dos scripts de dimensionado. Tampoco está el informe técnico, ni la matriz RMVS final, ni la lista de materiales unificada, ni la declaración de IA (fase 9 de este carril, del 27 al 30/11).
- **Hallazgos: 4 bloqueantes, 10 importantes y 16 menores.**
- **Lo más urgente que depende de este carril:**
  - el traspaso al firmware está desactualizado (dice "alivio en 0,85") y le faltan D-060 a D-065 (RF-05);
  - nada evita alarmas que el banco va a contar como no explicadas (PEEP_BAJA en desconexión o fuga, RF-06);
  - no hay un diseño para cumplir la alarma de desconexión en ≤ 3 s con f de 6 rpm (RF-07).
- **RMVS.** El borrador de N07 da por cumplido Vent 3d. Con la válvula real, una falla simple de V_INSP llega a 82,3 cmH2O y solo la contiene el firmware (RF-08). La tolerancia de App. B se usa mal como exactitud de entrega del Vt (RF-09). La prueba de aspiración cerrada no está analizada (RF-10).
- **Defensa.** Ninguna de las 66 decisiones tiene revisor, y todo el registro de IA es de un solo integrante (RF-12).

---

## 2. Matriz consigna → evidencia

Estados: **Cumple**, **Parcial**, **No**, **Falta el entregable**. Página = página del PDF de la consigna.

### 2.1 Este carril (diseño y documentación: fases 1, 8 y 9)

| Requisito | C | Evidencia | Estado | Hallazgo |
|---|---|---|---|---|
| Operador ajusta Vt, f, I:E, PEEP, Plím y FiO2 (rangos, pasos, valores por defecto) | p. 5 | F1 1.1; D-002 a D-007, D-024; PDF-FW §2 | Cumple (diseño); la implementación es del firmware y la GUI | — |
| Estrategia protectora justificada clínicamente (Vt por peso ideal, PEEP, pico y meseta, Ti/Te) | p. 6 | F1 1.2 (reglas A–D, ARDSNet, Fan 2017, Qadir 2024); D-009, D-013 | Cumple en reglas; falta aplicarlas por escenario (fase 9) | RF-04 |
| Circuito de una rama, válvula espiratoria activa junto al paciente, línea piloto; flujo y presión proximales | p. 6 | N 2.3–2.4; esquema neumático (V1, FS1, U302); D-044, D-058 | Cumple | — |
| Cada línea: reductor → restricción fija → válvula on-off, al reservorio rígido con transductor | p. 7 | N 2.1; esquema: PR → CV → PG → OR → Y → T1 (U303); D-059 mantiene el orden | Cumple | — |
| Oído de garrafa; diámetro según presión, flujo y régimen | p. 7 | F1 2.2 (estrangulado, 1,70 mm, 75,0/71,4 L/min); D-016, D-019; `dimensionado.py` | Cumple | — |
| Reservorio rígido, metálico, apto para O2 y para la presión, con alivio; ≥ 1 L sugerido | p. 7 | T1 inox. 1 L (D-008), RV1 0,865 bar ±5 % (D-063), prueba de 1,6 bar (D-066) | Cumple | — |
| Celda galvánica con plug de audio y su acondicionamiento | p. 7 | D-033 a D-037; D8 2; J301 3,5 mm; LTspice | Cumple | — |
| Componentes en plaza; mínimo: reductores, coalescentes, trampas y transductores; antirretorno y materiales para O2 sugeridos | pp. 7–8 | N 2.1 y 8; E 12; D-054, D-055 | Cumple; materiales para O2 **Parcial** | RF-11, RF-24 |
| Lista de materiales con proveedor, precio, plazo y alternativa de cada crítico | p. 8 | E 12.1–12.5 y N 8.1–8.4 (plazos **supuestos**; muchos "A cotizar") | **Parcial**: hecha en dos documentos, sin unir ni pasar a PDF | RF-04 |
| Módulo 1: acondicionamiento justificado por rango, resolución y ruido; LTspice solo de lo agregado | p. 8 | D8 1 (tabla por señal), 2.7, 3.4; 6 `.asc` y 7 gráficas | Cumple; las simulaciones del piloto y del conversor están en `Diseño/`, no en la entrega | RF-26 |
| Buzzer propio del control, pitido continuo ante falla (hardware) | p. 8 | BZ201 con pull-up (D-047), continuo tras watchdog (D-062) | Cumple en el hardware; lo implementa el firmware | RF-05 |
| Alarmas clínicas en el procesamiento con IEC 60601-1-8 (hardware) | p. 8 | GPIO18 → AO3400A → parlante (D-049) | Cumple en el hardware; nivel no verificado | RF-25 |
| UART por software y adaptación de niveles | p. 9 | D8/D9 AltSoftSerial (D-061), BSS138 simulado (E 7.3) | Cumple en el hardware; la velocidad no está definida | RF-13, RF-15 |
| Previsión de la señal de red y del reservorio para el banco | p. 10 | AC OK → D2 (D-045); MPX5100DP | Cumple | — |
| Escenarios: ajustar, analizar curvas y alarmas, ≥ 1 modificación de diseño por escenario | pp. 10–11 | N05 (plan) | **Falta el entregable** (fase 9; depende del firmware) | RF-01, RF-04 |
| Alcance y limitaciones | p. 11 | F1 3, D8 8, E 11, N 7 (borradores) | Parcial: falta la sección unificada del informe | RF-04 |
| Previsión para IA (registro estructurado, API, funciones, solo sugiere) | p. 11 | N01, N06 | **Falta el entregable** (fase 9 y procesamiento) | RF-02, RF-04 |
| Verificación RMVS001: buscarla, identificar lo verificable y matriz justificada | p. 11 | RMVS v4.0 en `Diseño/`; N07 (borrador con un esqueleto de 3 filas) | **Falta el entregable**; base en la sección 3 de esta revisión | RF-04, RF-23 |
| Entregable: informe técnico | p. 11 | F1, D8, E y N como borradores `.md` | **Falta el entregable** | RF-04 |
| Entregable: esquema neumático | p. 11 | `informe/esquema_neumatico/` (KiCad, PDF, SVG; ISO 1219-1, que pide el roadmap y no la consigna) | Cumple | RF-17, RF-18 |
| Entregable: simulación LTspice del acondicionamiento | p. 11 | `OBL2 - Entrega/ltspice/` | Cumple (se reproduce) | — |
| Entregable: lista de materiales | p. 12 | Ver arriba | Parcial | RF-04 |
| Entregable: resultados con el paciente virtual y matriz RMVS | p. 12 | — | **Falta el entregable** | RF-01, RF-04 |
| Uso de IA citado (fuente y forma de uso) y verificado | p. 1, p. 12 | Reg parte 2 (IA-001 a IA-021); cada D-xxx con IA tiene su IA-xxx | Parcial: falta la declaración del informe y el registro de los otros integrantes | RF-12, RF-21 |
| Entrega: un solo zip/rar ≤ 40 MB, textos en PDF | p. 4 | `OBL2 - Entrega/` pesa 18 MB, con material que no es entregable | Parcial | RF-26 |

### 2.2 Otros carriles (firmware: fases 2 a 5; procesamiento: fases 6 y 7)

| Requisito | C | Evidencia | Estado | Depende de |
|---|---|---|---|---|
| Firmware del control y log de eventos del banco | p. 11 | `OBL2 - Entrega/firmware/` vacío (solo `.gitkeep`); `resultados/` vacío. La única corrida en `salida/` es del ejemplo (GRUPO0, 30 s, sin ciclos) | **Falta el entregable** | Firmware |
| Modo clínico e ingeniería con un solo flag; sensores y actuadores separados del control | p. 10 | Requisito pasado en PDF-FW y en D8 5 | Falta el entregable | Firmware |
| Control del mezclador con lazo cerrado de la celda; volumen por tiempo con corrección ciclo a ciclo; PEEP; límite de presión; alarmas críticas independientes | p. 8 | Requisitos en F1 2.3 y PDF-FW §5–6 (D-013, D-018, D-022, D-025 a D-029). Verificados solo con el controlador mínimo de `verificacion_banco.py`, que no es el firmware | Falta el entregable | Firmware |
| Buzzer continuo ante pérdida de comunicación, watchdog o evento inesperado | p. 8 | D-047 y D-062 (hardware); D-062 no se le pasó al carril | Falta el entregable | Firmware (RF-05) |
| Si falla el procesamiento, el control sigue ventilando y alarma (heartbeat) | pp. 8, 10 | Alimentación aislada de la RPi (D-046) | Hardware: cumple; software: falta | Firmware y procesamiento |
| Procedimiento de calibración del sensor de flujo (jeringa de 1 L: cero, curva, volumen integrado, criterio) | p. 7, p. 12 | `calibracion/` solo tiene `dimensionado.py` y `verificacion_banco.py` | **Falta el entregable** | Firmware, fase 3 (RF-03) |
| Procedimiento de calibración de la celda con criterio | p. 7, p. 12 | Cuentas esperadas en PDF-FW §8 | **Falta el entregable** | Firmware, fase 3 |
| Procedimiento del caudal de cada línea por velocidad de llenado | p. 7, p. 12 | Método análogo en N 5.3 (con corrección de temperatura); el controlador mínimo calibra 12,06/12,67 mbar/tick | **Falta el entregable** | Firmware, fase 3 |
| App de procesamiento: GUI con la distribución fija, alarmas IEC 60601-1-8, log JSONL | pp. 8–9 | `procesamiento/` vacío | **Falta el entregable** | Procesamiento |
| Log de la prueba de integración (`comparar_logs.py`) | p. 11 | No hay `resultados/integracion/` | **Falta el entregable** | Procesamiento y firmware |
| Especificación del protocolo (encabezado, tipo, datos, checksum; configuración, telemetría, alarmas; confirmación; heartbeat; tick) | pp. 9–10, p. 12 | No existe | **Falta el entregable** | Procesamiento (RF-13) |
| Previsión para IA en la app (curvas con frecuencia definida, API) | p. 11 | No existe | Falta el entregable | Procesamiento |

---

## 3. Matriz RMVS001 v4.0

Estados: **Cumple** (verificado en simulación), **Cumple por diseño** (resuelto en el diseño, sin verificación que corresponda o pendiente del firmware), **Parcial**, **No** (incumplimiento declarado), **No aplica**, **No verificable en simulación**. "Contr. mín." = verificado con el controlador mínimo de `verificacion_banco.py`, no con el firmware. La última columna compara con N07.

### 3.1 Ventilación (S pp. 5–6)

| Ref. | Requisito | Nivel | Evidencia | Estado | Diferencia con N07 |
|---|---|---|---|---|---|
| Vent 1a, 1b, 1d | CMV; como mínimo VCV, con control de límite de presión | Must | F1 1.1; D-003, D-026 | Cumple por diseño | Igual |
| Vent 1c | PRVC/PCV | — | El diseño es VCV | No aplica | N07 pide justificar por qué no PRVC: no está escrito |
| Vent 1e | Modo espontáneo con soporte de presión | Should | El banco no modela esfuerzo [M §10.2] | No (justificado) | Igual |
| Vent 2 | Failsafe a mandatorio si hay modo espontáneo | Must | Sin modo espontáneo | No aplica | No figura en N07 |
| Vent 3a | Meseta limitada a 35 por defecto; hasta 70 con decisión positiva | Must | D-003, D-006 (el 35 se aplica al pico, más conservador), D-026; la confirmación es de la GUI | Cumple por diseño (falta la GUI) | Igual |
| Vent 3b | Pico ≤ meseta + 2 | Should | F1 3 (no se cumple con flujo constante) | No (justificado) | Igual |
| Vent 3c | Plím ajustable de 15 a 40, pasos ≤ 5 | Must | 15–70, paso 1 | Cumple por diseño | Igual |
| Vent 3d | Válvula mecánica que abra a 80 cmH2O | Must | RV2 Circle Seal D500-2M, 76 ±5 % = 72,2–79,8 (catálogo p. 3; D-064). Con V_INSP trabada, la válvula real deja pasar 7 L/min y Paw llega a **82,3** (`neumatica_calculos.py` C); solo D-065 (firmware) la baja a 8,6 | **Cumple en la apertura; Parcial como failsafe** | **N07:180 dice "Cumple por diseño"** sin la salvedad (RF-08) |
| Vent 4a | PEEP de 5 a 20 en pasos de 5 | Must | 5–20, paso 1; piloto de 0,29 cmH2O por cuenta | Cumple por diseño | Igual |
| Vent 4b | PEEP mantenida en la espiración | Must | Piloto con rampa (D-025); contr. mín.: auto-PEEP ≤ 2,16 | Cumple por diseño (contr. mín.) | Igual |
| Vent 5a | I:E 1:2 por defecto | Must | D-006 | Cumple por diseño | Igual |
| Vent 5b | I:E de 1:1 a 1:3 | Could | D-004 | Cumple por diseño | Igual |
| Vent 6a | f de 10 a 30 en pasos de 2 | Must | 6–30, paso 1 (D-007) | Cumple por diseño | Igual |
| Vent 7a | Ajuste de 400 mL ± 10 mL | Must | Contr. mín.: ~91 % de los ciclos dentro de ±10 mL, peor 17,2 mL (F1 2.4) | **Parcial**: falta el firmware | N07 no le pone estado (RF-09) |
| Vent 7b, 7c | 350/450; 250–600 en pasos de 50 | Should / Could | 100–600, paso 10 | Cumple por diseño | Igual |
| Vent 7d | Hasta 800 mL | Could | F1 1.1 (no se adopta) | No (justificado) | Igual |

### 3.2 Gas y electricidad (S pp. 6–7)

| Ref. | Requisito | Nivel | Evidencia | Estado | Diferencia con N07 |
|---|---|---|---|---|---|
| Gas 1a | Mangueras y conectores ISO 5359 / BS 2050 | Must | Manguera de soldadura ISO 3821 (D-055); N 7 lo declara | No (declarado; alternativa ISO 5359 en N 8.1) | N07 dice "adaptar": falta el estado |
| Gas 1b, 1e | Sondas BS 5682 o NIST; red de O2 de 3,7–4,5 bar | Must | Toma según el hospital (**supuesto**, N 2.1); reguladores en 2,5 bar < red | Parcial / adaptado a Uruguay | Igual |
| Gas 1c | Reservorio para picos de hasta 100 L/min | Should | 1 L; pico de 97,1 L/min; contr. mín.: 96,9 L/min | Cumple (contr. mín.) | Igual |
| Gas 1d | Consumo medio de O2 ≤ 6 L/min | Must | ~9 L/min con los valores por defecto (F1 3; D-031) | **No** (declarado, con mitigación) | **N07:57 dice "Verificable"** sin estado (RF-23) |
| Gas 1f, 1g | AGSS; concentrador | Must si aplica / Could | — | No aplica | No figura en N07 |
| Elec 2a | Enchufe británico de 240 V | Must | IEC C14, 230 V | No aplica (adaptado) | Igual |
| Elec 2b | PAT según IEC 60601 / 62353 | Must | E 11 | No verificable en simulación | Igual |
| Elec 2c | Batería ≥ 20 min | Must | RT1290: 104 min con la carga media degradada; 59 min en la cota alta (E 4.3; revisión de la fase 8) | Cumple por diseño | Igual |
| Elec 2d | Baterías intercambiables en caliente | Could | — | No | Igual |
| Elec 2e | Sin emisiones de RF/EM dañinas | Must | E 11 | No verificable en simulación | Igual |
| Gas 3a | El usuario controla la FiO2 | Must | Mezclador por tiempos con lazo de celda (firmware) | Cumple por diseño (falta el firmware) | Igual |
| Gas 3b, 3c | 50–60 % y 90–100 %; 30–100 % en pasos de 10 | Must / Should | 21–100 %, paso 1 | Cumple por diseño | Igual |
| Gas 3d | Conectores macho de 22 mm metálicos en salida y entrada, separados ≥ 10 cm | Must | Salida metálica de 22 mm (N 2.3); una sola rama: no hay puerto de retorno | Parcial (adaptado a una rama; justificar) | N07 lo deja "a justificar" |
| Gas 4 | Camino del gas con seguridad biológica y de O2 a baja presión | Must | N 3–4, PL-O2-01; VX214 sin O2 en su hoja (**supuesto**); MD3100 con aluminio y buna-N mojados y alimentado con O2 en falla de aire; V2 con NBR | **Parcial** | N07 Parcial solo por la VX214; faltan el MD3100 y V2 (RF-11) |

### 3.3 Control de infecciones, monitoreo y alarmas, seguridad biológica (S pp. 7–9)

| Ref. | Requisito | Nivel | Evidencia | Estado | Diferencia con N07 |
|---|---|---|---|---|---|
| Infec. 1 | Partes en contacto con el aliento descartables o reutilizables | Must | Circuito y sensor descartables (D-058) | Cumple por diseño | No figura en N07 |
| Infec. 2, 3 | Carcasa impermeable; superficies limpiables | Must | Gabinete no diseñado | No verificable / fuera de alcance | N07 los junta como App. A |
| Infec. 4 | HMEF entre máquina y paciente | — | F5 (N 2.3; R8-20) | Cumple por diseño | Igual |
| Infec. 5 | Humidificador | Could | Gas seco (N 7) | No | No figura |
| Mon 1a | Alarma por falla de gas o de electricidad | Must | GAS_FALLA (D-028; contr. mín.: 90/90 en 0,2–10,5 s); ALIM_FALLA por D2 | Cumple por diseño (gas con contr. mín.; falta el firmware) | Igual |
| Mon 1b | Alarma con la máquina apagada en ventilación mandatoria | Must | Apagado suave D-060 (simulado en LTspice); sin alarma con pérdida total de energía (E 11) | Cumple por diseño (depende del firmware) | Igual |
| Mon 1c | Presión inspiratoria excedida | Must | PAW_ALTA (D-029); contr. mín.: Paw ≤ 70,3 con aumento de R | Cumple por diseño | Igual |
| Mon 1d | Presión inspiratoria y PEEP no alcanzadas (desconexión) | Must | PAW_BAJA; sin diseño de detección en la espiración | Cumple por diseño en el código; **falta el requisito de demora** | **N07:81 asigna PEEP_BAJA a la desconexión: el banco la cuenta como no explicada** (RF-06) |
| Mon 1e | Vt no alcanzado o excedido | Must | VT_BAJO/VT_ALTO (firmware) | Falta el firmware | Igual |
| Mon 2a, 2b | Mostrar ajustes y presión actual | Must | GUI (procesamiento) | **Falta el entregable** | Igual |
| Mon 2c | Mostrar Vt logrado, f, PEEP y FiO2 | Should | Trama R y GUI | Falta el entregable | Igual |
| Mon 2d | Confirmación de respiración en soporte | Must si aplica | Sin modo espontáneo | No aplica | No figura |
| Mon 2e | CO2 | Could | — | No | Igual |
| Biol. 1D | Sin PVC en el camino del gas del paciente | Must | Tubos de PVC del sensor Hamilton (de medición, declarados en N 7); material de los tubos del circuito sin confirmar | Parcial | N07 lo trae junto con Biol. 1 |
| Biol. 1A–C, 1E, 2, 3 | Materiales puros, proceso, mitigación | Must / Should | ISO 18562 no evaluada (N 7) | No verificable / fuera de alcance | Igual |
| Software (App. C) | Desarrollo planificado, riesgos (14971), V&V (62304), artefactos | Must | Arquitectura separada y verificación con el banco; sin sistema de calidad | Parcial / fuera de alcance | Igual (N07 5) |

### 3.4 Varios y ensayos (S pp. 9–11)

| Ref. | Requisito | Nivel | Estado | Diferencia con N07 |
|---|---|---|---|---|
| Misc. 1, 2 | 14 días continuos; durabilidad especificada | Must / Should | No verificable en simulación | Igual |
| Misc. 3–5 | De piso; montable; robusto | Could / Should | No verificable | Igual |
| Misc. 6 | Intuitivo, ≤ 30 min de capacitación, instrucciones de uso, etiquetado | Must | No (no hay instrucciones de uso ni etiquetas especificadas) | Igual |
| Misc. 7 | Diseño transparente | Must | Parcial (documentación y registro) | Igual |
| Misc. 8 | No voluminoso | Must | No verificable | No figura |
| Misc. 9 | Cadena de suministro local ("en plaza") | Must | Parcial: importados MD3100, RV1, RV2, celda VOX, filtros Parker, SDP810 | Igual |
| Testing 1–5 | Seguridad esencial; sin CE; etiqueta; usabilidad (ISO 62366) | Must / Should | No / fuera de alcance | Igual |

### 3.5 Apéndice B (S pp. 14–24)

| Ítem | Requisito | Evidencia | Estado | Diferencia con N07 |
|---|---|---|---|---|
| General | IP22; limpieza; alarma de red; 20 min de batería; descartables rotulados; ISO 18562; resistencia mecánica; escape de 30 mm | ALIM_FALLA y batería sí; el resto no está diseñado | Parcial / no verificable | Igual |
| Labelling | Etiquetas ISO 7010, "Restricted device…", "Manual Back Up…", valores por defecto marcados | Valores por defecto alineados (D-006); etiquetas no especificadas | No (falta especificarlas) | Igual |
| Gas a presión | O2 ≤ 6 L/min promediado en 1 min | Igual que Gas 1d | No (declarado) | Igual |
| Gas a presión | Transitorio ≤ 200 L/min en 3 s; rotular "High-Flow Device" | 75 L/min por línea (`neumatica_calculos.py` F); rótulo en N 7 | Cumple por diseño | Igual |
| Gas a presión | Fuga inversa o cruzada < 100 mL/min; filtro ≤ 100 µm; entradas rotuladas | CV1/CV2 (ISO 5175-2) y ensayo 5.5; trampa de 5 µm (hoja SMC AC-A p. 23) | Cumple por diseño | Igual |
| Montaje | Sensores con subida ≤ 10 ms; ≥ 200 muestras/s; O2 ± 1 % | El banco trabaja a 100 muestras/s | Diferencia de método (declarar) | Igual |
| VCV (3 tablas, 108 ensayos, 60 condiciones distintas) | Vt entregado | Contr. mín. con Plím 70: 54/60 dentro de ±(4 + 15 %); C 10 / R 50 / 500 mL limitadas por Plím (412–501 mL) | Cumple con el contr. mín. y la salvedad de la tolerancia (RF-09); falta el firmware | N07 no tiene estado |
| PCV (2 tablas) | — | Diseño VCV | No aplica | Igual |
| Aceptación | Presión indicada ±(2 + 4 %) | Falta el firmware (trama T contra la verdad) | Falta el firmware | Igual |
| Aceptación | Volumen espirado > 50 mL dentro de ±(4 + 15 %) | Falta el firmware (`vte_ml`) | Falta el firmware | Igual |
| Aceptación | O2 ±5 % del ajuste | Presupuesto de ±4,9 % (D8 2.3) con réplica del RC; falta el firmware | Cumple por diseño con margen de 0,1 % (RF-30) | Igual |
| Aceptación | Alarma de desconexión en ≤ 3 s | Sin diseño de detección en la espiración | **Falta el requisito y la evidencia** (RF-07) | N07 "Sí verificable": correcto, pero falta cómo cumplirlo |
| Alivio de presión | Con el ventilador funcionando y límite en 70, ocluido: ≤ 80 y alarma | Corte predictivo (D-026) + PAW_ALTA (D-029); contr. mín.: Paw ≤ Plím + 0,3. Con "firmware caído" y alivio ideal: 77,05 | Cumple por diseño (falta el firmware) | N07:132 usa los 77,05 "con el firmware caído" como evidencia: el modelo no representa a RV2 (RF-08) |
| Aspiración cerrada | PEEP ≥ 5 durante 3 s de aspiración a 30 L/min; vuelve a los valores por defecto | Sin flujo de base en la espiración (V_INSP cerrada); sin análisis | **No verificable en el banco; probable incumplimiento sin análisis** (RF-10) | N07:136 solo lo lista |
| EMC; nivel sonoro | IEC 60601-1-2; TBC | — | No verificable | Igual |

**Resumen de diferencias con N07:** Vent 3d (Parcial como failsafe), Vent 7a (Parcial), Gas 1d (No, sin estado en N07), Gas 4 (faltan el MD3100 y V2), Mon 1d (PEEP_BAJA no esperada por el banco), desconexión ≤ 3 s (falta el diseño), aspiración cerrada (falta el análisis), App. B VCV (tolerancia mal aplicada), y requisitos que no figuran en N07: Vent 2, Gas 1f/1g, Infec. 1/5, Mon 2d y Misc. 8.

---

## 4. Hallazgos

Severidad:

- **bloqueante**: impide entregar o hace falsa una afirmación central;
- **importante**: hay que corregirlo antes de la entrega o de la defensa;
- **menor**: consistencia, redacción o precisión.

Líneas según el estado de los archivos del 20/11/2026 por la tarde.

### 4.1 Bloqueantes

| ID | Archivo:línea | Evidencia | Impacto | Corrección propuesta |
|---|---|---|---|---|
| RF-01 | `OBL2 - Entrega/firmware/`, `OBL2 - Entrega/resultados/` | Las dos carpetas solo tienen `.gitkeep`. La única salida del banco (`banco_pruebas/salida/informe_2026-11-16_102537_sano.txt`) es del ejemplo: "Grupo: GRUPO0 Firmware: 0.1 … sin ciclos completos". C p. 11: "Firmware del módulo de control y log de eventos del banco de pruebas" | Falta un entregable. Sin firmware tampoco hay resultados por escenario, efecto medido de los 10 ms [M §3.4], verificación RMVS con el equipo real ni prueba de integración | Carril de firmware. Congelar una versión con `fw` en la trama H antes del 27/11, para que la fase 9 tenga 3–4 días de corridas |
| RF-02 | `OBL2 - Entrega/procesamiento/` | Vacía; no hay especificación del protocolo ni `resultados/integracion/`. C pp. 9–12 | Faltan tres entregables (app, log de integración, protocolo) y la previsión para IA de la app | Carril de procesamiento. Prioridad: el protocolo (RF-13), porque condiciona al firmware |
| RF-03 | `OBL2 - Entrega/calibracion/` (solo `dimensionado.py` y `verificacion_banco.py`) | C p. 7 y p. 12 piden tres procedimientos con criterio de aceptación: jeringa (cero, curva, volumen integrado), celda y caudal por línea por velocidad de llenado. No existe ninguno | Falta un entregable. Además, la carpeta `calibracion/` con los scripts de dimensionado induce a error | Carril de firmware (fase 3). Pasar los dos scripts a otra carpeta (por ejemplo `dimensionado/`) o explicarlo en un README |
| RF-04 | `OBL2 - Entrega/informe/` (solo esquemas); N00:96–104 (fase 9 sin marcar) | No hay informe técnico, ni matriz RMVS final (N07:175–184, 3 filas), ni lista de materiales unificada (E 12 + N 8, en `.md`), ni alcance, previsión para IA o declaración de IA. C p. 4: los textos van en PDF | Faltan entregables de este carril. Está planificado para el 27–30/11, pero depende de RF-01 a RF-03 | Arrancar ya lo que no depende del firmware: matriz RMVS (sección 3 de esta revisión), lista de materiales unificada, alcance y limitaciones, previsión para IA y declaración de IA |

### 4.2 Importantes

| ID | Archivo:línea | Evidencia | Impacto | Corrección propuesta |
|---|---|---|---|---|
| RF-05 | `Diseño/Fase1_para_carril_firmware.pdf` §3 (p. 2); N06:69 ("Todavía no se le pasó al carril"); Reg:1214, :1228, :1283 | El PDF del 17/11 dice "Tope del reservorio 0,8 bar. No lo cambien: el alivio está en 0,85". No menciona AltSoftSerial (D-061), el buzzer después del watchdog (D-062), D11/D13 (D-060), D12/`V_VALV` ni V_INSP trabada (D-065). El PDF pedía confirmación de lectura para el 19/11: no figura | El firmware puede implementar contra un diseño viejo. Los requisitos de seguridad nuevos (D-065, D-062) son los que sostienen Vent 3d y la consigna p. 8 | Regenerar el PDF (`gen_pdfs_traspaso.py`) con `equipo.json` vigente (0,865 / 76), E 10 y D-065, y registrar la confirmación del carril |
| RF-06 | N06:40; PDF-FW §6 (p. 3); N07:81; `banco_lib/informe.py:183` | El banco explica una activación solo si su código está en `ALARMAS_ESPERADAS` del evento (`escenarios.py:29-36`): desconexión → {PAW_BAJA}; fuga → {PAW_BAJA, VT_BAJO}. Los documentos coordinan solo `caida_aire` y `aumento_r`. Una PEEP_BAJA, VT_BAJO o APNEA en la desconexión, o una PEEP_BAJA en la fuga, se informan como no explicadas. N07 asigna PEEP_BAJA a la desconexión | En la evaluación, con eventos en otros tiempos, aparecen alarmas no explicadas en el informe automático | Agregar a N06 y al PDF-FW: con PAW_BAJA activa, suprimir PEEP_BAJA, VT_BAJO y APNEA (o una jerarquía equivalente) y justificarlo como reducción de alarmas redundantes (S p. 8, "enough alarms but not too many"). Corregir N07:81 |
| RF-07 | N07:87; PDF-FW §6 ("Midan la demora"); F1 1.1 (f desde 6 rpm) | S p. 24: "Disconnect alarm will sound within 3 seconds". Con f = 6 e I:E 1:3, Te = 7,5 s: si la desconexión ocurre al empezar la espiración, la próxima inspiración llega después de los 3 s. Detectar solo con la presión inspiratoria no alcanza. No hay requisito de detección en la espiración | Un Must de App. B sin camino de diseño, en el rango de f que el propio diseño amplió | Requisito al firmware: en la espiración, Paw < PEEP − x durante N ticks → PAW_BAJA (código esperado por el banco), con x y N **supuestos** a verificar con `desconexion` a f = 6 y en distintos momentos del ciclo. Medir la demora en el informe |
| RF-08 | N07:132 y :180; F1:105; N:197; Reg:1260–1262 (D-064) | Vent 3d pide una "mechanical failsafe valve". Con la D500-2M real (catálogo Circle Seal p. 5–6) y V_INSP trabada, Paw llega a 82,28 (falla simple) y 83,48 cmH2O (doble), según `neumatica_calculos.py` C. Solo baja a 8,6 con el piloto en 0, que es firmware (D-065), o con el Uno en reset. Los "77,05 cmH2O con el firmware caído" del banco usan un alivio ideal de 1 cmH2O/(L/s) que no representa a RV2. Además, el catálogo dice que la tolerancia "will be greater than ±5% if set pressure is ≤ 1 psi" (p. 3); 1,08 psig está a un 8 % de ese umbral, y la primera apertura "may be higher" | La matriz declararía Cumple en un Must cuyo propósito (no depender del software) no se cumple ante una falla simple. Es una pregunta probable del tribunal | En la matriz: "apertura dentro de 80 (Cumple); como failsafe ante V_INSP trabada, depende de D-065 (Parcial)". No citar los 77,05 como evidencia de Vent 3d, o aclarar que es el modelo del banco. Declarar la tolerancia en el límite de 1 psi y la primera apertura (el ensayo 5.4 ya mide la primera apertura) |
| RF-09 | F1:27 y :156; `verificacion_banco.py:454`, `:570-571`; N06:44 | S p. 24: "The accuracy of **measurement** of expired volumes … ±(4,0 + 15 %)". Es exactitud de la medición del volumen espirado, no de la entrega. La entrega solo la fija Vent 7a: 400 ± 10 mL. Los documentos usan ±(4 + 15 %) como tolerancia del Vt entregado ("±19 mL con 100 mL"; "54 dentro de ±(4+15 %)") | Una justificación central (Vt desde 100 mL y ensayos de App. B) se apoya en una lectura errónea. Con la lectura correcta, Vent 7a queda Parcial con el contr. mín. (91 % dentro de ±10 mL) | Reescribir: usar ±(4 + 15 %) solo para `vte_ml` contra el real; para la entrega, ±10 mL en 400 (Vent 7a) y, para otros Vt, un criterio propio marcado como **supuesto**. Ajustar el texto del chequeo de `--rmvs` |
| RF-10 | N07:136 (único lugar); F1 2.3 (no hay flujo en la espiración) | S p. 4: la v4.0 da "more weight … on the closed suctioning test". S p. 24: con 30 L/min de aspiración, "Confirm PEEP does not drop below 5 cmH2O". Con V_INSP cerrada en la espiración y C = 10, la PEEP cae en ~0,1 s (0,5 L/s / 11,5 mL/cmH2O). Si el firmware compensa con pulsos de V_INSP en la espiración, `informe.py` cuenta un ciclo nuevo cada vez que V_INSP abre después de ≥ 30 ticks cerrada | Probable incumplimiento sin analizar, de un ensayo que RMVS destaca | Analizarlo en el informe: declararlo como no verificable y probablemente no cumplido, o proponer una compensación de PEEP por pulsos de V_INSP (requisito al firmware) compatible con la regla de 30 ticks del banco |
| RF-11 | Reg:1082 (D-055: "Línea de O2 … Sin aluminio"); N:223 y N 8.3 (MD3100, V2); D-050 | Hoja MD3100: "Media-Wetted Materials: Aluminum, copper alloys, nickel, buna-N, silicon, 316SS". Con D-050, el MD3100 recibe O2 de PR4 si cae el aire. V2 (VR1210F) con NBR y cuerpo de material sin confirmar. D-055 excluye el aluminio y lista solo FKM y PTFE como no metales | Contradicción interna en un tema de RMVS Gas 4 (Must). N07 marca Gas 4 Parcial solo por la VX214 | Justificar explícitamente la excepción (0,6 bar, solo con falla de aire, MD3100 "O2 clean" según su hoja) en D-050 o D-055, y llevarlo a la matriz (Gas 4) y a las limitaciones |
| RF-12 | Reg: 66 de 66 entradas con "Revisada por: —"; Reg:1314–1334 (todas las IA-xxx con "Integrante: Santiago"); N06:21 | C p. 1: ante dudas de autoría o de uso de IA, "el docente tendrá la opción de convocar … a una defensa específica e individual". La defensa es eliminatoria | Cualquier integrante puede tener que defender cualquier decisión. Hoy no hay rastro de que los otros dos las hayan leído, ni registro de su uso de IA | Lectura cruzada antes del 30/11 con "Revisada por" completo, al menos en D-008 a D-029 y D-040 a D-066. Pedir y agregar las entradas IA de los otros carriles |
| RF-13 | E 3.4:131 ("la velocidad la define el protocolo"); M §4.6 | M §4.6: "el módulo de control debe enviar al banco la misma información de telemetría, resumen, alarmas y eventos que envía al módulo de procesamiento". Con T ≥ 25/s de ~32 bytes son ≥ 800 B/s: a 9600 baudios (960 B/s) el enlace queda al ~85 % antes de R, L, E y el heartbeat. No hay velocidad elegida en ningún documento | Riesgo de saturar el enlace o de forzar a SoftwareSerial | Que el protocolo fije ≥ 19 200 baudios con AltSoftSerial, con el presupuesto escrito, y lo pruebe en el banco con tráfico continuo hacia la RPi (D-061 ya lo pide para SoftwareSerial) |
| RF-14 | Reg:45 (D-001), :992 (D-050), :1009, :1063, :1076, :1098, :1111, :1142, :1170; :249 (D-011), :624 (D-031) | Siguen en Propuesta: D-001, D-050, D-051, D-053, D-054, D-055, D-056, D-058 y D-059. D-011 y D-031 esperan al procesamiento. Todas están en el esquema neumático y en la lista de materiales que se entregan | Se entrega un esquema basado en decisiones no cerradas | Cerrarlas (ver el detalle en la sección 8). D-001 se puede cerrar: la página de GOV.UK muestra la v4.0 como versión vigente (actualizada el 28/04/2020) |

### 4.3 Menores

| ID | Archivo:línea | Evidencia | Corrección propuesta |
|---|---|---|---|
| RF-15 | `informe/esquema_electrico/enlace.kicad_sch:2921` (hoja 5 del PDF) | La nota dice "sirve con SoftwareSerial o con AltSoftSerial … sin redibujar". Contradice D-061 (AltSoftSerial obligatorio) y E 2 | Editar la nota a mano: "AltSoftSerial (D8/D9 fijos, timer1); SoftwareSerial no" |
| RF-16 | `control.kicad_sch:3598` (hoja 3) | "255 -> 7,5 V -> 75 cmH2O con el MD3100 (0–10 V = 0–102 cmH2O)": 7,5/10 × 101,6 = 76,2. E 5.2:287 dice 76 (y 74,7 con los 7,35 V reales) | Unificar: "7,5 V nominal ≈ 76 cmH2O; 7,35 V simulado ≈ 74,7; se calibra a 75" |
| RF-17 | `(date …)` en `*.kicad_sch:9` | Cajetines con 2026-11-17 (eléctrico) y 2026-11-19 (neumático), Rev 1, aunque los dos se editaron el 20/11 | Actualizar la fecha y la revisión antes de exportar la versión final |
| RF-18 | `esquema_neumatico.pdf` (zona B1/F5 y V1) | "Celda O2 SGX-VOX" cruza el recuadro a trazos de F5, y "Rama única 22 mm (circuito: 1,5 mL/cmH2O…" toca la línea piloto de V1. El resto es legible y los valores coinciden con `equipo.json` y N | Correr los dos textos unos milímetros a mano |
| RF-19 | F1:145, :180, :182 | :145 "el alivio de 0,85 no abrió" (hoy 0,865; p máx 0,817); :180 "10 chequeos de verificación y 6 de construcción" (hoy 13 + 7); :182 "Copia de los dos scripts del 16/11" (las copias son del 20/11, idénticas por md5) | Actualizar las tres líneas |
| RF-20 | `neumatica_calculos.py:131`, `:367`; Reg:1049, :1051 (D-053) | :131 atribuye la mitigación a D-064 (es D-065) y omite "Plím + 2 durante 3 ticks". :367 y D-053 citan como vigentes el "margen propio de 79 de D-021" y "el margen real lo fija el alivio del circuito (D-057)"; D-057 está reemplazada y el 79 ya no pesa con 76 | Corregir las referencias |
| RF-21 | Reg:446, :497, :519, :538, :574, :589; Reg:784, :803, :900; Reg:15 | D-022 y D-025 a D-029 dicen "Falta comunicarlo al carril de firmware", pero el PDF-FW §4–6 ya los comunica. D-040, D-041 y D-045 no citan IA-018, que los revisó; D-015, D-021, D-030 y D-052 no citan IA-021 (la regla de Reg:15 pide citas cruzadas) | Actualizar estados y citas |
| RF-22 | N:593 (sección 9) | "En estado **Propuesta**" encabeza una tabla con D-063 a D-066 (Vigentes) y D-052 (Vigente en la ventana) | Agregar una columna de estado |
| RF-23 | N07:43–48, :57, :175–184 | Cifras viejas (derivadas del 16/11): "18 L/min", "≈ 54 L/min", "el SDP810 satura cerca de 127 L/min"; F1 da 22,3 L/min, ≥ 80 L/min y 119,1/123,7 L/min. Gas 1d como "Verificable" sin estado. Matriz de 3 filas | Rehacer N07 desde la sección 3 de esta revisión |
| RF-24 | N:64, :146; E 12.3 | Catálogo SMC, Features 1 y p. 10 impresa: la VX2□4 es la variante "For Medium Vacuum" (latón C37; admite aire, *2). Los documentos no lo dicen ni explican por qué no la VX210 (aire, cuerpo de aluminio o resina) | Agregar una línea: se elige la variante de vacío medio por el cuerpo de latón (D-055); el aire figura entre sus fluidos y el O2 sigue siendo un **supuesto** |
| RF-25 | N:239; E:511; hoja 5 del eléctrico (nota de alarmas) | Sin fuente en la carpeta ni marca de **supuesto**: la rosca 9/16"-18 UNF de reguladores y antirretornos (la hoja WITT no la trae), "un cerámico X7R pierde buena parte de su capacidad con 14 V" y "f0 entre 150 y 1000 Hz y sus armónicos" (IEC 60601-1-8, que no está en la carpeta) | Marcarlos como **supuesto** o citar la fuente |
| RF-26 | `OBL2 - Entrega/` | Contiene material que no es entregable: el banco completo con una salida de GRUPO0, los PDF de traspaso internos (el de procesamiento difiere entre `Diseño/` y la entrega: md5 bcf5…/eeab…), backups de KiCad y textos en `.md`. Las simulaciones del piloto y del conversor (etapas agregadas) no están en `ltspice/`. Hoy pesa 18 MB, y una corrida de 300 s genera ~11 MB de JSONL (la de 30 s pesa 1,1 MB) | Armar el zip final con una lista explícita: excluir el banco, los traspasos y los backups, convertir a PDF y comprimir solo los logs finales |
| RF-27 | N05:22–23 | Los comandos de las corridas finales usan solo `--sensores lote01`. M §6.5: la evaluación usa otro juego de sensores y pacientes no publicados | Agregar corridas con un segundo juego (recalibrado) y con variantes por `--escenarios`, y `--sin-procesamiento` cuando no esté la RPi |
| RF-28 | `equipo.json` ("GRUPO-A-C-O"); Reg:449–459 (D-023, provisorio) | El identificador sigue provisorio; tiene que coincidir con la constante `GRUPO` del firmware en las corridas finales | Confirmarlo antes de congelar el firmware |
| RF-29 | Reg:45 (D-001) | La búsqueda en GOV.UK da la v4.0 como la última publicada (página actualizada el 28/04/2020) | Cerrar D-001 citando esa página (ver "Fuentes web", sección 5) |
| RF-30 | D8 2.3 y 8 (presupuesto de FiO2 de ±4,9 %) | El margen contra el ±5 % de S p. 24 es de 0,1 %, y se cumple solo con la réplica del RC en Paw (sin ella, ±7,1 %, D8 5) | Destacarlo en la matriz y en la defensa como dependencia del firmware |

---

## 5. Comandos y resultado

Las rutas `S/…` son del scratchpad de esta sesión (`C:\Users\sacos\AppData\Local\Temp\claude\ab2717f8d53a6088\b1ecc06f-7e18-43c6-9ebb-1a3d27e51394\scratchpad\`), que es temporal.

| # | Comando | Resultado |
|---|---|---|
| 1 | Copia de la consigna a `S/consigna.pdf`; texto de las 18 páginas con pymupdf. Texto completo de RMVS (25 pp.) y del manual (16 pp.) | Base de las secciones 2 y 3 |
| 2 | `py -3.11 Diseño/dimensionado.py` | Código 0. **13 + 7 chequeos OK**; pausa de 58 ms; pico de 97,1 L/min; ocluida de 77,28 cmH2O (modelo simplificado); RV1 −5 %: 0,822 > 0,818; +5 % con línea trabada: 1,033 < 1,039; RV2 72,2–79,8 |
| 3 | `dimensionado.py --oido 1.698 --orificio 2.75` / `--oido 1.698 --orificio 2.731` / `--oido 1.699 --orificio 2.731` | 57 / 53 / 53 ms; todos OK (como N 2.1) |
| 4 | `--orificio 2.803` / `2.731` / `2.692` / `2.70` | Pico de 100,7 (OK) / pausa de 53 (OK) / **42 ms FALLA, código 1** / **45 ms FALLA** (como D-053 y N 5.3) |
| 5 | `--oido 1.6` / `--volumen-medido 0.5` / `--oido 0.8` | Orificio de 2,80 mm, pico de 100,1 (margen de 3,8, como F1 2.5) / 1 FALLA, código 1 / 4 FALLA, código 1 |
| 6 | `py -3.11 Diseño/verificacion_banco.py --equipo "OBL2 - Entrega/equipo.json"` (141 s) | Código 0. 378 corridas: p máx 0,817 bar (sin aperturas); pausa mínima de 60 ms; pico de 96,9 / −69,6 L/min; ocluida 76,98–77,05; 60 pacientes pulsados completos; Paw máx 69,6; 0 GAS_FALLA; auto-PEEP máx 2,16; error de Vt: mediana 4,2, p95 10,9 y máx 22,7 mL. **Coincide con F1 2.4, D-063 y D-064** |
| 7 | `… --eventos` (126 s) | Código 0. 195 corridas: GAS_FALLA 90/90 en 0,2–10,5 s, resueltas hasta 12,5 s; Vt peor 598/600; 0/75 falsos; FiO2 desvío máx 0,005; aumento de R: Paw máx 70,3. Coincide con F1 2.4 |
| 8 | `… --rmvs` | Código 0. 60 condiciones; 54 dentro de ±(4 + 15 %); C 10 / R 50 / 500 mL: 412–501 mL con Paw ≤ 70,1. Coincide con F1:156 (ver RF-09) |
| 9 | `py -3.11 Diseño/neumatica_calculos.py` | Código 0. A: 2,419 bar; B: 106/44/16/4 mbar/m; C: banco 77,31 cmH2O y real **82,28 / 83,48**, con mitigación 8,6 / 9,9; D: 0,822–0,908 → 1,033 bar; E: 44–65 mL/min; G: 0 a −0,1 %, oído de 1,699 mm; H: OR3 2,85 → −1,4/+3,9 %, ocluida 77,373/77,382; I: ventana de 2,77–2,82 mm. **Todo coincide con N y con el registro** |
| 10 | `py -3.11 Diseño/kicad_scripts/verificar_esquema.py S/ee` (copia, sin backups) | Código 0. "ERC: Encontradas 0 infracciones"; "Netlist: 120 redes; previstas 72; pines sin conexión marcados 38"; "Netlist idéntico a las conexiones previstas". Netlist regenerado igual al entregado (`diff` sin diferencias, salvo fecha y ruta). Exportaciones de la entrega posteriores a los `.kicad_sch` |
| 11 | `py -3.11 Diseño/kicad_scripts/verificar_neumatico.py S/en` (copia) | Código 0. "24 redes de gas; previstas 24; idéntico"; ERC: endpoint_off_grid 79, pin_not_connected 9, unconnected_wire_endpoint 2, wire_dangling 1 → "Resultado: OK" (los esperables según N 1) |
| 12 | `LTspice.exe -b` sobre copias de los 6 `.cir` de `simulaciones_esquema/` | Los 6 `.log` son **idénticos** a los guardados. Piloto: rizado de 0,16 mV, 7,347 V con 255, asentamiento de 6,4–8,6 ms. Conversor: 1,74 mA, subida de 0,98 µs. Apagado: picos de 143/92 A sin C105, 4,0/3,2 A con 2,2 µF; retención de 1,19–1,81 s; corte de 22,5 W de pico (como E 5.3, 7.3, 7.7) |
| 13 | `LTspice.exe -b` sobre copias de los 6 `.asc` de `OBL2 - Entrega/ltspice/` | Ganancia de 63,762; fc de 3,226 Hz; −26,0 / −90,6 / −154 dB; 0,8417 / 4,0077 V; t90 de 5,14 s; MC (200 corridas) ganancia 62,7–64,9, fc 2,67–4,04 Hz, peor caso 4,40–4,55 V, celda gastada 0,533–0,552 V; MPX 334 Hz, 0,55/0,92 ms, 0,62/1,03 cmH2O, 15,9 Hz / −10,4 dB. **Coincide con D8 2.7 y 3.4** |
| 14 | `md5sum` de las tres copias de `equipo.json` | **Idénticas** (6c113f13…): 0,865 bar y 76 cmH2O |
| 15 | `diff -rq` de las dos copias del banco; fechas de `banco_lib/` | Idénticas; archivos del 13/11 sin modificar |
| 16 | `md5sum` de los scripts de `calibracion/` contra `Diseño/` y de los PDF de traspaso | Scripts idénticos. `Fase1_para_carril_procesamiento.pdf` difiere entre las dos carpetas; el de firmware es igual, del 17/11, con "alivio en 0,85" (RF-05) |
| 17 | `grep` de sano/sdra/epoc/lote01 en los scripts de diseño | Solo en comentarios que dicen que no se usan |
| 18 | `S/ds_check.py` (búsqueda en 24 hojas) e imágenes de página (SMC p. 2 y 12 del PDF, IRLZ44N p. 2, MD3100) | Muestreo de la sección 5.1 |
| 19 | Render de `esquema_neumatico.pdf` y de las 5 hojas de `esquema_electrico.pdf` a 110 y 200 dpi | RF-15 a RF-18 |
| 20 | Búsqueda web: "MHRA RMVS001 … latest version" | La v4.0 es la última que aparece (RF-29) |

### 5.1 Muestreo de datos de hojas (25 datos)

| # | Dato citado | Dónde se cita | Hoja (página del PDF) | ¿Coincide? |
|---|---|---|---|---|
| 1 | SDP810-500Pa: ±500 Pa, factor de escala 60 Pa⁻¹ | D8 4, CLAUDE | Sensirion SDP8xx p. 10 (6.5.1) | Sí |
| 2 | Modo "average till read" | D-039 | SDP8xx p. 5 | Sí |
| 3 | MPX5010: Vout = Vs(0,09·P + 0,04) | D8 3 | MPX5010 p. 4–5 | Sí |
| 4 | MPX5100: Vout = Vs(0,009·P + 0,04) | D8 3 | MPX5100 p. 6–7 | Sí |
| 5 | SGX-VOX: 9–13 mV en aire | D8 2 | SGX-VOX p. 1 | Sí (la hoja da t90 < 5 s; D8 8 lo declara) |
| 6 | IRLZ44N: Rds(on) ≤ 35 mΩ con Vgs = 4 V | E 5.1, hoja 3 | IRLZ44N p. 2 (imagen) | Sí (0,035 Ω con 4,0 V) |
| 7 | IRF4905: −55 V, 20 mΩ con −10 V, Ciss 3400 pF, RθJA 62 | E 7.7 | IRF4905 p. 1–2 | Sí |
| 8 | L7809C: 8,64–9,36 V | IA-013 | L7809 p. 17 | Sí |
| 9 | BSS138: Vgs(th) de 0,8 a 1,5 V | E 7.7 | BSS138 p. 2 | Sí |
| 10 | LM358B: Ib ≤ 35 nA | E 5.2 | LM358 TI p. 8 | Sí |
| 11 | VX214 de 3 mm: C 1,05, b 0,68, Cv 0,41, 0–0,6 MPa; de 5 mm: 2,20 / 0,39 / 0,62, 0–0,2 MPa | D-053, D-059 | SMC p. 12 del PDF (10 impresa, "For Medium Vacuum") | Sí (ver RF-24) |
| 12 | "If the pressure in port 2 is higher than port 1, the valve will not be able to block" | N 2.5, N 7 | SMC p. 12 del PDF | Sí |
| 13 | Fluidos de la VX2: Air, Medium vacuum, Water, Oil, Steam (sin O2) | R8-08, E 11 | SMC p. 2 del PDF | Sí |
| 14 | Bürkert 6013: "neutral gases"; kv 0,16 (2,5 mm), 0,30 (4 mm) | N 2.1, D-053 | DS6013 p. 4, 14 y 18 | Sí |
| 15 | MD3100: entrada ≤ 20 psig para salidas hasta 5 psig; "minimal air consumption"; limpio para O2; partes mojadas | D-050, N 2.4 | MD3100 p. 1 (imagen) | Sí; **las partes mojadas incluyen aluminio y buna-N** (RF-11) |
| 16 | PSC-100: protección de sobrecarga de 105–150 %, modo hipo | E 7.7, D-060 | PSC-100 p. 1 | Sí |
| 17 | SD-25A: entrada de 9,2–18 V; arranque de 2,5 s | E 4.1, E 10 | SD-25 p. 1 | Sí |
| 18 | RT1290: 12 V 9 Ah; carga de 2,7 A | E 4.3 | RT1290 p. 1 | Sí |
| 19 | Hamilton 281637: 0–180 L/min, < 11 mL, < 0,03 cmH2O/(L/min) | D-058, N 2.3 | Hamilton p. 5 | Sí |
| 20 | Circle Seal serie 500: ±5 %; > ±5 % si ≤ 1 psi; primera apertura más alta | D-063, D-064 | Catálogo p. 3 | Sí (ver RF-08) |
| 21 | Swagelok RL3: ±0,20 bar o ±5 % entre 15 y 26 °C; ±0,40 bar fuera | D-052 | MS-01-141 p. 3 | Sí |
| 22 | AIGA 012: no volátiles < 220 mg/m² | D-056 | AIGA 012 p. 30 | Sí |
| 23 | Smith 2009: AIT al 100 % de O2 de PTFE 439, Viton 293, Zytel 203 °C | D-055 | NASA p. 5 (tabla 2) | Sí |
| 24 | SMC AF 5 µm, AFM 0,3 µm al 99,9 % | D-054 | SMC AC-A p. 23 | Sí |
| 25 | ATmega328P: suma de IOL ≤ 100 mA, IOH ≤ 150 mA; ±30 mA es de inyección | E 6 (R8-18) | Atmel p. 258–259 | Sí |

No se encontraron en las hojas de la carpeta: la rosca 9/16"-18 UNF de los antirretornos (WITT) y los patrones de IEC 60601-1-8 (RF-25).

### 5.2 Fuentes web

- [GOV.UK: Rapidly manufactured ventilator system specification](https://gov.uk/government/publications/coronavirus-covid-19-ventilator-supply-specification/rapidly-manufactured-ventilator-system-specification)
- [GOV.UK: Coronavirus (COVID-19) ventilator supply specification](https://www.gov.uk/government/publications/coronavirus-covid-19-ventilator-supply-specification)
- [RMVS001_v4.pdf en assets.publishing.service.gov.uk](https://assets.publishing.service.gov.uk/media/5e95ed41d3bf7f4125ca7e8b/RMVS001_v4.pdf/preview)

---

## 6. Preguntas probables de la defensa

| # | Pregunta | Dónde está la respuesta | ¿Respuesta clara escrita? |
|---|---|---|---|
| 1 | ¿Por qué los reguladores en 2,5 bar y los oídos de 1,7 mm? ¿Qué significa flujo estrangulado y por qué importa para la FiO2? | F1 2.2; D-016, D-019; `dimensionado.py`; N 2.1 (D-051) | Sí |
| 2 | ¿Cómo se fija la FiO2 con dos válvulas on/off y cómo corrige la celda? | F1 2.3 (R1); D-022; D8 2; PDF-FW §5 | **Parcial**: el lazo cerrado lo define el firmware y no está escrito |
| 3 | ¿Cómo determinan el caudal real de cada línea? | Solo el método análogo de N 5.3 | **No**: falta el procedimiento (RF-03) |
| 4 | ¿Cómo calibran el sensor de flujo con la jeringa y con qué criterio? ¿Cómo tratan la no linealidad y la densidad con la FiO2? | — | **No** (RF-03) |
| 5 | ¿Por qué el orificio inspiratorio de 2,75 mm y el OR3 de 2,85? ¿Cómo se ajusta en el equipo real? | D-017, D-053; N 2.3 y 5.3 | Sí |
| 6 | ¿Cómo limitan la presión? ¿Por qué el alivio en 76? ¿Qué pasa si V_INSP se traba abierta? | D-026, D-029, D-064, D-065; N 2.3 | Sí, con la salvedad de RF-08 |
| 7 | ¿Cómo se fija la PEEP con la línea piloto? ¿Por qué un regulador E/P y PWM a 31 kHz? | D-044; E 5.2–5.3 | Sí |
| 8 | Estrategia protectora: ¿qué Vt, meseta, driving pressure, I:E y f usarían en SDRA y en EPOC? | F1 1.2; D-009 | Sí en reglas; **falta la aplicación por escenario** (fase 9) |
| 9 | ¿Qué error de Vt introduce el tick de 10 ms y cómo lo reducen? | F1 2.4; N06 | **Parcial**: solo con el contr. mín., y con la tolerancia mal aplicada (RF-09) |
| 10 | ¿Cómo se detecta una desconexión y en cuánto tiempo (RMVS ≤ 3 s), también con f = 6? | — | **No** (RF-07) |
| 11 | ¿Qué hace el control si se cae la RPi? ¿Por qué AltSoftSerial y a qué velocidad? ¿Cómo se adaptan los niveles? | D-046, D-048, D-061; E 7.3 y 7.5 | **Parcial**: falta el protocolo y la velocidad (RF-13) |
| 12 | ¿Por qué amplifican la celda con G = 63,76 y un filtro de 3,2 Hz, y por qué los MPX no llevan etapa? | D8 2–3; LTspice | Sí |
| 13 | ¿Cuánto dura la batería, qué pasa si se corta la red y qué pasa si alguien apaga el equipo ventilando? | D-042, D-060; E 4.3 y 7.7 | Sí |
| 14 | ¿Qué requisitos de RMVS no cumplen y por qué (Gas 1d, Vent 3b, Vent 1e, Gas 1a, aspiración cerrada)? | F1 3; D-031; N07 | **Parcial**: falta la matriz final (RF-04, RF-10) |
| 15 | ¿Cómo usaron la IA, qué verificaron y quién puede defender cada decisión? | Reg parte 2 | **Parcial**: falta la declaración del informe y la revisión de los otros integrantes (RF-12) |

---

## 7. Lo que no se pudo verificar

- **El firmware y la app**: no existen. Nada de lo que se pide al firmware (D-013 a D-029, D-060 a D-065) está verificado en el Arduino. Lo verificado es con el controlador mínimo, que lee la verdad del simulador.
- **`banco.py` con el Arduino y `comparar_logs.py`**: no hay firmware ni log del procesamiento.
- **Hardware real**: nada se construyó ni se midió (por diseño del trabajo). Los modelos de la válvula espiratoria real, la curva de RV2 a 1,08 psig, C y b escalados al O2 y el exponente k del termo son **supuestos** declarados en N 7.
- **Fuentes web de la lista de materiales**: precios, stock y plazos (Mercado Libre, Seler, Temac, Digi-Key, Generant). La tolerancia de la Generant VRV sale de su página web, que no está guardada en `datasheets/`.
- **Normas que no están en la carpeta**: IEC 60601-1-8, ISO 1219-1, ISO 6358 (sus fórmulas sí se verificaron en el catálogo SMC), ISO 15001, ASTM G93 e ISO 18562.
- **Dibujo de los `.asc`**: no se abrieron en la interfaz de LTspice (regla de no tocarlos). Se corrieron copias en lote y las mediciones coinciden, pero no se revisaron las gráficas como imagen.
- **Comportamiento de SoftwareSerial, AltSoftSerial y del cargador de arranque** (D-061, D-062): sale de las bibliotecas, no de un documento de la carpeta.
- **Precios y enlaces de cada fila de la lista de materiales**: solo se muestrearon los datos técnicos de la sección 5.1.

---

## 8. Pendientes que ya figuran en los documentos

| Pendiente | Dónde figura | ¿Sigue abierto? |
|---|---|---|
| Versión de RMVS posterior a la v4.0 (D-001) | Reg:45; IA-006 (6) | **Se puede cerrar**: GOV.UK muestra la v4.0 (RF-29) |
| D-050, D-051, D-053, D-054, D-055, D-056, D-058 y D-059 en Propuesta | Reg; N 9 | **Abierto.** Les falta: D-050, la excepción de materiales del MD3100 (RF-11); D-053, la confirmación final (la revisión ya la aceptó Santiago); D-055, la coherencia con D-050 y la manguera ISO 3821 frente a Gas 1a; D-058, confirmar que la línea del circuito es de pilotaje; D-059, el O2 en la VX214 (**supuesto**); D-051, D-054 y D-056, solo la confirmación formal |
| D-011 (Vt sugerido en la GUI) y D-031 (indicador de consumo) | Reg:249, :624 | **Abierto**: dependen del procesamiento |
| "Revisada por" vacío | Reg (66 entradas) | **Abierto** (RF-12) |
| Comunicar al firmware D-060 a D-065 | N06:69; Reg:1214, :1228, :1283 | **Abierto** (RF-05) |
| Comunicar al firmware D-018, D-022, D-023, D-025 a D-029 | Reg | **Cerrado en los hechos** (PDF-FW del 17/11), pero el registro no lo refleja (RF-21) |
| Confirmación del carril de firmware de la calibración de O2 y de la sección 8 | D8 7; N06:57 | **Abierto** |
| Unir las listas de materiales en el anexo | N00:94; D8 7 | **Abierto** (RF-04) |
| Hoja Parker 0300-2 / PF501 | N 6; D8 7 | **Abierto** |
| Confirmaciones del MD3100 (±0,5 % del rango, respuesta ≤ 30 ms, 13,8 V con la opción de 12 V, rango de 0–40 inH2O fuera de los estándar, código de falla hacia abajo) | E 9, 12.4 | **Abierto** |
| Material de la selectora VR1210F; modelo y material de PR3/PR4 | N 8.3 | **Abierto** |
| Batería Kaise: carga de 2,5 A; regulador de 5 V del clon de Uno; polaridad del KY-012 | E 12.1, 7.5 | **Abierto** |
| Consulta a Seler por la VX214 con O2 | D-059; E 11 | **Abierto**, aceptado como paso previo a construir |
| Sin alarma con pérdida total de energía | E 11 | **Limitación aceptada** (20/11) |
| PSC-100A y PS103 como puntos únicos de falla | E 11 | **Abierto** (declarado) |
| Falla de un reductor del piloto (el MD3100 recibiría 2,5 bar) | N 2.4, N 7 | **Abierto** (declarado) |
| Valor real del exponente k del termo | N 5.3; revisión de la fase 8, R8-03 | **Abierto** (solo se mide construyendo) |
| Borrar DS8713/DS8746 de `datasheets/` | IA-017 | **Abierto** (siguen en la carpeta) |
| Verificación humana de los ítems "(derivado)" de las notas | IA-002, IA-003, IA-005 | **Abierto**; esta revisión rehízo N07 contra el PDF (sección 3) y encontró cifras viejas (RF-23) |
| Revisión del roadmap contra la consigna | IA-001 | **Abierto** |
| Fase 9 completa (corridas, gráficas, análisis por escenario, 10 ms, matriz, alcance, IA, declaración, lectura cruzada) | N00:96–104 | **Abierto**: planificada del 27 al 30/11 |

---

## 9. Estado de los hallazgos (corrección del 20 al 23/11)

*Agregado el 23/11 con Claude Code (modelo Claude Opus 5.5), a pedido de Santiago: "soluciona todos los hallazgos (sin empezar la fase 9)" (IA-023). Las secciones 1 a 8 quedan como estaban el 20/11. No se tocaron `banco_pruebas/` ni los `.asc` de `OBL2 - Entrega/ltspice/`, y no se regeneró ningún esquema: los `.kicad_sch` se editaron a mano y solo se exportaron. El 23/11 Santiago confirmó las decisiones que estaban en Propuesta (D-001, D-050, D-051, D-053 a D-056, D-058, D-059, D-067 y D-068), eligió la compensación de PEEP de D-069 y pidió borrar D-070 (velocidad del enlace), que corresponde al carril de procesamiento.*

**Verificación después de las correcciones** (`OBL2 - Entrega/dimensionado/`, con `OBL2 - Entrega/equipo.json` y el simulador del banco; todas con código 0):

- `dimensionado.py`: 13 + 7 chequeos OK. `neumatica_calculos.py`: código 0.
- `verificacion_banco.py` (grilla, 378 corridas): 13 chequeos OK, entre ellos 0 `PAW_BAJA`, 0 `PEEP_BAJA`, 0 `APNEA`, 0 `GAS_FALLA` y 0 pulsos de compensación en funcionamiento normal, p máx 0,817 bar < 0,822, ocluida 77,05 cmH2O con el alivio ideal.
- `--eventos` (210 corridas, con la fuga de R 20): todo OK, con `PAW_BAJA` en ≤ 30 s en la fuga grande y compensación solo en desconexión y fuga; 0 `PAW_BAJA` fuera de desconexión y fuga; 0 `PEEP_BAJA` y 0 `APNEA`; demora de desconexión máx. 1,35 s.
- `--desconexion` (480 corridas: 5 pacientes genéricos, f 6–30, I:E 1:1–1:3, 8 fases del ciclo): `PAW_BAJA` en 480/480, con demora de 0,50 a 2,00 s con la compensación de D-069, y resuelta en 480/480.
- `--aspiracion` (96 corridas, RMVS App. B con la sonda emulada): paw mínima 6,72 cmH2O; la de 30 s vuelve a lo ajustado y sus alarmas se resuelven.
- `--rmvs`: 0 fuera del criterio propio entre los ensayos que el equipo puede cumplir.
- KiCad: ERC 0/0 y netlist idéntico a `conexiones_previstas.json` (120 redes); neumático, 24 redes idénticas. Los PDF y SVG exportados se miraron como imagen.

| ID | Resultado | Qué se hizo o por qué no |
|---|---|---|
| RF-01 | **No se puede corregir acá** | Firmware y log del banco: carril de firmware |
| RF-02 | **No se puede corregir acá** | App de procesamiento, protocolo y log de integración: carril de procesamiento |
| RF-03 | **Parcial** | Los scripts pasaron de `calibracion/` a `OBL2 - Entrega/dimensionado/` (idénticos a `Diseño/` por md5); `calibracion/` queda para los procedimientos. Los tres procedimientos son del carril de firmware (fase 3) |
| RF-04 | **No se empieza** (fase 9) | Base lista: matriz completa en N07 §7, lista de empaque en N00 |
| RF-05 | **Corregido; falta mandarlo** | PDF de firmware regenerado y reescrito el 23/11 para que se lea más fácil: alivios de 0,865 ±5 % y 76 (§3), compensación de PEEP (§4, R6), tabla de alarmas (§5), seguridad del equipo con D-060, D-062 y D-065 (§8) y pines como sugerencia (§9). Copiado a `Diseño/` y a la entrega (md5 iguales). Registro (D-061, D-062, D-065) y N06 lo reflejan. **Falta que el grupo lo mande y que el carril confirme** |
| RF-06 | **Corregido** (D-067 confirmada el 23/11) | D-067: `PEEP_BAJA` (suprimida con `PAW_BAJA` activa) y `APNEA` (solo sin volumen inspirado), que la consigna pide como mínimas, sin solaparse con `PAW_BAJA`; supresión de `VT_*` con `PAW_BAJA`, de `VT_BAJO` con `PAW_ALTA` y de `FIO2_*` con `GAS_FALLA`. La primera versión (20/11) dejaba sin usar `PEEP_BAJA` y `APNEA`: contradecía la consigna pp. 5–6 y se corrigió el 23/11. 0 activaciones en la grilla, los eventos y las desconexiones. En N06, N07, PDF-FW §6, PDF de procesamiento §5, F1 2.3, E 10 |
| RF-07 | **Corregido** (D-068 confirmada el 23/11) | D-068: detector en la espiración y en la inspiración, implementado en el controlador mínimo y verificado con `--desconexion` (480/480, 0,50–2,00 s con la compensación de D-069, 0 falsas). F1 2.4 tiene las filas nuevas |
| RF-08 | **Corregido** | Vent 3d como "Cumple en la apertura; Parcial como failsafe" en N07, F1 (1.3 y 2.4), N 2.3 y nota en D-064. La etiqueta del chequeo ocluido de `verificacion_banco.py` aclara que es el alivio ideal |
| RF-09 | **Corregido** | ±(4 + 15 %) de entrega pasa a "criterio propio (**supuesto**)" en F1, `verificacion_banco.py` (docstring, info y chequeo) y N07; Vent 7a queda como el único requisito de entrega |
| RF-10 | **Corregido** | D-069 (Vigente, elegida por Santiago el 23/11): compensación de PEEP con pulsos de V_INSP en la pausa y la espiración. `--aspiracion` (96 corridas, sonda emulada): paw mínima 6,72 cmH2O; sin compensación, de −66 a −98. La primera versión (20/11) lo declaraba como incumplimiento. Costos: el banco junta respiraciones mientras compensa (solo desconexión y fugas grandes) y la demora de desconexión sube a 0,50–2,00 s |
| RF-11 | **Corregido** | Excepción declarada del MD3100 y V2 a D-055 en N (tabla 3.3, fila del MD3100, sección 7) y notas en D-050 y D-055; Gas 4 Parcial en N07 con el motivo |
| RF-12 | **No se puede corregir acá** | La lectura cruzada y el "Revisada por" son de los integrantes. Anotado en N00, "Pendientes del grupo" |
| RF-13 | **No corresponde a este carril** | La velocidad del enlace la define el carril de procesamiento en el protocolo. D-070 (≥ 19 200 baudios) se borró el 23/11 a pedido de Santiago. El presupuesto de bytes (~800 B/s de `T`, M §4.6) quedó como dato en el PDF de procesamiento y en N06 |
| RF-14 | **Cerrado el 23/11** | Santiago confirmó D-001, D-050, D-051, D-053 a D-056, D-058, D-059, D-067 y D-068 (Vigentes). D-011 y D-031 siguen esperando al procesamiento |
| RF-15 | **Corregido** | Nota de `enlace.kicad_sch`: AltSoftSerial (D8/D9, timer1; D10 sin usar), SoftwareSerial no. Editado a mano y exportado |
| RF-16 | **Corregido** | Nota de `control.kicad_sch`: 76 nominales, 74,7 con 7,35 V, calibración en 2 puntos a 75 |
| RF-17 | **Corregido** | Los 6 `.kicad_sch` con fecha 2026-11-20 y revisión 2 |
| RF-18 | **Corregido** | Los dos textos del neumático partidos en más líneas; verificado en el PDF |
| RF-19 | **Corregido** | F1: 0,817 con el alivio en 0,865; 13 + 7 chequeos; fila de `dimensionado/` |
| RF-20 | **Corregido** | `neumatica_calculos.py` (D-065, "Plím + 2 durante 3 ticks"; D-064 en lugar de D-021) y notas en D-053 |
| RF-21 | **Corregido** | Registro: D-018, D-022, D-023 y D-025 a D-029 "Comunicada… el 17/11 (§…)"; D-015, D-021, D-030, D-052 citan IA-021, y D-040, D-041, D-045 citan IA-018 |
| RF-22 | **Corregido** | N sección 9 con columna de estado y la fila de D-069 |
| RF-23 | **Corregido** | N07: cifras de F1 (22,3 L/min, ≥ 80, 119,1/123,7), Gas 1d "No", Mon 1d solo `PAW_BAJA`, alivio con el modelo del banco aclarado, aspiración cerrada con D-069 y matriz completa (§7) |
| RF-24 | **Corregido** | N y E 12.3 explican la variante VX2□4 de vacío medio (cuerpo de latón) frente a la VX210 |
| RF-25 | **Corregido** | 9/16"-18 UNF, X7R e IEC 60601-1-8 marcados como **supuesto** o "a confirmar" en N, E y la nota del esquema |
| RF-26 | **Corregido en lo que toca a este carril** | Simulaciones del piloto, el conversor y el apagado suave copiadas a `OBL2 - Entrega/ltspice/esquema/` (sin `.raw`); los dos PDF de traspaso iguales en las dos carpetas; lista explícita de qué va y qué no va en el zip en N00. El zip se arma en la fase 10 |
| RF-27 | **Corregido** | N05: comandos con un segundo juego de sensores (recalibrado), con `--escenarios` y con `--sin-procesamiento`; `Diseño/escenarios_variantes.json` con 4 pacientes inventados, cargado sin errores con `cargar_externos` del banco |
| RF-28 | **Necesita al grupo** | Confirmar `GRUPO-A-C-O` (D-023) antes de congelar el firmware (N00) |
| RF-29 | **Corregido** | Nota en D-001 con la página de GOV.UK; el cambio a Vigente lo decide el grupo |
| RF-30 | **Corregido** | N07 §7.5 destaca el margen de 0,1 % y la dependencia de la réplica del RC en el firmware |

**Pendiente del grupo, en orden:** (1) mandar los dos PDF de traspaso y pedir confirmación (RF-05); (2) lectura cruzada y "Revisada por" (RF-12); (3) confirmar el identificador del grupo (RF-28).
