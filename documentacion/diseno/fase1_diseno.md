# Fase 1 — Requisitos clínicos y diseño neumático

*Borrador del 16/11/2026, carril de diseño y documentación. Secciones 1 y 2 del informe técnico. Actualizado el 16/11 con las decisiones D-024 a D-032, que resuelven los hallazgos de `Diseño/revision_fase1.md`. Corregido el 16/11: el proyecto es de diseño y simulación, sin construcción, así que los pasos de fabricación y ensayo físico pasan a ser recomendaciones (sección 2.5).*

**Alcance.** El equipo se diseña y se verifica en simulación con el banco de pruebas; no se construye. Los componentes se especifican para la lista de materiales, pero no se compran, mecanizan ni ensayan.

Cada decisión remite a su entrada D-xxx de `Diseño/registro_decisiones_ia.md`, donde están las alternativas descartadas. Las cifras salen de dos scripts que cualquiera puede volver a correr (sección 2.6). Lo marcado como **supuesto** no surge de la consigna, del manual del banco, del código del banco ni de RMVS001.

---

## 1. Requisitos clínicos

### 1.1 Parámetros que ajusta el operador

El piso de cada rango es RMVS001 v4.0 (D-001). Donde el grupo lo amplía, se indica por qué.

| Parámetro | Rango | Paso | Por defecto | Origen | Decisión |
|---|---|---|---|---|---|
| Volumen corriente (Vt) | 100–600 mL | 10 mL | 400 mL | RMVS Vent 7a–c; el mínimo de 100 es una extensión | D-002, D-024 |
| Frecuencia (f) | 6–30 rpm | 1 rpm | 20 rpm | RMVS Vent 6a (10–30); el mínimo de 6 es una extensión | D-007 |
| Relación I:E | 1:1 a 1:3 | 0,5 | 1:2 | RMVS Vent 5a–b | D-004 |
| PEEP | 5–20 cmH2O | 1 cmH2O | 15 cmH2O | RMVS Vent 4a | D-005, D-006 |
| Límite de presión pico (Plím) | 15–70 cmH2O | 1 cmH2O | 35 cmH2O | RMVS Vent 3a, 3c | D-003 |
| FiO2 | 21–100 % | 1 % | 100 % | RMVS Gas 3a–c | D-005, D-006 |

- **Vt hasta 600 mL** cubre 8 mL/kg de peso predicho hasta 75 kg, y 6 mL/kg hasta 100 kg. Pasar a 800 mL (RMVS Vent 7d, Could) obligaría a un flujo medio de 96 L/min, cerca de la saturación del sensor de flujo.
- **Vt desde 100 mL.** La regla A (1.2) exige 150 mL en un pulmón de C 10 con PEEP 15, y 100 mL con PEEP 20. Un tick de `vinsp` entrega 13–16 mL, así que la resolución es de ±7 mL, dentro de un criterio propio de ±(4 + 15 %) mL (±19 mL con 100 mL; **supuesto**). Es un **supuesto**: extiende el Could de RMVS, 250–600 (D-024). *(Corregido el 20/11, RF-09 de `revision_final.md`: RMVS App. B fija ±(4 + 15 %) para la **medición** del volumen espirado, no para el volumen entregado. La única exactitud de entrega de RMVS es Vent 7a, 400 ± 10 mL.)*
- **f mínima de 6 rpm.** Así se puede respetar Te ≥ 3τ_esp en pacientes obstructivos con τ_esp de hasta 2,5 s; con un mínimo de 10 rpm solo se cubre hasta 1,5 s. El rango de RMVS queda incluido (**supuesto**: extensión por debajo de 10).
- **Plím hasta 70 cmH2O.** En volumen controlado, el pico supera a la meseta en R·flujo. Con un tope de 40, un paciente de R alta perdería volumen aunque su meseta fuera segura. Para ajustar más de 35 cmH2O hace falta una confirmación explícita en la pantalla: es la *positive decision and action* de RMVS Vent 3a. Llevar a un límite de pico lo que Vent 3a dice de la meseta es una **interpretación del grupo**.
- **Valores por defecto.** Están dentro de los que RMVS App. B pide marcar en el etiquetado: FiO2 90–100 %, 400 mL, presión **meseta** 35, PEEP 15 y 20 rpm.
  - El 100 % es una elección dentro de 90–100 %: con FiO2 100 % trabaja solo la línea de O2, sin depender del lazo del mezclador.
  - Aplicar el 35 al límite de pico es la interpretación de D-003. Consecuencia: con un Vt elegido por la regla A (meseta ≈ 30) quedan ~5 cmH2O para la caída resistiva, y con R moderada o alta el Plím de 35 recorta el Vt en cada respiración. El equipo alarma `PAW_ALTA` (D-029), y el operador tiene que subir el Plím, con confirmación (D-026).
  - La I:E 1:2 sale de Vent 5a, no de la etiqueta.
- **Pasos finos** (1 rpm, 1 cmH2O, 1 %). Contienen todos los valores de RMVS. Son resolución de ajuste, no exactitud (**supuesto**).

