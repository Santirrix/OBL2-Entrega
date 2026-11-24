# Análisis del repositorio OBL2-Entrega

Estado al 24/11/2026 a la noche · remoto `Santirrix/OBL2-Entrega` · después de `git fetch --prune`.

**Proyecto:** Obligatorio 2, Opción A de Fundamentos de Ingeniería Biomédica (ORT Uruguay, 2026). Es un ventilador mecánico: un Arduino Uno hace el control, una Raspberry Pi hace el procesamiento y un banco de pruebas en Python simula la neumática, los sensores y el paciente. Grupo: `GRUPO-A-C-O`.

## 1. Ramas

| Rama | Último commit | Autor | Estado |
|---|---|---|---|
| `main` | `54b0988` Agrega el informe en LaTeX (24/11) | Mateo-Opertti | Diseño (fases 1 y 8) y el informe en LaTeX |
| `origin/procesamiento/base` | `8097b2d` (24/11) | Mateo-Opertti | **Procesamiento (RPi). No está mergeada a main.** |
| `origin/firmware/fase2-base-modular` | `b459e6d` (18/11) | agustinacro | Ya incluida en fase3 |
| `origin/firmware/fase3-calibraciones` | `79d369c` (19/11) | agustinacro | Ya incluida en fase4 |
| `origin/firmware/fase4-control` | `5778512` (20/11) | agustinacro | **Punta del firmware. No está mergeada a main.** |

```
7c93265 ─ 8de510a ─ 1a60bba (Fase 1) ─ b6f8b25 (Fase 8) ─┬─ 54b0988 (informe LaTeX)              ← main
                          │                              └─ ecc9af1 ─ … ─ 8097b2d (18 commits)   ← procesamiento/base
                          └─ ab5df7b ─ 52e6cd8 ─ b459e6d ─ f4d4505 ─ 79d369c ─ 5778512           ← firmware/*
                                                 (fase2)             (fase3)   (fase4)
```

- Las tres ramas de firmware son **una sola línea apilada**. Cada una contiene a la anterior, así que alcanza con mergear `fase4-control`.
- `procesamiento/base` sale de la fase 8. El zip del informe está en las dos ramas: `54b0988` en main es una copia de `4706212`, con el mismo archivo.
- `git merge-tree` da **merge limpio, sin conflictos**, tanto para main + `fase4-control` como para main + `procesamiento/base`.
- Ramas locales: `main` y `procesamiento/base`. Las de firmware existen solo en el remoto.
- No hay tags. Tamaño del pack: ~23 MiB.

## 2. Historial

| Commit | Fecha | Qué hace |
|---|---|---|
| `7c93265` | 16/11 | Crea la estructura de carpetas (`calibracion/`, `firmware/`, `informe/`, `ltspice/`, `procesamiento/`, `resultados/`) y el `.gitignore` |
| `8de510a` | 16/11 | Hace que `*.log` se ignore solo dentro de `ltspice/` |
| `1a60bba` | 16/11 | **Fase 1:** agrega `equipo.json`, el banco docente (`banco_pruebas_estudiantes/`), `dimensionado.py`, `verificacion_banco.py` y los PDF "Fase1_para_carril_*" |
| `ab5df7b`, `52e6cd8` | 17/11 | Agrega el firmware base modular y las pruebas C++ del parser y la sesión |
| `b459e6d` | 18/11 | **Fase 2:** watchdog, diagnóstico, supervisión, ensayo UART por SoftwareSerial (D8/D9, 38400 baudios) y simulación en Wokwi |
| `f4d4505` | 19/11 | **Fase 3:** calibraciones (jeringa/flujo, celda de O2, mezclador) con los juegos `lote01` y `prueba02`, y compensaciones de presión y densidad. Firmware 0.8 |
| `79d369c` | 19/11 | Validación final de las constantes de `prueba02` |
| `5778512` | 20/11 | **Fase 4:** control respiratorio (firmware `0.9-control-aj4`), con matriz Wokwi de 6 corridas de 300 s, precisión por ciclo y saturación inyectada |
| `b6f8b25` | 23/11 | **Fase 8:** esquemas eléctrico y neumático en KiCad, simulaciones LTspice (acondicionamiento MPX y O2, apagado suave, conversor de nivel, piloto PWM) y gráficas. Mueve `calibracion/dimensionado.py` a `dimensionado/`, ajusta `equipo.json` y actualiza los PDF |
| `ecc9af1` … `8097b2d` | 24/11 | **Procesamiento** (18 commits en `procesamiento/base`): parser de tramas, validación de parámetros, cálculos de pantalla, alarmas, enlace y Arduino falso, pinout, log, sonido, interfaz, informe en LaTeX y documentación |
| `54b0988` | 24/11 | Agrega a main `informe/informe_latex.zip`: el informe en LaTeX con el PDF compilado |

