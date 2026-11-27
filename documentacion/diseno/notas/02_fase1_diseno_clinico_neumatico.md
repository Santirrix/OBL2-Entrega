# Fase 1 — Diseño clínico y neumático (17 y 18 nov)

**Objetivo [R]:** fijar los rangos de ventilación y, a partir de ellos, los ocho valores de `equipo.json`, cada uno con su cálculo.

**Listo cuando [R]:** el banco arranca con el `equipo.json` definitivo y cada valor tiene un cálculo que cualquier integrante puede explicar.

---

## 1. Rangos de los seis parámetros

- El operador ajusta **volumen corriente, frecuencia, I:E, PEEP, límite de presión pico y FiO2** [C p.5].
- Para cada uno hay que definir rango, paso y valor por defecto. El piso son **los rangos de RMVS001**, anotando el requisito de origen [R].
- RMVS001 v4.0 [S] fija estos mínimos. El detalle está en [07_rmvs001.md](07_rmvs001.md).

| Parámetro | RMVS001 (Must) | RMVS001 (Should / Could) | Valor por defecto según el etiquetado [S App. B] |
|---|---|---|---|
| Vt | Al menos un ajuste de 400 ± 10 mL | Should: 350 y 450. Could: 250–600 en pasos de 50, o hasta 800 | 400 mL |
| Frecuencia | 10–30 rpm en pasos de 2 | — | 20 rpm |
| I:E | 1:2 por defecto | Could: 1:1 a 1:3 | 1:2 |
| PEEP | 5–20 cmH2O en pasos de 5 | — | 15 cmH2O |
| Límite de presión (VCV) | Al menos 15–40 cmH2O en pasos ≤ 5. Meseta limitada a 35 por defecto, hasta 70 con acción positiva | Should: pico ≤ meseta + 2 | 35 cmH2O (meseta) |
| FiO2 | Ofrecer 50–60 % y 90–100 % | Should: 30–100 % en pasos de 10 | 90–100 % |
| Alivio mecánico | Válvula que abre a 80 cmH2O | — | — |

- Unidades y codificación que impone el protocolo del banco en la trama P [M §4.6]:

| Parámetro | Campo P | Codificación |
|---|---|---|
| Volumen corriente | `vt_ml` | mL, entero |
| Frecuencia | `fr_x10` | resp/min × 10 |
| I:E | `ie_x10` | parte espiratoria × 10 (20 = 1:2,0) |
| PEEP | `peep_x10` | cmH2O × 10 |
| Límite de presión | `plim_x10` | cmH2O × 10 |
| FiO2 | `fio2_pct` | %, entero |

- **(derivado)** La I:E se expresa siempre como 1:x. Con este formato no se puede representar una I:E invertida (por ejemplo 2:1).
- El ejemplo del manual usa 420 mL, 20 rpm, 1:2, PEEP 8, límite 35 y FiO2 60 % [M §4.8]. Es solo un ejemplo del protocolo, no una recomendación clínica.

## 2. Estrategia protectora [C p.6; R]

La consigna pide justificar en términos clínicos los rangos de Vt según **peso ideal**, PEEP, límites de presión **pico y meseta** y tiempos inspiratorio y espiratorio "adecuados al paciente asignado".

El roadmap propone lo siguiente. **No viene de los documentos del docente**, así que hay que citarlo con una referencia clínica en el informe:

- Peso ideal: hombre 50 + 0,91·(talla − 152,4) kg; mujer 45,5 + 0,91·(talla − 152,4) kg. Es la misma fórmula que usa el banco [B simulacion.py, `Paciente.peso_ideal`].
- Vt de 6 a 8 mL/kg en general y de 4 a 6 mL/kg en SDRA.
- Meseta ≤ 30 cmH2O.
- PEEP y tiempos según la patología.

| Escenario | Paciente | R | C | Peso ideal | τ = R·C (derivado) | Vt 6–8 mL/kg (derivado) | Vt 4–6 mL/kg (derivado) |
|---|---|---|---|---|---|---|---|
| sano | H 175 cm | 5 | 50 | 70,6 kg | 0,25 s | 424–565 mL | — |
| sdra | M 165 cm | 10 | 20 | 57,0 kg | 0,20 s | — | 228–342 mL |
| epoc | H 170 cm | 25 | 60 | 66,0 kg | 1,50 s | 396–528 mL | — |

R en cmH2O/(L/s), C en mL/cmH2O.

**(derivado)** Cuentas de un compartimiento útiles para la justificación:

- Meseta ≈ PEEP + Vt/C. En sdra, 300 mL / 20 = 15 cmH2O de driving pressure.
- Pico ≈ meseta + R·flujo inspiratorio. En epoc, a 0,5 L/s el término resistivo agrega 12,5 cmH2O.
- La espiración pasiva necesita 3 a 5 τ. En epoc son 4,5 a 7,5 s, así que la I:E y la frecuencia mandan sobre la auto-PEEP.
- La válvula espiratoria del banco suma unos **5 cmH2O/(L/s)** en serie durante la espiración [M §3.1; B `R_ESPIRATORIA`]. τ espiratorio real ≈ (R_paciente + 5)·C.