### 1.2 Estrategia de ventilación protectora

Son cuatro reglas generales que valen para cualquier paciente; no se ajustaron a ningún caso particular (D-009).

| Regla | Criterio | Evidencia |
|---|---|---|
| A | Meseta < 30 cmH2O; si no se cumple, se baja el Vt | ARDS Network 2000 (meseta ≤ 30, medida tras una pausa de 0,5 s); Fan 2017 (meseta < 30, recomendación fuerte); Qadir 2024 (mantiene la de 2017) |
| B | Vt de 4 a 8 mL/kg de peso predicho, empezando en 6 | ARDS Network 2000 (6 contra 12 mL/kg, mortalidad 31,0 % contra 39,8 %); Fan 2017 (4–8 mL/kg); clase 06, diap. 93 |
| C | Driving pressure (meseta − PEEP) ≤ ~15 cmH2O, como meta orientativa | Clase 06, diap. 94 |
| D | Te ≥ 3·τ_esp, con τ_esp = (R + 5)·C; si no alcanza, primero se pasa a I:E 1:3 y después se baja la f, hasta 6 (hipercapnia permisiva) | Clase 06, diap. 59–63 y 93 |

- **Orden de prioridad cuando chocan: A > B > C > D.** Sigue la solidez de la evidencia: A y B vienen de un ensayo aleatorizado, C de datos observacionales, y D se resuelve con f e I:E sin sacrificar volumen. El orden y la secuencia I:E → f son una propuesta del grupo.
- **Consecuencia.** En un pulmón muy rígido gana A y el Vt queda por debajo de 4 mL/kg. Por ejemplo, con C 10 la regla A pide 150 mL con PEEP 15 y 100 mL con PEEP 20, que el rango de D-024 permite ajustar. No es una alarma: `VT_BAJO` es volumen entregado menor que el ajustado.
- **El "+5" de τ_esp** es la resistencia de la válvula espiratoria del banco (`R_ESPIRATORIA`).
- **Peso predicho:** 50 (hombre) o 45,5 (mujer) + 0,91·(talla − 152,4), la misma fórmula del banco.
- **Qué hace el equipo con estas reglas:**
  - El firmware hace una **pausa inspiratoria** en cada ciclo para medir la meseta (regla A) y la informa en la trama R (D-013).
  - La pantalla calcula el **peso predicho y un Vt sugerido** de 6 mL/kg a partir de la talla y el sexo, acotado a 100–600 mL. El operador lo confirma o lo cambia, y el control recibe solo el Vt (D-011).
  - La **driving pressure** solo se muestra: se resalta cuando supera 15 cmH2O y no genera alarma ni cambia la ventilación (D-010).
- **Pausa adaptativa (D-013, D-027).**
  - El objetivo es 150 ms: unos 3τ del equilibrio circuito–pulmón, τ ≈ R·C_circuito, para R de hasta ~33 cmH2O/(L/s).
  - Con entrega continua (R baja), se recorta a lo que quede del Ti después de entregar el Vt. Con menos de 50 ms, ese ciclo se informa sin meseta.
  - Con entrega pulsada (R alta), el Vt se reparte en Ti − 150 ms, así que la pausa siempre es de 150 ms. Con 50 ms, la meseta medida quedaba entre 6 y 12 cmH2O por encima de la real; con 150 ms, entre 0,6 y 2,6 (D-027).
  - Una pausa corta sobreestima la meseta, que es el lado seguro.
  - Los umbrales de 150 y 50 ms son **supuestos**.

### 1.3 Envolvente de pacientes para el dimensionado

La evaluación usa pacientes no publicados y otro juego de sensores. Por eso el dimensionado **no usa** los escenarios publicados (sano, sdra, epoc) ni las desviaciones de ningún juego de sensores. Usa una grilla genérica:

- **R** = 5, 10, 15, 20, 30, 40, 50 cmH2O/(L/s). Cubre las R de los pulmones de ensayo de RMVS App. B; las condiciones de ensayo completas se verifican aparte (2.4).
- **C** = 10, 15, 20, 30, 40, 50, 60, 80, 100 mL/cmH2O. C 10 sale de RMVS App. B; el tope de 100 es un **supuesto**.
- **PEEP** = 5, 10 y 20 cmH2O.
- **Gas:** O2 puro y aire.
- **Para cada paciente, Vt y f salen de las reglas de 1.2:**
  - Vt = mín(600, C·(30 − PEEP)), por la regla A. Se descartan solo los casos con Vt < 100 mL (D-024).
  - f = mín(30, ⌊15/τ_esp⌋), que es la regla D con I:E 1:3. Si da menos de 6, se ventila con f = 6 aceptando auto-PEEP: son 27 pacientes de R y C altas, los obstructivos (D-032).
- **Resultado:** 189 pacientes, cada uno con O2 y con aire.

---

## 2. Diseño neumático

### 2.1 Demandas extremas