## 3. Carriles y personas

| Carril | Responsable | Dónde | Estado |
|---|---|---|---|
| Diseño y documentación | Santiago (Santirrix) | `main`: `dimensionado/`, `informe/`, `ltspice/`, PDF | Fases 1 y 8 hechas |
| Firmware (Arduino) | Agustina (agustinacro), con Codex | ramas `firmware/*` | Fases 2–4 cerradas en simulación; la fase 5 (alarmas) todavía no está en git |
| Procesamiento (RPi) | Mateo (Mateo-Opertti) | rama `procesamiento/base`: `procesamiento/` | Protocolo, log, lógica de pantalla, interfaz y sonido hechos y probados con corridas grabadas del firmware (75 pruebas). Falta el enlace real (fase 6), que depende del protocolo con firmware |

## 4. Datos clave del diseño

**`equipo.json`** (en `main`)

- Reguladores: 2,5 bar
- Oídos de aire y O2: 1,7 mm
- Reservorio: 1,0 L, con alivio a 0,865 bar
- Orificio inspiratorio: 2,75 mm
- Piloto: 75 cmH2O como máximo
- Alivio del circuito: 76 cmH2O

**Parámetros (trama P)**

| Parámetro | Rango | Por defecto |
|---|---|---|
| Vt | 100–600 mL | 400 mL |
| Frecuencia | 6–30 rpm | 20 rpm |
| I:E | 1:1 a 1:3 | 1:2 |
| PEEP | 5–20 cmH2O | 15 cmH2O |
| Plím | 15–70 cmH2O | 35 cmH2O |
| FiO2 | 21–100 % | 100 % |

**Metas RMVS001 para la fase 4**

- Vt de 400 ± 10 mL
- VTe con un error de ±(4 + 15 %) mL
- Presión con un error de ±(2 + 4 %) cmH2O
- FiO2 con un error de ±5 %
- Pico ≤ Plím
- **Alarma de desconexión en ≤ 3 s**
- PEEP ≥ 5 cmH2O durante una aspiración cerrada

**Pines sugeridos (PDF de firmware, sección 9)**

| Pin | Uso |
|---|---|
| A0 / A1 / A2 | O2 / Paw / reservorio |
| A3 | Batería |
| A4 / A5 | SDP810 (I2C) |
| D2 | Red presente |
| D3 | Piloto PWM (timer2) |
| D4 / D5 / D6 | V_O2 / V_AIRE / V_INSP |
| D7 | Buzzer |
| D8 / D9 | UART hacia la RPi |
| D11 | Interruptor |
| D12 | Riel de 24 V |
| D13 | Retención de la alimentación |

El pinout completo, con los pines de la Raspberry Pi, está en `procesamiento/PINOUT.md`.

**Banco:** `python banco.py --puerto COMx --equipo equipo.json --escenario sano|sdra|epoc [--sensores lote01] [--modo jeringa|calibracion_o2] [--rapido]`. Trabaja a 250000 baudios, con ticks de 10 ms y telemetría a 25 Hz.

## 5. Resultados de la fase 4 (en la rama fase4)

