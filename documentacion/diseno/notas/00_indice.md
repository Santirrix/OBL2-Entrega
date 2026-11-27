# Carril de diseño y documentación — índice

Notas de trabajo, **fuera de la entrega**. Reúnen lo que dicen los documentos del docente sobre las tareas de este carril, ordenado según el roadmap del grupo.

**Fuentes** (las citas usan estas abreviaturas):

- **[C]**: consigna, `Obligatorio 2 - 2026-11 - Fundamentos de Ingeniería Biomedica.pdf`. La Opción A ocupa las páginas 5 a 12.
- **[M]**: `manual_diseno_banco_pruebas.pdf`, RE-MDB-001 v1.1. Es normativo para el banco.
- **[B]**: código del banco en `banco_pruebas_estudiantes/banco_pruebas/`. De ahí salen los números exactos del modelo. Se lee, no se modifica.
- **[R]**: roadmap del grupo, "Roadmap — Obligatorio 2, Opción A", doc de claude.ai del 13/11/2026.
- **[S]**: `Diseño/RMVS001_v4.pdf`, la especificación RMVS001 de la MHRA, versión 4.0 del 10/04/2020. La consiguió el grupo, no la entregó el docente.
- Lo marcado **(derivado)** es un cálculo o una inferencia mía a partir de esas fuentes, no texto del docente. Hay que verificarlo antes de pasarlo al informe.

## Tus fases según el roadmap [R]

> "Carril diseño y documentación: fases 1, 8 y 9. La fase 1 destraba al banco, que no arranca sin equipo.json."

| Fase | Fechas [R] | Qué produce | Notas |
|---|---|---|---|
| **1 — Diseño clínico y neumático** | 17 y 18 nov | Rangos de los 6 parámetros, estrategia protectora, `equipo.json` definitivo, `dimensionado/dimensionado.py` (hasta el 20/11 en `calibracion/`), sección del informe | [02_fase1_diseno_clinico_neumatico.md](02_fase1_diseno_clinico_neumatico.md) |
| **8 — Acondicionamiento, esquema neumático y materiales** | 18 al 26 nov, en paralelo | Tabla por señal, amplificador de la celda de O2, LTspice, esquema eléctrico general, esquema neumático, lista de materiales | [03_fase8_acondicionamiento_ltspice.md](03_fase8_acondicionamiento_ltspice.md), [04_fase8_esquema_neumatico_y_materiales.md](04_fase8_esquema_neumatico_y_materiales.md) |
| **9 — Resultados, RMVS001 e informe** | 27 al 30 nov | Corridas finales, gráficas, tablas, análisis por escenario, matriz RMVS001, alcance y limitaciones, IA, informe completo | [05_fase9_resultados_rmvs.md](05_fase9_resultados_rmvs.md), [01_informe_tecnico.md](01_informe_tecnico.md) |
| 10 — Entrega y defensa (compartida) | 1 y 2 dic | Paquete único, subida con margen el 1/12, ensayo de la defensa | Este archivo, sección "Entrega" |
| RMVS001 (transversal) | Fases 1 y 9 | Rangos mínimos, criterios de ensayo y matriz de cumplimiento | [07_rmvs001.md](07_rmvs001.md) |

En el informe también entran secciones que producen los otros carriles: calibraciones (fase 3), protocolo (fase 6), firmware y alarmas (fases 2, 4 y 5) e integración (fase 7). Qué tenés que recibir de cada uno está en [06_interfaces_otros_carriles.md](06_interfaces_otros_carriles.md).

### Dependencias que te afectan [R]

- **`equipo.json` destraba al firmware.** El banco no arranca sin los ocho valores. La fase 0 usa uno provisional, que vos reemplazás en la fase 1.
- **La ganancia de la celda de O2 (fase 8) vuelve al firmware.** La capa de sensores usa una ganancia provisional hasta que la pasás. Después hay que recalibrar la celda.
- **RMVS001 se necesita ya en la fase 1**, no recién en la 9. El roadmap dice: "Tomar como piso los rangos que exige RMVS001 y anotar el requisito de origen de cada uno." Las metas numéricas de la fase 4 también salen de ahí. La versión 4.0 ya está en `Diseño/`. Sus rangos y criterios están resumidos en [07_rmvs001.md](07_rmvs001.md).
- La fase 9 empieza recién cuando cierra la integración (26 y 27 nov) [R].