| Demanda | Valor | Cálculo |
|---|---|---|
| Volumen minuto que entrega el reservorio | **22,3 L/min** (a presión atmosférica) | (Vt máx. + C_circuito·(Plím máx. − PEEP mín.))·f máx. = (600 + 1,5·65) mL × 30 rpm = 20,9 L/min a la presión del circuito, × (1 + 70 cmH2O/Patm). Cada línea del mezclador, sola, tiene que superarlo, porque las válvulas nunca abren juntas (D-012) |
| Ti mínimo | 0,5 s | f 30 con I:E 1:3 |
| Flujo medio hacia el paciente en la esquina (Vt 600, Ti 0,5 s) | 72 / 80 / 90 / 103 / 120 L/min | Con pausas de 0 / 50 / 100 / 150 / 200 ms. Se diseña para **≥ 80 L/min**, que deja la pausa mínima de 50 ms (D-014) |
| Pico de flujo admisible, en los dos sentidos | **100,0 L/min (O2) y 103,9 L/min (aire)** | 84 % de la saturación del SDP810 (±500 Pa) en el peor juego de sensores (coeficientes +5 %): 119,1 y 123,7 L/min. El 16 % de margen cubre el error de cero y el ruido (**supuesto**, D-014). En la espiración, sin rampa del piloto, el primer flujo ≈ (Vt/C)/(R + 5) llega a ~150 L/min en la grilla: por eso la rampa de D-025 |
| Presión del reservorio a la que satura su transductor | 1,039 bar | MPX5100DP, recorte a 4900 mV con el peor error de cero (+25 mV) |
| Presión en la vía aérea a la que satura su transductor | 106 cmH2O | MPX5010DP, recorte a 4900 mV con el peor error de cero (+30 mV) |

- El sensor de flujo mide del lado del paciente (`q_sensor = q_paciente + q_fuga`). El volumen que comprime el circuito (1,5 mL/cmH2O) no pasa por el sensor, así que el control de Vt no lo tiene que compensar.
- La resolución temporal es de un tick de 10 ms. Con 80–97 L/min, un tick de `vinsp` equivale a 13–16 mL (ver 2.4).

### 2.2 Los ocho valores de `equipo.json`