## 3. Demandas extremas [R]

- **Volumen minuto máximo** = Vt máx × f máx.
- **Flujo inspiratorio máximo** = Vt máx / Ti mínimo, con Ti = 60/f · 1/(1 + x) para una I:E de 1:x.
- De ahí salen los oídos y el orificio inspiratorio.
- **Cada línea sola debe cubrir el volumen minuto máximo**, porque a FiO2 21 % o 100 % trabaja una sola [R].
- **(derivado)** Hay que sumar el consumo de la propia válvula de alivio si el reservorio la alcanza. El informe del banco también reporta el consumo medio de aire y O2 en L/min.

## 4. Los ocho valores de `equipo.json` [M §5; B simulacion.py]

El banco **no tiene valores por defecto**: no arranca si falta alguno o si alguno no es un número > 0. `alivio_circuito_cmh2o` puede quedar en `null`.

| Parámetro | Unidad | Qué es | Qué lo limita |
|---|---|---|---|
| `regulador_aire_bar` | bar manom. | Presión de salida del regulador de aire | Si la red cae por debajo, entrega la presión de red [M §3.1]. Red de 3,5 bar en los escenarios publicados |
| `regulador_o2_bar` | bar manom. | Ídem para O2 | Ídem |
| `oido_aire_mm` | mm | Diámetro del oído de aire | Cd = 0,8. Flujo compresible estrangulado o subsónico [M §3.1] |
| `oido_o2_mm` | mm | Diámetro del oído de O2 | A igual orificio y presión, el O2 pasa algo menos que el aire [M §3.1] |
| `volumen_reservorio_l` | L | Volumen interno del reservorio | La consigna sugiere "al menos un litro" [C p.7] |
| `alivio_reservorio_bar` | bar manom. | Apertura del alivio del reservorio | Por encima de la presión de trabajo y por debajo de lo que soporta el recipiente [R] |
| `orificio_inspiratorio_mm` | mm | Diámetro equivalente de V_INSP | El flujo baja a medida que el reservorio se vacía [M §3.1] |
| `presion_max_piloto_cmh2o` | cmH2O | Presión piloto con PWM 255 | Tiene que ser mayor que el límite de presión más alto, y lo más baja posible porque la resolución de la PEEP es Pmáx/255 [R] |
| `alivio_circuito_cmh2o` | cmH2O o null | Alivio mecánico opcional del circuito | Para el banco es opcional, pero RMVS001 exige (Must) una válvula mecánica que abra a **80 cmH2O** [S Vent. 3d] |

### Constantes fijas del modelo [B simulacion.py, constantes.py]

Estas constantes no las elige el grupo, pero sirven para dimensionar:

| Constante | Valor |
|---|---|
| Presión atmosférica | 101325 Pa |
| Temperatura del gas | 293,15 K, constante |
| γ (aire y O2) | 1,4 |
| Cd de todos los orificios | 0,8 |
| Relación crítica de presiones absolutas p1/p2 | **1,893**. El manual dice "aproximadamente 1,9" |
| Compliancia del circuito | 1,5 mL/cmH2O |
| Resistencia de la válvula espiratoria | 5 cmH2O/(L/s) |
| Resistencia del alivio del circuito | 1 cmH2O/(L/s) |
| Constante de tiempo de la línea piloto | 30 ms |
| Volumen de la rama inspiratoria (celda de O2) | 50 mL |
| Alivio del reservorio | Conductancia de 1·10⁻⁷ m³/(s·Pa) por encima de la presión de apertura |
| Estado inicial | El reservorio arranca **a presión atmosférica y con aire**. Por eso el informe descarta los primeros 5 ciclos |
| Red de gases | 3,5 bar en los escenarios publicados. Los escenarios externos pueden fijar otra |

La válvula espiratoria está cerrada mientras Paw ≤ presión piloto. Cuando Paw la supera, deja salir (Paw − Ppiloto)/R_esp [B]. **(derivado)** Con piloto en 255, si la presión pico supera `presion_max_piloto_cmh2o` la válvula espiratoria abre durante la inspiración y actúa como alivio.

### Tablas de apoyo (derivado, con las ecuaciones de `simulacion.py`)

Flujo por el oído en régimen estrangulado, en L/min a presión atmosférica y 20 °C, con el reservorio a 0 bar:

| d [mm] | Aire 2,0 bar | Aire 2,5 bar | Aire 3,0 bar | Aire 3,5 bar | O2 2,5 bar | O2 3,0 bar | O2 3,5 bar |
|---|---|---|---|---|---|---|---|
| 0,5 | 5,6 | 6,5 | 7,4 | 8,3 | 6,2 | 7,1 | 7,9 |
| 0,7 | 10,9 | 12,7 | 14,5 | 16,3 | 12,1 | 13,8 | 15,5 |
| 0,8 | 14,3 | 16,6 | 19,0 | 21,3 | 15,8 | 18,1 | 20,3 |
| 1,0 | 22,3 | 26,0 | 29,7 | 33,4 | 24,7 | 28,2 | 31,7 |
| 1,2 | 32,1 | 37,4 | 42,7 | 48,0 | 35,6 | 40,6 | 45,7 |
| 1,5 | 50,1 | 58,4 | 66,7 | 75,0 | 55,6 | 63,5 | 71,4 |

- Mientras el oído esté estrangulado, el flujo **no depende de la presión del reservorio**. Con aire, 1,0 mm y 3 bar da 29,7 L/min de 0 a 1,0 bar en el reservorio, y recién baja a 29,0 L/min con 1,5 bar.
- Condición de estrangulamiento: (P_reg + 1,013) / (P_res + 1,013) > 1,893, en bar. **Con el reservorio hasta 1,0 bar, el regulador tiene que estar por encima de unos 2,8 bar**, y no puede superar la red de 3,5 bar.

Flujo por el orificio inspiratorio, con aire y Paw = 20 cmH2O, en L/min:

| d [mm] | Res. 0,2 bar | 0,4 bar | 0,6 bar | 0,8 bar | 1,0 bar |
|---|---|---|---|---|---|
| 1,5 | 15 | 21 | 26 | 30 | 33 |
| 2,0 | 26 | 38 | 46 | 53 | 60 |
| 2,5 | 41 | 59 | 72 | 83 | 93 |
| 3,0 | 59 | 85 | 104 | 120 | 134 |
| 4,0 | 105 | 151 | 185 | 214 | 238 |

Con el reservorio por debajo de unos 0,9 bar el orificio trabaja subsónico, así que **el flujo depende de la presión del reservorio y de Paw**. Por eso el roadmap pide llevar el reservorio a la misma presión antes de cada inspiración.

### Restricciones cruzadas a tener en cuenta (derivado)

1. **Rango del sensor del reservorio.** El MPX5100DP mide de 0 a 100 kPa, y el banco recorta su salida en 4900 mV, o sea **unos 1,04 bar** [B sensores.py].
   - Si la banda de trabajo o el alivio quedan por encima, el firmware deja de ver la presión del reservorio.
   - Esto pesa en la elección de `alivio_reservorio_bar` y de la banda de rellenado.
2. **Caída de presión por ciclo.** ΔP_res ≈ Vt · 1 atm / V_res, isotérmica. Sacar 500 mL de 1 L son unos 0,5 bar [R].
   - Con la banda acotada por el punto 1, el reservorio mínimo sale de Vt_máx / ΔP_banda.
   - Compromiso documentado en el roadmap: un reservorio grande da flujo más parejo pero responde más lento a los cambios de FiO2.
3. **Rango del sensor de flujo.** El SDP810 satura en ±500 Pa [M §3.3].
   - Con la curva nominal del banco eso equivale a unos **127 L/min en aire y 123 L/min en O2**. La curva real de cada juego varía ±5 %.
   - El flujo inspiratorio máximo, y el pico espiratorio, tienen que quedar debajo con margen.
   - La curva nominal solo sirve para esta estimación de rango. **No se copia al firmware**: los coeficientes se obtienen calibrando.
4. **Resolución de 10 ms.** El volumen se entrega en escalones de flujo × 10 ms: 10 mL a 60 L/min [M §3.4; R]. **Un orificio más grande empeora la resolución** [R].
5. **Resolución de la PEEP.** El paso es Pmáx_piloto / 255. Con 40 cmH2O son 0,16 cmH2O por paso; con 80 cmH2O, 0,31.
6. **Eventos de gas.** `caida_o2[:bar]` y `caida_aire[:bar]` bajan la red: a 0 por defecto, o a un valor parcial. Con una caída parcial el regulador entrega la presión de red y el oído puede dejar de estar estrangulado. Esto alimenta los límites de detección de la fase 5.

## 5. Entregables de la fase [R]

- `calibracion/dimensionado.py` (o una planilla): toma los rangos y devuelve los ocho valores. Si cambia un rango se recalcula.
- `equipo.json` definitivo con el nombre del grupo, en `banco_pruebas/` para correr y una copia en la entrega.
  - El campo `grupo` aparece en el informe del banco.
  - El firmware lo repite en la trama H, que va sin comas [M §4.6].
- Sección del informe: tabla con **parámetro, valor, cálculo y justificación**.
- **Estado al 16/11:** el `equipo.json` de `banco_pruebas/` ya tiene los valores de la fase 1 y `grupo` = "GRUPO-A-C-O" (D-023), y su copia en `OBL2 - Entrega/` es idéntica. El script de dimensionado está en `Diseño/dimensionado.py`, todavía no en `calibracion/` (R-20 de `Diseño/revision_fase1.md`).