| Caso | VT real (mL) | Pico máx. (cmH2O) | Plazos vencidos |
|---|---|---|---|
| sano (400 mL) | 399,2–403,0 | 30,5 | 0 |
| sdra (300 mL) | 292,5–308,4 | 33,5 | 1 |
| epoc (400 mL) | 406,8–409,2 | 32,5 | 0 |
| adicional1 (400 mL) | 394,4–397,5 | 29,3 | 0 |
| adicional2 (400 mL) | 393,0–409,9 | 32,9 | 4 |
| limitado por presión (400 mL) | 241,3–244,1 | 34,6 (con Plím = 35) | 2 |

Se aprobaron 464 ciclos en VTe, pico y meseta. Los errores máximos fueron 7,5 mL en VTe, 0,185 cmH2O en el pico y 0,512 cmH2O en la meseta. Todo es simulación con `--rapido`: no prueba los tiempos en un Arduino físico.

## 6. Problemas y discrepancias

1. **El firmware no está en main.** Hace falta mergear `firmware/fase4-control`. No hay conflictos.
2. **UART:** el firmware usa `SoftwareSerial`, pero el PDF del 23/11 recomienda `AltSoftSerial`. Según el PDF, SoftwareSerial bloquea interrupciones y puede perder tramas S.
3. **Desfase de diseño:** la rama de firmware sigue con el `equipo.json` viejo (alivios en 0,85 bar y 78 cmH2O). Con el merge se resuelve.
4. Las reglas R1–R7 del PDF actualizado (R6, la compensación de PEEP, es nueva) y las alarmas de la fase 5 (PAW_ALTA/BAJA, PEEP_BAJA, APNEA, GAS_FALLA, ALIM_FALLA, V_INSP trabada, apagado suave, riel de 24 V) **todavía no están implementadas**.
5. `firmware/README.md` en fase4 está desactualizado: describe la versión 0.8, aunque el código es la 0.9-control-aj4.
6. `firmware/simulacion/wokwi.toml` apunta a una carpeta de build local (`arduino_build_196666`), así que no se puede reproducir en otra máquina.
7. **Exceso de peso en el repo:**
   - Un VCD de 1,5 millones de líneas (`resultados/uart041_on_300s_reintento/`).
   - Cientos de miles de líneas de JSONL y CSV en las ramas de firmware.
   - Cinco zip de respaldo de KiCad en main (`*-backups/`). Convendría agregar `*-backups/` al `.gitignore`.
   - El zip del informe (~5 MB). Es el mismo archivo en main y en `procesamiento/base`, así que se guarda una sola vez.
8. Evidencia duplicada entre `docs/evidencias/` y `resultados/`. También hay archivos sueltos en la raíz de fase4 (`escenarios_fase4.json`, `manifest_*.json`).
9. `docs/avances/cierre-fase2-2026-11-18.md` dice "Responsable de firmware: Agustín", pero es **Agustina**.
10. El PDF menciona `Diseño/registro_decisiones_ia.md` y `Diseño/escenarios_variantes.json`, pero **no están en el repo**.
11. **El enlace con la RPi todavía no tiene protocolo:** el firmware solo manda por D9 un ensayo de 4 bytes y no lee nada de la RPi. La propuesta para la fase 6 está en `procesamiento/PROTOCOLO_RPI.md`. Mientras tanto, la interfaz valida los cambios de parámetros pero no los manda.

## 7. Próximos pasos sugeridos

1. Mergear `origin/firmware/fase4-control` a `main` por PR y después borrar las ramas fase2 y fase3, que ya quedan contenidas.
2. Fase 5 del firmware: alarmas, con detección de desconexión en ≤ 3 s, más R6 y las protecciones de la sección 8.
3. Pasar de SoftwareSerial a AltSoftSerial, o justificar por qué se mantiene.
4. Acordar el protocolo de la fase 6 entre firmware y procesamiento (`procesamiento/PROTOCOLO_RPI.md`) y probar la interfaz con el Uno y la RPi reales.
5. Mergear `procesamiento/base` a `main` por PR cuando el grupo la revise.
6. Limpiar el `.gitignore`: agregar los respaldos de KiCad y los VCD, y evaluar Git LFS o comprimir las evidencias.