| Parámetro | Valor | Cálculo | Justificación |
|---|---|---|---|
| `regulador_aire_bar` | **2,5** | Flujo estrangulado hasta el tope del reservorio (0,8 bar): p_reg,abs ≥ p_res,abs / 0,528 = 181,3 / 0,528 = 343 kPa abs, o sea ≥ 2,42 bar man. Se redondea al paso de 0,1 bar del regulador (**supuesto**). Relación p_res/p_reg = 0,516 ≤ 0,528 | Con flujo estrangulado, el caudal de cada línea es constante e independiente de la presión del reservorio: eso permite fijar la FiO2 por proporción de tiempos. Queda 1,0 bar por debajo de la red del banco (3,5 bar, M §3.1) y 1,2–2,0 bar por debajo de la red hospitalaria de O2 (3,7–4,5 bar, RMVS Gas 1b). Si la red baja de 2,5 bar, el caudal cae de forma continua (con 2,0 bar, ~85 %). El firmware lo detecta por la velocidad de llenado del reservorio (D-019, D-028) |
| `regulador_o2_bar` | **2,5** | Igual que el de aire | Mismo valor en las dos líneas por simplicidad (**supuesto**, D-019) |
| `oido_aire_mm` | **1,70** | Estrangulado, Q ∝ d². Con 2,5 bar, 1,70 mm dan **75,0 L/min** de aire. El diámetro exacto para el objetivo de 75 L/min es 1,70 mm | Con un reservorio de 1 L, la línea tiene que reponer durante la inspiración; con 45 L/min solo cumple la esquina un orificio de 2,85 mm, con márgenes de 1 ms de pausa y 1,1 L/min de pico, prácticamente nulos (D-015). Para la lista de materiales: en plaza hay oídos de garrafa de 0,8 mm (16,6 L/min, menos que el volumen minuto de diseño), así que se especifica agrandarlos con una mecha métrica estándar de 1,7 mm (D-016; ver 2.5) |
| `oido_o2_mm` | **1,70** | Misma mecha: **71,4 L/min** de O2. El exacto para 75 L/min sería 1,74 mm | Con 71,4 L/min se sigue cumpliendo la esquina (2.4). El firmware obtiene el flujo de cada línea con la calibración por velocidad de llenado (en el banco, con el transductor del reservorio), así que no hace falta que las dos líneas sean iguales (D-016) |
| `volumen_reservorio_l` | **1,0** | Volumen interno de diseño: un termo de acero inoxidable de 1 L. En una construcción habría que medir el volumen real y recalcular (2.5) | Es el termo de acero inoxidable más común en plaza. La consigna pide un reservorio rígido, metálico, compatible con O2 y apto para la presión de trabajo, y sugiere al menos 1 L (C p. 7; D-008, D-015). Con 1 L la FiO2 responde más rápido que con 2 L: recambio de ~12 s contra ~24 s |
| `alivio_reservorio_bar` | **0,865** desde el 20/11 (D-063; antes 0,85) | *20/11: tope de la banda + 0,065 bar, para que una válvula comercial de ±5 % (0,822–0,908 bar) quede entre el máximo normal (0,818) y la saturación con una línea trabada (1,033 < 1,039 bar). Lo que sigue es la justificación original con 0,85.* Tope de la banda (0,8) + 0,05 bar (**supuesto**). Con una válvula de línea trabada abierta (75 L/min de aire), el reservorio se estabiliza en 0,85 + Q/G_alivio = 0,85 + 0,125 = **0,975 bar < 1,039** | El alivio no abre en funcionamiento normal: la subida por tick con la línea abierta es de 0,013 bar, menor que los 0,05 bar de margen. Ante una falla, el transductor del reservorio sigue midiendo la sobrepresión sin saturar. Para una construcción se especifica una prueba hidrostática del termo a 1,5 bar, 1,5 × los 0,975 bar alcanzables con una falla simple (D-008, D-015, D-030; ver 2.5). *Desde el 20/11, 1,6 bar (D-066)* |
| `orificio_inspiratorio_mm` | **2,75** | El menor de la grilla 2,50–3,20 mm (pasos de 0,05) que deja una pausa ≥ 50 ms en el peor caso de la esquina. 2,70 mm queda en 45 ms; 2,75 mm en **58 ms** (R 10, C 30, PEEP 10, Vt 600, f 30, O2). El pico es de **97,1 L/min** en aire, 6,8 L/min bajo el límite | Entre los que cumplen la pausa, el menor es el que deja más margen de pico. El margen de pico es el límite duro: si el sensor satura, el Vt se mide mal. La pausa es un límite blando: sin ella el ciclo sale sin meseta (D-017) |
| `presion_max_piloto_cmh2o` | **75** | Plím máx. (70) + 5. Resolución: 75/255 = **0,29 cmH2O por cuenta**; la PEEP de 5 a 20 son 17 a 68 cuentas, con un error de cuantización ≤ 0,15 cmH2O | En inspiración y pausa (piloto en 255) mantiene cerrada la válvula espiratoria con 5 cmH2O sobre el Plím máximo. Que paw no pase el Plím lo garantiza el corte predictivo (D-026), no este margen: paw puede subir hasta 11,1 cmH2O en un tick. Cadena: Plím máx. 70 < piloto 75 < alivio del circuito 78 (D-020) |
| `alivio_circuito_cmh2o` | **76** desde el 20/11 (D-064; antes 78) | *20/11: con la tolerancia de ±5 % de una válvula comercial, 78 podría abrir en 81,9 y no cumplir Vent 3d; 76 abre entre 72,2 y 79,8. La prueba de App. B se hace con el ventilador funcionando y la cumple el corte por Plím; con el firmware caído, el banco da 77,05 cmH2O, pero con su alivio ideal (1 cmH2O/(L/s)), que no representa a la válvula real: con la D500-2M y V_INSP trabada, la presión llega a 82,3 cmH2O y solo la baja el firmware (D-065; `fase8_esquema_neumatico.md` 2.3; RF-08). Lo que sigue es la justificación original con 78.* Prueba de RMVS App. B: paciente ocluido, `vinsp` abierta y piloto en 255 (el banco mantiene los últimos actuadores si dejan de llegar tramas A). Equilibrio: Q_insp(paw) = (paw − 75)/5 + (paw − alivio)/1. Con alivio en 80, paw llega a 80,4–80,6 cmH2O y falla; con 79, a 79,6–79,8; con 78, a **78,7–78,9**. Los rangos cubren aire y O2 con el reservorio entre 0,8 y 0,975 bar. Se elige el mayor entero que deja 1 cmH2O de margen bajo 80 (**supuesto**) | RMVS Vent 3d (Must) pide un alivio mecánico a 80 cmH2O, y App. B, que la presión "no supere 80" y que la alarma se active. La resistencia del alivio del banco (1 cmH2O/(L/s)) hace que un alivio a 80 no lo cumpla. Sin alivio, la válvula espiratoria con el piloto en 255 limita la presión a ~82 cmH2O, que también supera 80. El MPX5010DP (satura en 106) sigue viendo la sobrepresión (D-021). Con el firmware funcionando, el corte por Plím actúa en cada respiración y activa `PAW_ALTA` (D-029) |

Todos los cálculos usan las ecuaciones y constantes del banco:

- orificio compresible, estrangulado si p2/p1 ≤ 0,528, con Cd 0,8, γ 1,4 y 293,15 K;
- reservorio rígido e isotérmico;
- circuito de 1,5 mL/cmH2O;
- válvula espiratoria de 5 cmH2O/(L/s) y alivio del circuito de 1 cmH2O/(L/s);
- G_alivio del reservorio de 1·10⁻⁷ m³/(s·Pa);
- red de 3,5 bar.

En este proyecto el banco hace de planta, con las mismas ecuaciones para todos los grupos y para la evaluación.

### 2.3 Requisitos que el diseño neumático impone al firmware

Los ocho valores solo funcionan si el firmware hace lo siguiente. Los umbrales marcados como supuestos son propuestas que el carril de firmware puede ajustar, siempre que vuelva a verificar.