### Reglas del roadmap que aplican a tu carril [R]

1. **Nada ajustado a los casos publicados.** La evaluación usa otros pacientes, otros tiempos y otro juego de sensores [M §6.5]. Los rangos y el dimensionado tienen que cubrir pacientes no publicados.
2. **Cada decisión se entiende y se anota.** Lleven un registro de decisiones y de uso de IA (herramienta, para qué, qué se verificó).
3. **El informe se escribe a medida.** Cada fase deja redactada su sección, con cálculos, figuras y archivos que la respaldan.

## Entregables de la consigna [C p.11-12; R "Entregables y riesgos"]

| Entregable | Fase [R] | Tu rol | Carpeta en `OBL2 - Entrega/` |
|---|---|---|---|
| Informe técnico con justificación clínica y de ingeniería | 1 a 9, cierre en la 9 | **Lo armás y lo cerrás** | `informe/` |
| Esquema neumático | 8 | **Lo hacés** (hecho el 19/11; D-050 a D-059 confirmadas el 23/11) | `informe/esquema_neumatico/` |
| Esquema eléctrico general (lo pide el roadmap [R], no la consigna) | 8 | **Lo hacés** (hecho el 19/11; corregido el 20/11 por la revisión de la fase 8) | `informe/esquema_electrico/` |
| Simulación LTspice del acondicionamiento | 8 | **La hacés** | `ltspice/` |
| Lista de materiales | 8 | **La hacés** (electrónica y neumática el 19/11; plazos y precios "A cotizar" agregados el 20/11; falta unirlas) | `informe/` (anexo). Fuentes: `Diseño/fase8_esquema_electrico.md` §12 y `Diseño/fase8_esquema_neumatico.md` §8 |
| Resultados con el paciente virtual y matriz RMVS001 | 9 | **Los hacés** | `resultados/`, `informe/` |
| Firmware y log de eventos del banco | 2 a 5, logs finales en la 9 | Usás los logs | `firmware/`, `resultados/` |
| App de procesamiento y log de integración | 6 y 7 | Lo describís en el informe | `procesamiento/`, `resultados/integracion/` |
| Especificación del protocolo | 6 | Revisás que esté y la integrás al paquete | — |
| Procedimientos de calibración (flujo, celda, flujo por línea) | 3 | Revisás que cumplan la consigna y los integrás al paquete | `calibracion/` (vacía: los procedimientos no existen todavía, RF-03) |
| Scripts de dimensionado y de verificación con el simulador del banco | 1 | Los hacés (hechos) | `dimensionado/` |

## Entrega [C p.1, p.4; R fase 10]

- **02/12/2026 hasta las 21:00** en gestion.ort.edu.uy. El roadmap apunta a subir el **martes 1/12**. Ante problemas técnicos hay que avisar a la coordinación antes de las 20:00 del día de entrega.
- Se sube **un único archivo** pdf, zip o rar de **40 MB como máximo**. Los documentos de texto van **en PDF** dentro del zip o rar.
- Contenido del paquete [R]:
  - informe en PDF, esquema neumático y archivos de LTspice
  - firmware, aplicación y especificación del protocolo
  - procedimientos de calibración y lista de materiales
  - `equipo.json`
  - logs del banco y de integración
  - matriz RMVS001