1. **Reponer el reservorio siempre que esté bajo 0,8 bar** (D-022), también durante la inspiración, y cerrar la línea en el tick en que pasa 0,8. Aire y O2 se alternan según la proporción de tiempos de la FiO2. En funcionamiento normal el reservorio no baja de 0,647 bar.
2. **Pulsar `vinsp` con R alta** (D-018, D-027). Un orificio fijo no cubre todo el rango de flujo. La esquina necesita ~80 L/min, y un paciente de R 40, C 30, Vt 600 y f 11 necesita ~27 L/min. Con el orificio de 2,75 mm, ese paciente recibiría ~85 L/min y la caída resistiva lo llevaría al Plím antes de completar el Vt.
   - Si la presión estimada (o una respiración anterior) llega al Plím, el Vt se reparte en **Ti − 150 ms**.
   - En el modo pulsado, la corrección ciclo a ciclo usa 0,3 × la ganancia y se reinicia al cambiar de modo, para no entrar en un ciclo límite de ±1 pulso (**supuestos**).
3. **Corte predictivo en Plím** (D-026). `vinsp` no se abre si paw + la subida del último tick abierto ≥ Plím. En la primera respiración se usa la cota del equipo, 11,1 cmH2O por tick.
   - **Nunca 25 ticks cerrada durante la entrega:** si la bloquea el Plím, la entrega termina; si la cierra el reparto, se fuerza un pulso. El banco cuenta una respiración nueva después de 30 ticks cerrada.
4. **Rampa del piloto en la espiración** (D-025): piloto = max(PEEP, paw − 7,5 cmH2O), que limita el flujo por la válvula a ~90 L/min. Si `dp` satura en la espiración, `vte_ml` va vacío.
5. **Falla de gas por velocidad de llenado** (D-028).
   - Con `vinsp` cerrada, la subida del reservorio de la línea abierta se compara con la calibrada.
   - **< 70 %:** `GAS_FALLA`, y la línea se sigue usando. **< 30 %:** se bloquea la línea y se ventila con la otra. **≥ 90 %:** vuelve a normal.
   - La línea que no se usó en 30 s se sondea 1 tick.
   - Con `GAS_FALLA` activa, `FIO2_*` se suprimen. El 0,6 bar deja de ser criterio de alarma.
6. **`PAW_ALTA`** cuando el corte por Plím actúa en 2 respiraciones seguidas, también con el extremo ocluido (D-029; RMVS App. B pide que la alarma se active).
7. **Pausa y meseta en la trama R** (D-013), como en 1.2.
8. **Compensación de PEEP** (D-069, 23/11): en la pausa y en la espiración, si paw cae por debajo de PEEP − 2 cmH2O y bajando rápido (más de 0,5 cmH2O en 5 ticks), V_INSP se abre de a 1 tick cada vez que paw < PEEP − 1, nunca dos ticks seguidos (≤ 50 %). No se compensa después de una respiración que no sostuvo la presión (desconexión, D-068). Con 3 respiraciones compensadas seguidas, `PAW_BAJA`. En una espiración compensada, `vte_ml` va vacío. Sirve para la aspiración cerrada de RMVS App. B.

**A coordinar con el carril de firmware.** El banco acepta solo `GAS_FALLA` en `caida_aire` y solo `PAW_ALTA` en `aumento_r`. Una `FIO2_ALTA` con la línea de aire caída, o un `VT_BAJO` cuando el Plím recorta el Vt durante un aumento de R, aparecerían como alarmas no explicadas en el informe del banco. *Confirmado por Santiago el 23/11 (RF-07): la desconexión se avisa con `PAW_BAJA`; `PEEP_BAJA` si la PEEP medida queda < PEEP − 3 cmH2O en 2 respiraciones seguidas, suprimida mientras `PAW_BAJA` esté activa; `APNEA` si el volumen inspirado medido queda < 50 mL en 2 respiraciones seguidas (las dos las pide la consigna y el banco no las espera en ningún evento); con `PAW_BAJA` activa se suprimen `VT_*`, con `PAW_ALTA`, `VT_BAJO`, y con `GAS_FALLA`, `FIO2_*` (D-067). El detector de desconexión es el de D-068: paw < PEEP − 3 cmH2O durante 50 ticks con `vinsp` cerrada, o pico inspiratorio < PEEP + 3; se resuelve tras 2 respiraciones sin la condición (**supuestos**).*

### 2.4 Verificación con el simulador del banco

Los valores y los requisitos de 2.3 se probaron con el simulador del banco (`banco_lib.simulacion.Simulador`), sin modificarlo. Lo manejó un controlador mínimo en Python que implementa 2.3. **No es el firmware del grupo**: sirve para ejercitar la neumática y mostrar que los requisitos alcanzan. Se usó la grilla de 1.3, con 10 ciclos por corrida y evaluando los últimos 5. Los eventos se aplicaron con la misma función del banco (`aplicar_evento`) sobre cinco pacientes genéricos.

| Chequeo | Predicción (`dimensionado.py`) | Simulador del banco | Resultado |
|---|---|---|---|
| Presión máxima del reservorio | ≤ 0,813 bar | 0,818 bar (el sondeo de D-028 puede abrir una línea con el reservorio hasta 0,805); el alivio de 0,85 no abrió en ninguna corrida. *Con `equipo.json` del 20/11 (alivio en 0,865, que con −5 % abre en 0,822): 0,817 bar, sin aperturas (D-063)* | Cumple |
| Pausa en el peor caso de la esquina | 58 ms | 60 ms (R 10, C 30, PEEP 10, Vt 600, f 30, O2) | Cumple (≥ 50 ms) |
| Pico de flujo inspiratorio | 97,1 L/min | 96,9 L/min (R 5, C 100, aire) | Cumple (≤ 103,9) |
| Pico de flujo espiratorio, con rampa del piloto | sin rampa, hasta ~150 L/min | −69,6 L/min (R 5, C 30, O2); ningún tick con el SDP810 saturado | Cumple (≤ 100,0) |
| Prueba ocluida (alivio del circuito) | ≤ 78,9 cmH2O | 78,7 cmH2O con aire y con O2, con la línea regulada o trabada. *Con el alivio en 76 (20/11, D-064): 77,05 cmH2O, con el alivio ideal del banco; no representa a RV2 real (RF-08)* | Cumple (≤ 80) en el modelo del banco |
| R alta con pulsado | 0 casos inviables | 60 pacientes pulsados; todos completan el Vt | Cumple |
| Presión máxima en la vía aérea | — | 69,6 cmH2O (corte predictivo) | Cumple (≤ 70) |
| `GAS_FALLA` en funcionamiento normal | — | 0 de 378 corridas | Cumple |
| Fallas de gas (`--eventos`; totales, a 1,5 y a 1,0 bar; FiO2 100, 21 y 60 %) | — | 90 de 90 detectadas en 0,2–10,5 s y resueltas hasta 12,5 s después de `fin_evento`; con falla total el Vt se mantiene (≥ 598 de 600 mL) | Cumple (≤ 60 s) |
| Alarmas falsas de gas con otros eventos | — | 0 de 75 (desconexión, fuga, aumento de R y sin evento); 0 de 90 desde el 23/11, con la fuga de R 20 | Cumple |
| Aumento de R (× 3 y × 5) | — | paw máx. 70,3 cmH2O | Cumple (Plím + 0,5) |
| `PAW_BAJA` en funcionamiento normal (D-068, 20/11) | — | 0 de 378 corridas de la grilla | Cumple |
| `PAW_BAJA` fuera de desconexión y fuga (`--eventos`, D-067) | — | 0 en las 210 corridas con eventos (desde el 23/11 se suma la fuga de R 20). Con la fuga por defecto (R 80) se activa en 9 de 15 corridas (5 pacientes × 3 FiO2); el banco la acepta | Cumple |
| `PEEP_BAJA` y `APNEA` (D-067; el banco no las espera en ningún evento) | — | 0 en la grilla, 0 en las 210 corridas con eventos y 0 en las 480 desconexiones | Cumple |
| Desconexión (`--desconexion`, 480 corridas: 5 pacientes genéricos × f 6/12/20/30 × I:E 1:1/1:2/1:3 × 8 fases del ciclo, PEEP 5) | — | `PAW_BAJA` en 480 de 480, con demora de 0,50 a 2,00 s con la compensación de D-069 (peor: R 8, C 40, f 12, I:E 1:1; sin compensación, 0,50 a 0,92 s); resuelta en 480 de 480 hasta 38,8 s después de `fin_evento`; 0 activaciones antes del evento | Cumple (≤ 3 s, criterio propio, **supuesto**; el banco pide ≤ 60 s) |
| Aspiración cerrada de RMVS App. B (`--aspiracion`, 96 corridas: C 9/10/11 × R 5/20 × Vt 250/300 × 8 momentos del ciclo, 5 aspiraciones de 3 s; sonda emulada con 30 L/min libres y −200 cmH2O) | — | Con la compensación de D-069: paw mínima **6,72 cmH2O**. Sin ella: de −66 a −98 cmH2O. 30 s: paw ≥ 6,69, `PAW_BAJA` suena y se resuelve; al terminar, Vt 300–302 mL y PEEP 10,0 | Cumple (≥ 5) |
| Compensación en funcionamiento normal (D-069) | — | 0 pulsos en la grilla y fuera de desconexión y fuga: el banco no junta respiraciones en la ventilación normal. Con fuga de R 20 la compensación actúa y `PAW_BAJA` llega en ≤ 30 s; el banco junta esas respiraciones | Cumple |
| Ensayos de volumen de RMVS App. B (`--rmvs`, 60 condiciones con Plím 70) | — | Las 54 que el equipo puede cumplir entregan el Vt dentro de ±(4 + 15 %) (criterio propio, **supuesto**: App. B fija esa tolerancia para la medición del volumen espirado; RF-09). Las 6 de C 10 / R 50 con Vt 500 tienen un pico estimado > 70: entregan 412–501 mL con paw ≤ 70,1 y se esperan con `PAW_ALTA` y `VT_BAJO` | Se declaran en la matriz |