- Si los logs pesan mucho, incluir solo los de las corridas finales y comprimir [R].
- **Armar el zip con una lista explícita** (20/11, RF-26). `OBL2 - Entrega/` es la carpeta de trabajo, no el zip: hoy pesa ~18 MB y una corrida de 300 s genera ~11 MB de JSONL.
  - **Va:** `informe/` en PDF (informe, matriz RMVS, lista de materiales unificada, protocolo, procedimientos de calibración); los dos esquemas (`.kicad_sch`, `.kicad_pro`, PDF y SVG); `ltspice/` (`.asc`, `.cir`, `.lib` y gráficas, también `ltspice/esquema/` con el piloto y el conversor); `firmware/`; `procesamiento/`; `dimensionado/`; `calibracion/`; `equipo.json`; `resultados/` con los logs finales comprimidos.
  - **No va:** `banco_pruebas_estudiantes/` (es del docente; tiene una salida de GRUPO0); `Fase1_para_carril_*.pdf` (traspasos internos entre carriles); `esquema_electrico-backups/` y los `*.kicad_prl`; `__pycache__/`; los `.md` (se pasan a PDF); `erc.rpt` y `.net` (salvo que se quieran como evidencia).
  - Antes de subir: abrir el zip en otra carpeta, revisar que pese ≤ 40 MB y que los PDF se lean.
- La **defensa es obligatoria y eliminatoria**. El **parcial pregunta por el obligatorio**. Si hay dudas de autoría o de uso de IA, el docente puede convocar una defensa individual [C p.1, p.12].
- Puntaje máximo 40, mínimo 10.

## Pendientes del grupo (de `Diseño/revision_final.md`, 20/11)

No los puede cerrar la IA: necesitan a los integrantes o a otro carril.

- ~~Confirmar las decisiones en Propuesta~~ (RF-14): **hecho el 23/11**. Santiago confirmó D-001, D-050, D-051, D-053 a D-056, D-058, D-059, D-067 y D-068 (D-069 la decidió él mismo) y pidió borrar D-070: la velocidad del enlace la define el carril de procesamiento. D-011 y D-031 siguen esperando al procesamiento.
- **Lectura cruzada** (RF-12): los otros dos integrantes leen el registro y completan "Revisada por", al menos en D-008 a D-029 y D-040 a D-069. Pedir sus entradas de uso de IA para la parte 2.
- **Identificador del grupo** (RF-28): confirmar `GRUPO-A-C-O` (D-023, provisorio) y que coincida con la constante `GRUPO` del firmware antes de congelarlo.
- **Mandar los PDF de traspaso** actualizados el 23/11 (RF-05): `Diseño/Fase1_para_carril_firmware.pdf` (reescrito el 23/11: novedades al principio; control R1–R7 con la compensación de PEEP; tabla de alarmas; seguridad del equipo; pines como sugerencia) y `Diseño/Fase1_para_carril_procesamiento.pdf` (alarmas, enlace físico con pines sugeridos; la velocidad la eligen ellos), y pedir confirmación de lectura.
- **Otros carriles** (RF-01 a RF-03): firmware y log del banco; app de procesamiento, protocolo y log de integración; los tres procedimientos de calibración.
- **Fase 9** (RF-04): informe, matriz RMVS final (borrador completo en [07_rmvs001.md](07_rmvs001.md) §7), lista de materiales unificada, alcance y limitaciones, previsión para IA y declaración de IA.

## Lista de control del carril

**Fase 1 (17 y 18 nov)** — cerrada: D-002 a D-032, `Diseño/fase1_diseno.md`, revisada en `Diseño/revision_fase1.md` (marcado el 20/11)
- [x] Conseguir RMVS001 (v4.0, en `Diseño/`)
- [x] Pasar los rangos de RMVS001 a la tabla de parámetros (ver [07_rmvs001.md](07_rmvs001.md), sección 1)
- [x] Rangos, paso y valor por defecto de Vt, f, I:E, PEEP, Plím y FiO2, con el requisito de origen de cada uno
- [x] Estrategia protectora escrita (peso ideal, mL/kg, meseta, PEEP, tiempos)
- [x] Demandas extremas: volumen minuto máximo y flujo inspiratorio máximo
- [x] Reguladores, oídos, reservorio, orificio inspiratorio, presión máxima de piloto y alivios
- [x] `dimensionado.py` (copia de `Diseño/dimensionado.py`, con `verificacion_banco.py`, en `OBL2 - Entrega/dimensionado/`; se movieron desde `calibracion/` el 20/11, RF-03, porque esa carpeta es para los procedimientos de la fase 3)
- [x] `equipo.json` definitivo con el nombre del grupo, y verificar que el banco arranca (D-023: el identificador del grupo es provisorio; verificado con `Equipo.desde_archivo` y con el simulador del banco, no con el Arduino)
- [x] Sección del informe: tabla con parámetro, valor, cálculo y justificación (borrador en `Diseño/fase1_diseno.md`)