- **El modelo simplificado fue conservador.** En la prueba ocluida, el reservorio no llega a 0,975 bar como suponía el cálculo: la línea (75 L/min) no alcanza a reponer lo que sale por el alivio y el reservorio baja a ~0,48 bar.
- **Control del reservorio.** Con histéresis 0,6–0,8 bar en lugar de reponer bajo el tope, la pausa en la esquina cae a 30 ms y no cumple. Es la razón de D-022.
- **Casos con f forzada a 6** (27 pacientes): la auto-PEEP máxima es de 2,16 cmH2O (R 50, C 100, PEEP 20, Vt 600).
- **Resolución de 10 ms y volumen entregado.** El manual del banco (§3.4) pide evaluarlo.
  - Con 85–97 L/min, un tick son 14–16 mL. Solo la cuantización da ±7–8 mL, frente a los 400 ± 10 mL de RMVS Vent 7a.
  - Con el controlador mínimo y Vt 400 en la grilla, el 91 % de los ciclos queda dentro de ±10 mL; el peor queda en 17,2 mL, en un ciclo pulsado.
  - En toda la grilla, el error tiene una mediana de 4,2 mL y un máximo de 22,7 mL (en el transitorio del cambio al modo pulsado). Con Vt < 200 mL el máximo es de 12,8 mL. Integrando por rectángulos en lugar de trapecios, los máximos suben a 30,9 y 19,2 mL.
  - Esto se pasó como recomendación al carril de firmware. El resultado que cuenta es el del firmware real en el banco (sección de resultados).

### 2.5 Recomendaciones para una futura construcción

El proyecto no construye el equipo. Lo que sigue no se ejecuta en este trabajo: es la especificación que el diseño deja para quien lo construya, y se declara en alcance y limitaciones.

- **Oídos.** Verificar que el paso interno del cuerpo no sea más angosto que 1,7 mm. Después de agrandarlos, quitar las rebabas y la viruta y desengrasar: en una línea de O2, cualquier partícula es una fuente de ignición. El agujero agrandado no va a tener exactamente Cd 0,8. El diseño ya lo absorbe: en `equipo.json` va el diámetro nominal, y el firmware no usa el flujo calculado sino el que obtiene con la calibración por velocidad de llenado (ΔP/Δt × volumen del reservorio), que en el banco se ejecuta con el transductor simulado (D-016). Esa misma calibración da la referencia de `GAS_FALLA` (D-028).
- **Termo.** No es un recipiente a presión certificado. Se especifica una prueba hidrostática con agua a 1,5 bar: 1,5 × los 0,975 bar que alcanza con una válvula de línea trabada (**supuesto**, práctica habitual; D-030). *Con el alivio en 0,865 (D-063), esa presión es 0,990 bar, o 1,033 con RV1 en +5 %, así que la prueba pasa a 1,6 bar (D-066, 20/11).* La falla simultánea del alivio se declara en el análisis de riesgos. Habría que medir su volumen interno. Tiene que ser nuevo y estar desengrasado, con selladores sin aceite (D-008).
- **Válvula espiratoria.** La rampa de D-025 usa su resistencia (5 cmH2O/(L/s) en el banco). En un equipo construido habría que caracterizarla y ajustar el margen de la rampa.
- **Si el volumen real del termo o la mecha disponible difieren del diseño,** se recalcula con `dimensionado.py --volumen-medido V` o `--oido D`. Por ejemplo, con una mecha de 1,6 mm todo sigue cumpliendo, pero el orificio pasa a 2,80 mm y el margen de pico baja a 3,8 L/min. Un volumen menor que 1 L hace fallar el chequeo de la sugerencia de la consigna.

### 2.6 Trazabilidad

| Archivo | Qué hace |
|---|---|
| `Diseño/dimensionado.py` | Toma los rangos y criterios, reimplementa las ecuaciones del banco sin importarlo y devuelve los ocho valores con la tabla parámetro / valor / criterio. Tiene 13 chequeos de verificación (pueden fallar con otras entradas) y 7 de construcción (se cumplen por cómo se calcula el valor; desde el 20/11, D-063 y D-064; antes 10 y 6), más un bloque informativo. Opciones `--volumen-medido`, `--oido` y `--orificio` (> 0), para recalcular si en una construcción cambian el volumen del termo, la mecha o el orificio (2.5). Sale con código 1 si algún chequeo falla |
| `Diseño/verificacion_banco.py` | Verificación de 2.4 con el simulador del banco. Sin opciones corre la grilla. `--eventos` corre las fallas de gas y los otros eventos, `--rmvs` los ensayos de App. B, `--desconexion` la desconexión en todas las fases del ciclo y la aspiración cerrada (D-068, D-069), y además tiene `--histeresis`, `--vt400`, `--integ` y `--ganancia` |
| `OBL2 - Entrega/dimensionado/` | Copia de los dos scripts, actualizada el 20/11 e idéntica a la de `Diseño/` (corren desde ahí). Hasta el 20/11 estaban en `calibracion/`, que queda para los procedimientos de calibración de la fase 3 (RF-03). La versión de trabajo está en `Diseño/` (D-032) |
| `OBL2 - Entrega/equipo.json` (copia de `banco_pruebas/equipo.json`) | Los ocho valores y `"grupo": "GRUPO-A-C-O"` (provisorio, D-023) |