**Fase 8 (18 al 26 nov)**
- [x] Tabla por señal (rango físico, salida, rango en el ADC, resolución, ruido) — `Diseño/fase8_diseno.md` §1
- [x] Decidir qué señales llevan etapa propia — D-033 a D-039
- [x] Amplificador y filtro de la celda de O2 — D-035 a D-037. No se construye: los pines de la celda quedan como procedimiento, y no hay operacional local
- [x] LTspice: ganancia, respuesta en frecuencia, extremos y tolerancias, con gráficas — `OBL2 - Entrega/ltspice/` y `ltspice/graficas/`
- [x] Pasar la ganancia final al carril de firmware — sección 8 de `Fase1_para_carril_firmware.pdf` (17/11); falta que el carril confirme
- [x] Esquema eléctrico general: válvulas, PWM del piloto, buzzer, red presente, respaldo y enlace con la RPi, incluida la adaptación de niveles — `OBL2 - Entrega/informe/esquema_electrico/` (KiCad + PDF) y `Diseño/fase8_esquema_electrico.md` (19/11). ERC limpio; piloto y conversor de nivel simulados. D-040 a D-049 vigentes (confirmadas el 19/11). Corregido el 20/11 por `Diseño/revision_fase8.md`: apagado suave (D-060), símbolos y masa de la RPi, AltSoftSerial (D-061) y buzzer después del watchdog (D-062), Vigentes (confirmadas el 20/11)
- [x] Esquema neumático con simbología normalizada y presiones, diámetros y flujos anotados — `OBL2 - Entrega/informe/esquema_neumatico/` (KiCad 9 ISO 1219-1, PDF y SVG) y `Diseño/fase8_esquema_neumatico.md` (19/11; revisado con la hoja DS6013, y el 20/11 con las válvulas SMC VX214 de plaza como principales). D-050 a D-059 confirmadas por Santiago el 23/11
- [x] Procedimiento de limpieza para servicio con O2 (PL-O2-01, basado en AIGA 012/19 = CGA G-4.1) — `Diseño/fase8_esquema_neumatico.md` §4
- [ ] Lista de materiales con proveedor, precio, plazo, alternativa de los críticos y compatibilidad con O2 — electrónica (`fase8_esquema_electrico.md` §12) y neumática (`fase8_esquema_neumatico.md` §8) hechas el 19/11. Falta unirlas en el anexo del informe. Los alivios quedaron resueltos el 20/11: RV1 Generant VRV en 0,865 bar ±5 % (D-063) y RV2 Circle Seal serie 500 en 76 cmH2O ±5 % (D-064), con `equipo.json` actualizado; la prueba del termo pasa a 1,6 bar (D-066). Plazos (**supuesto** por tipo de proveedor) y "A cotizar" agregados el 20/11

**Fase 9 (27 al 30 nov)**
- [ ] Corridas finales guardadas en `resultados/` con el comando usado
- [ ] Gráficas y tablas
- [ ] Análisis por escenario, con al menos una modificación de diseño en cada uno
- [ ] Efecto de la resolución de 10 ms, con números medidos
- [ ] Matriz RMVS001 (borrador completo en [07_rmvs001.md](07_rmvs001.md) §7, del 20/11; falta completarla con las corridas del firmware)
- [ ] Alcance y limitaciones
- [ ] Previsión para IA
- [ ] Declaración de uso de IA
- [ ] Lectura cruzada del informe por los tres integrantes