---

## 3. Limitaciones de esta fase

- **Pulmón de un solo compartimento.** En el banco, la pausa de 50–150 ms alcanza para que la presión de la vía aérea se iguale con la alveolar. En un pulmón real, con varios compartimentos, hace falta más (ARDSNet usó 0,5 s): la meseta medida con pausa corta sería algo mayor que la real.
- **Gas ideal y seco a temperatura constante, y válvulas ideales e instantáneas** [M §10.2]. En el banco todos los orificios tienen Cd 0,8; en un equipo construido, el Cd de los oídos agrandados y del orificio inspiratorio sería otro. Por eso el firmware obtiene el flujo de las líneas por calibración en lugar de usar el valor calculado (2.5).
- **Diseño sin construcción.** Los componentes se eligieron y dimensionaron, pero no se ensayaron. Toda la verificación es en simulación con el banco; lo que haría falta para construir el equipo está en 2.5.
- **Los márgenes y umbrales son supuestos**:
  - el 16 % al SDP810, los 0,05 bar del alivio del reservorio, 1 cmH2O bajo 80 y los 5 cmH2O del piloto;
  - los 90 L/min de la rampa, los 25 ticks, la ganancia de 0,3 en el modo pulsado, las 2 respiraciones de `PAW_ALTA`;
  - los umbrales de 70/30/90 % y el sondeo de 30 s de la falla de gas.

  Están elegidos para cubrir ruido, error de cero y diferencias entre el modelo y el hardware, no medidos.
- **El controlador de verificación no es el firmware.** Lee la verdad del simulador en lugar de los sensores, y controla la FiO2 intermedia con la fracción real del reservorio. Los requisitos de 2.3 se tienen que volver a validar con el firmware en el banco.
- **Plím cercano a la PEEP con R alta.** Si Plím − PEEP es menor que la subida de un tick (~10–11 cmH2O con R 50), el corte predictivo no deja entregar nada sin superar el Plím: el equipo alarma y el operador tiene que subir el Plím (D-026).
- **Caídas parciales de la red.** Con red de 2,0 bar la línea entrega ~85 % y no se alarma. El Vt y la FiO2 se mantienen, así que se acepta (D-028).
- **Transitorio de una desconexión.** En el primer tick de una `desconexion`, el flujo puede llegar a 129 L/min, por encima de la saturación del sensor con aire en el peor juego. No cambia el diseño; ese `vte_ml` va vacío (D-025).
- **RMVS Vent 3b (Should) pide pico ≤ meseta + 2 cmH2O.** Con flujo constante no se cumple en general, porque el pico supera a la meseta en R·flujo. Se discute en la matriz de cumplimiento.
- **Consumo de O2.** Con los valores por defecto (FiO2 100 %, 400 mL × 20 rpm) es de ~9 L/min, y supera los 6 L/min de RMVS Gas 1d, que es un **Must** ("may be allowed to increase as greater certainty is gained over oxygen supply"). *Unknown Issues* 1 solo dice que algunos diseños limitan el flujo mínimo de O2. Se declara como incumplimiento en la matriz.
  - **Mitigación:** bajar la FiO2 cuando la clínica lo permita. Con ese volumen minuto, el consumo baja de 6 L/min con FiO2 ≤ ~74 %.
  - **Propuesta al carril de procesamiento:** mostrar el consumo estimado (D-031).

## 4. Referencias

1. The Acute Respiratory Distress Syndrome Network. Ventilation with lower tidal volumes as compared with traditional tidal volumes for acute lung injury and the acute respiratory distress syndrome. *N Engl J Med* 2000;342(18):1301–8. PMID 10793162.
2. Fan E, Del Sorbo L, Goligher EC, et al. An Official American Thoracic Society/European Society of Intensive Care Medicine/Society of Critical Care Medicine Clinical Practice Guideline: Mechanical Ventilation in Adult Patients with Acute Respiratory Distress Syndrome. *Am J Respir Crit Care Med* 2017;195(9):1253–63. PMID 28459336.
3. Qadir N, Sahetya S, Munshi L, et al. An Update on Management of Adult Patients with Acute Respiratory Distress Syndrome: An Official American Thoracic Society Clinical Practice Guideline. *Am J Respir Crit Care Med* 2024;209(1):24–36. PMID 38032683.
4. MHRA. *Rapidly Manufactured Ventilator System (RMVS001)*, v4.0, 10/04/2020.
5. Clase 06 — Ventilación mecánica. Fundamentos de Ingeniería Biomédica, Universidad ORT Uruguay, 2026.
6. Manual de diseño del banco de pruebas, RE-MDB-001 v1.1, y código del banco (`banco_lib/simulacion.py`, `constantes.py`, `sensores.py`, `escenarios.py`, `informe.py`).
7. Consigna del Obligatorio 2, Opción A, noviembre de 2026.
