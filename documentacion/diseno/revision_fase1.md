# Revisión crítica de la fase 1 (diseño clínico y neumático)

*Revisión del 16/11/2026, hecha con Claude Code (ver IA-007 en `Diseño/registro_decisiones_ia.md`). No se modificó ningún archivo de la fase 1 ni del banco: las correcciones son propuestas, para decidir.*

**Alcance.** Se revisaron:

- `Diseño/registro_decisiones_ia.md` (D-001 a D-023, IA-001 a IA-006);
- `Diseño/fase1_diseno.md`, `Diseño/dimensionado.py` y `Diseño/verificacion_banco.py`;
- las dos copias de `equipo.json`;
- la sección "Lo que la fase 1 le pide al firmware" de `notas_diseno_documentacion/06_interfaces_otros_carriles.md`.

**Método.** Solo cuentan como evidencia la consigna, el manual del banco, el código del banco, RMVS001 v4.0, la clase 06 (diapositivas vistas como imagen) y PubMed. Las notas `00`–`07` y `clase06_formulas_y_guias_diseno.md` se trataron como material a verificar.

- **Cálculos.** Se rehicieron con código nuevo, sin importar `dimensionado.py`. Las corridas usan el simulador del banco sin modificarlo; solo se fija el estado inicial.
- **Scripts y salidas.** Están en el scratchpad de la sesión (ver la sección 5). No forman parte de la entrega.
- **Hallazgos de los subagentes.** Cada uno se volvió a comprobar contra la fuente antes de incluirlo.

**Estado (16/11, posterior a la revisión).** Se aplicaron las correcciones de texto que no cambian decisiones (IA-008): R-04 (solo la cita), R-06 a R-12, R-14 (solo el texto; `paw_ocluido` sigue evaluando solo O2), R-15, R-19, R-20 (solo la nota 02), R-21 a R-27, y R-09 (solo la cita).
- ~~Siguen abiertos los hallazgos que requieren decisión: R-01, R-02, R-03, R-05, R-09 (mitigación), R-13, R-16, R-17, R-18 y R-28 a R-36.~~
- **Hallazgos de diseño resueltos el 16/11 (IA-009)**, con decisiones nuevas en el registro:

  | Hallazgo | Decisión |
  |---|---|
  | R-02 | D-024 |
  | R-01, R-35 | D-025 |
  | R-29, R-36 | D-026 |
  | R-32 | D-027 |
  | R-03, R-05, R-31, R-34 | D-028 |
  | R-30 | D-029 |
  | R-28 | D-030 |
  | R-09 (mitigación) | D-031 |
  | R-13, R-14 (código), R-16, R-17, R-18, R-20 (copia) | D-032 |
  | R-33 | corregido en D-007 |

  Lo que queda pendiente es coordinar con los carriles de firmware y de procesamiento (ver IA-009).
- **Números de línea.** Los de la tabla se refieren a los archivos **antes** de esas correcciones; en el registro, en `fase1_diseno.md` y en los dos scripts se corrieron muchas líneas.

**Abreviaturas.** C = consigna (página del PDF); M = manual RE-MDB-001 v1.1; RMVS = RMVS001 v4.0 (página del PDF, de 25); diap. = diapositiva de la clase 06 (página del PDF).

---

## 1. Resumen

**Veredicto.** La fase 1 está **sustancialmente bien hecha y sus números se sostienen**.

- Rehice de forma independiente las 14 cifras pedidas, y todas coinciden con lo publicado, salvo redondeos y dos matices menores.
- `equipo.json` es válido y las dos copias son idénticas.
- `verificacion_banco.py` usa el simulador de forma legítima.
- No hay valores ajustados a sano, sdra, epoc ni lote01 en el código. La única excepción es una cifra de D-007 (ver R-04).

Los problemas están en tres lugares: en lo que el diseño **no miró**, en **citas que no dicen lo que se les atribuye**, y en **requisitos al firmware que se presentan como verificados sin estarlo**.

**Los 5 problemas más importantes:**

1. **R-01. Pico de flujo espiratorio sin verificar.** La nota 02 §4.3 lo pedía. En la grilla protectora el pico espiratorio supera el margen propio del 84 % en 2 casos (−108,9 L/min contra −100,0). Con ajustes permitidos pero no protectores **satura el SDP810** (hasta −178 L/min). El banco compara el `vte_ml` del firmware con el volumen real.
2. **R-02. El Vt mínimo de 200 mL choca con la regla A en pulmones muy rígidos.** El ejemplo de D-009 (C 10, PEEP 15) pide 150 mL, un valor que el equipo no permite ajustar. La grilla descarta justo esos casos (Vt < 200) sin decirlo.
3. **R-03, R-05 y R-31. La gestión de fallas de gas no funciona con los eventos del banco.** El umbral es "reservorio < 0,6 bar" (D-022), y D-019 propone detectar la falla por pérdida de estrangulamiento.
   - **Falla de la línea inactiva.** Con FiO2 100 % (el valor por defecto), una `caida_aire` no tiene ningún efecto físico, así que no se detecta. El banco espera `GAS_FALLA` y lo marcaría como faltante.
   - **Caídas parciales o FiO2 intermedia.** La detección depende del paciente: con FiO2 60 % y falla total, 3 de 5 pacientes; con red de 2,0 bar, ninguno.
   - **Falla total de la línea en uso.** Se detecta en 1,5–4,4 s. Pero como no hay un requisito de pasar a la línea sana, el Vt cae a ~40 mL durante todo el evento.
   - **Margen chico.** El mínimo en funcionamiento normal (0,640–0,647 bar) queda a ~0,04–0,05 bar del umbral.
4. **R-04 y R-06 a R-12. Citas incorrectas o sacadas de contexto.**
   - La diap. 60 dice EPOC τ = 1,5 s, no 1,8 s. El 1,8 s es el escenario publicado `epoc` con el +5 de la válvula.
   - RMVS App. B no anticipa ningún "VT_BAJO" para su pulmón C10 ni dice "1 L/s".
   - Los valores por defecto de App. B son "90-100 % O2" y una presión **meseta** de 35, no 100 % ni una presión pico.
   - La consigna no menciona 3,5 bar, y "al menos un litro" es una sugerencia.
   - D-011 cita como función del procesamiento una frase de la sección de previsión para IA (C p. 11).
   - El consumo de O2 > 6 L/min incumple un **Must** (Gas 1d). *Unknown Issues* no lo vuelve aceptable.
5. **R-13. "15 chequeos OK" sobrestima la verificación.** Seis de los quince chequeos de `dimensionado.py` se cumplen por construcción y no pueden fallar. `paw_ocluido` usa O2, que no es el peor caso (el aire da +0,07 cmH2O). `--volumen-medido 0.5` pasa todo, aunque la consigna sugiere al menos 1 L.

### 1.1 Cumplimiento de lo que pide la fase

Fuentes: C p. 6 y el roadmap, citado en la nota 02 §5 y en "Listo cuando".

| Pedido | Estado |
|---|---|
| Rango, paso y valor por defecto de los 6 parámetros, con el requisito RMVS de origen | **Hecho** (`fase1_diseno.md` §1.1). Hay que corregir la atribución de los valores por defecto (R-08) |
| Estrategia protectora justificada: Vt según peso ideal, PEEP, límites de pico y meseta, Ti/Te "adecuados al paciente" (C p. 6) | **Hecho, con huecos.** El Vt mínimo choca con la regla A (R-02). La meseta se controla solo por regla del operador, sin alarma ni límite automático de meseta. Es defendible porque no hay código de alarma para meseta, pero hay que decirlo. La PEEP no tiene criterio de elección por paciente: solo el rango y el valor por defecto 15 |
| Los 8 valores, cada uno con un cálculo explicable | **Hecho** (§2.2, `dimensionado.py`). Las cifras están verificadas (sección 3) |
| `equipo.json` válido y con grupo, en `banco_pruebas/` y en la entrega | **Hecho.** El grupo es provisorio (D-023) |
| Tabla parámetro / valor / cálculo / justificación | **Hecho** (§2.2) |
| `calibracion/dimensionado.py` en la entrega | **Falta** (R-20) |
| "Cualquier integrante puede explicar cada valor" | **Pendiente.** "Revisada por" está vacío en D-002 a D-023 |
| Requisitos al firmware que salen del diseño | **Incompletos**: faltan el pico espiratorio (R-01), la vigilancia de la línea inactiva y el paso a la línea sana (R-03, R-31), el corte predictivo en Plím (R-29), la pausa de 150 ms en el modo pulsado (R-32) y la alarma en la prueba ocluida (R-30) |
| Robustez ante los eventos del banco | **No estaba analizada** en la fase 1. Se hizo en esta revisión (R-03, R-05, R-29, R-31, R-34 a R-36 y la sección 3.2) |

---

## 2. Tabla de hallazgos

Severidad:

- **bloqueante**: impide cerrar la fase o hace falsa una afirmación central;
- **importante**: hay que corregirlo antes del informe o de la defensa;
- **menor**: redacción, consistencia, precisión.

No encontré ningún hallazgo bloqueante. Hay 12 importantes (R-01 a R-09, R-29, R-31 y R-32) y 24 menores.

Las rutas `B/…`, `D/…` y `A/…` son relativas al scratchpad de la sesión (sección 6). Los números de línea de los archivos revisados corresponden a su estado del 16/11/2026 a las 15:13.

| ID | Sev. | Archivo:línea | Afirmación revisada | Qué encontré y evidencia | Corrección propuesta |
|---|---|---|---|---|---|
| R-01 | importante | `fase1_diseno.md:81`, `registro_decisiones_ia.md:282` (D-014), `dimensionado.py:262-273`, `verificacion_banco.py:66` | El margen del SDP810 (pico ≤ 84 % de la saturación) se verifica solo con el pico **inspiratorio** | Nunca se mira el pico espiratorio, y la nota 02 §4.3 lo pedía ("el flujo inspiratorio máximo, y el pico espiratorio, tienen que quedar debajo con margen"). `verificacion_banco.py` guarda solo `max(q_sensor)`. Con el simulador del banco (`B/pico_espiratorio.py`, O2, grilla de 1.3) no satura ninguno de los 148, pero **2 superan el 84 %**: R5 C20 PEEP 5 Vt 500 f 30 da −108,9 L/min (−433 Pa de −500), y R5 C15 PEEP 5 Vt 375 f 30 da −100,9 L/min. Con ajustes permitidos pero no protectores **satura** (`B/pico_esp2.py`, aire, saturación −123,7): R5 C20 Vt 600 da −128,5; R5 C15 Vt 600, −161; R5 C10 Vt 500, −178; R5 C10 Vt 400 f 15 1:2, −142,7. La saturación recorta el `vte_ml` que el banco compara contra el volumen real (`informe.py`) | Agregar el pico espiratorio a los dos scripts y a la tabla 2.1. Como requisito al firmware (D-0xx nueva), proponer bajar el piloto en rampa al empezar la espiración, en lugar de pasar de 255 a la PEEP en un paso. Eso limita (paw − PEEP)/R durante los primeros ticks. O, si no, documentar la limitación y que `vte_ml` se marque como no válido cuando dp satura |
| R-02 | importante | `registro_decisiones_ia.md:187` (D-009), `fase1_diseno.md:42`, `fase1_diseno.md:67`, `dimensionado.py:173-174` | "Con C 10 y PEEP 15 gana A, el Vt queda por debajo de 4 mL/kg y se espera `VT_BAJO`" | Con C 10 y PEEP 15, la regla A pide Vt = 10·(30 − 15) = **150 mL < 200**, el mínimo de D-002. El equipo no puede ajustar ese Vt. Con 200 mL la meseta es 35, y A no se cumple. Además, `VT_BAJO` es una alarma de volumen entregado menor que el ajustado. No dispara porque el operador ajuste un Vt bajo. La grilla descarta justo estos 14 casos (C 10 y C 15 con PEEP 20, para todas las R) con "Se descartan los casos fuera de rango", sin decir que son los casos en que la estrategia no se puede aplicar | Decidir una de dos. (a) Bajar el Vt mínimo, por ejemplo a 100–150 mL; el tick de 14–16 mL da ±7 mL, aceptable. (b) Agregar a la estrategia: "si A exige Vt < 200, se baja la PEEP" y documentarlo como un límite del equipo. En ambos casos, corregir el ejemplo y quitar la mención a `VT_BAJO` |
| R-03 | importante | `registro_decisiones_ia.md:425`, `:431` (D-022), `fase1_diseno.md:117`, `06_interfaces_otros_carriles.md:29` | 0,6 bar es "la presión mínima esperada" y candidato a umbral de `GAS_FALLA` | **(1) Margen chico.** En el simulador el mínimo normal es **0,647 bar** con el controlador de `verificacion_banco.py` (instrumentado en memoria, `B/pmin_verif.py`; R10 C30 PEEP 10 Vt 600 f 30 O2) y **0,640 bar** con otro controlador mínimo (`B/extra.py`; R30 C40 PEEP 5 Vt 600 f 10 O2). El 0,65 de D-015/D-022 sale del modelo simplificado de `dimensionado.py`, porque `verificacion_banco.py` no mide el mínimo. El margen al umbral es de ~0,04 bar y depende del controlador. **(2) La línea que no se usa no se vigila.** Con FiO2 100 % no hay flujo de aire, así que `caida_aire` no cambia la presión del reservorio. Con FiO2 21 % pasa lo mismo con `caida_o2`. En el simulador, el reservorio queda en 0,65 y **0 de 5** pacientes no publicados bajan de 0,6 (`D/eventos.py`, `D/resumen_eventos.txt`). El banco espera `GAS_FALLA` en los dos casos (`escenarios.py:29-36`, `informe.py`, ventana de 60 s), así que el informe lo marcaría como faltante. **(3) FiO2 intermedia.** Con FiO2 60 % y mezcla por proporción de tiempos, una falla total se detecta en 3 de 5 pacientes, y una red de 2,0 bar en 0 de 5. No se detecta en R45C30 (mínimo 0,746) ni en R10C12 (0,616). Mientras tanto la FiO2 deriva sin alarma de gas: 60 % pasa a 21–33 % con falla de O2 o a 88–100 % con falla de aire. **(4) Caídas parciales:** ver R-05 | Medir y reportar `p_res` mínima en `verificacion_banco.py`. Pasar al carril de firmware que `GAS_FALLA` necesita (a) una prueba periódica de la línea inactiva, por ejemplo abrirla 1–2 ticks y verificar ΔP/Δt con el flujo calibrado, y (b) un criterio de velocidad de llenado (ΔP/Δt con la línea abierta contra el flujo calibrado), no solo un umbral de presión. Mantener el 0,6 como **supuesto** a validar con los eventos |
| R-04 | importante | `registro_decisiones_ia.md:141` (D-007) | "El EPOC de la diap. 60 (τ_esp = 1,8 s) no llegaba a 3τ con f 10" | La diap. 60 dice **"EPOC (τ = 1,5 s)"**, con Te disponible de 2 s (f 20, 1:2); vista como imagen. 1,8 s = (25 + 5)·0,06, que es **el escenario publicado `epoc` (R25/C60)** más el +5 del grupo. Infringe la regla de no apoyarse en los escenarios publicados. Con τ = 1,5 s, f 10 e I:E 1:3, Te = 4,5 s = 3τ exactos, así que "no llegaba" es falso para el ejemplo de la clase | Citar la diap. 60 con τ = 1,5 s, o justificar la f mínima de 6 con la regla f ≤ 15/τ y un rango genérico de τ (por ejemplo R 30 / C 80 da τ_esp = 2,8 s), sin el escenario `epoc` |
| R-05 | importante | `registro_decisiones_ia.md:382` (D-019), `fase1_diseno.md:92` | "Si la red baja de 2,5… por debajo de ~2,4 deja de estar estrangulado, y el firmware lo detecta como `GAS_FALLA` porque el reservorio se llena más lento" | El caudal estrangulado es ∝ p_reg,abs, así que baja de forma continua apenas la red cae por debajo de 2,5. A 2,42 bar no hay ningún salto: con red de 2,4 la línea da 72,9 L/min, contra 75,0 (`B/calc_indep.py`). Con el simulador del banco, red de aire parcial y FiO2 21 % (`B/red_parcial.py`): con **2,0 bar** (63,6 L/min) el mínimo del reservorio es 0,58 en el paciente de esquina, pero 0,61–0,64 en pacientes moderados. Con 1,5 bar es 0,50–0,58. En todos los casos el reservorio sigue llegando a 0,80 y el Vt se entrega. El subagente de eventos lo confirmó con otra implementación (`D/red_barrido.py`): el paciente de esquina cruza 0,6 solo con red ≤ ~2,1 bar, y los de baja demanda recién con red ≤ 0,8–1,0 bar. El umbral de estrangulamiento sí es correcto: 2,419 bar con p_res 0,8. El criterio "< 0,6" detecta o no según el paciente, y "se llena más lento" no está cuantificado | Reescribir. El firmware detecta la caída por la pendiente de llenado (ΔP/Δt) comparada con el flujo calibrado de la línea, con un umbral a definir (por ejemplo < 70 % del calibrado). Aclarar que una caída parcial que no compromete la entrega puede no alarmar, y justificar si eso es aceptable |
| R-06 | importante | `registro_decisiones_ia.md:187` (D-009), `fase1_diseno.md:42` | `VT_BAJO` es "igual que el resultado que RMVS App. B anticipa para su pulmón C10" | Las tablas de App. B (RMVS pp. 17–19) solo listan las condiciones de ensayo: C 50/20/10, R 5/20/50, Vt 500/300, f 20/12, 1:2, PEEP 5/10/15. **No tienen columna de resultado esperado ni mencionan alarmas.** En cambio, sí piden ensayar C10/R50 con **Vt 500** a f 20, condición que el diseño no evalúa (ver R-16) | Quitar la atribución a RMVS. Es una inferencia del grupo |
| R-07 | importante | `registro_decisiones_ia.md:75` (D-003) | "El ensayo de RMVS App. B con R 50 a 1 L/s suma 50 cmH2O resistivos" | App. B no dice "1 L/s" (p. 18: C10, R50, Vt 500, f 12/20, 1:2). Con Vt 500, f 20 y 1:2, el flujo medio es de 0,5 L/s, o sea **25 cmH2O**. Con el orificio de 2,75 mm (~85 L/min ≈ 1,4 L/s) serían ~70 cmH2O | Corregir el ejemplo: 25 cmH2O con el flujo medio del ensayo, o ~70 con el flujo del orificio. El argumento a favor del Plím 70 sigue en pie |
| R-08 | importante | `registro_decisiones_ia.md:122` (D-006), `fase1_diseno.md:27`, `fase1_diseno.md:20-22` | Los valores por defecto (Vt 400, f 20, I:E 1:2, PEEP 15, Plím 35, FiO2 100 %) "son los que RMVS App. B exige marcar" | App. B Labelling (RMVS p. 15): "default settings of **90-100% oxygen**, 400mls tidal volume and / or **inspiratory plateau pressure 35 cmH2O**, 15 cmH2O PEEP, rate 20 breaths min-1". El 100 % es una elección dentro de 90–100. El 35 es de **meseta**, no de pico. La I:E no está en la etiqueta (sale de Vent 5a) | Escribir "dentro de los valores de App. B (FiO2 90–100 %, Pmeseta 35)". Marcar como interpretación del grupo el Plím de pico 35, ya marcado en D-003 |
| R-09 | importante | `registro_decisiones_ia.md:125` (D-006), `fase1_diseno.md:167` | El consumo de O2 > 6 L/min "es inevitable en circuito abierto, y RMVS lo reconoce en *Unknown Issues*" | Gas 1d (RMVS p. 6) es un **Must**: "Average oxygen consumption must be no more than 6 lpm. This may be allowed to increase as greater certainty is gained". App. B (p. 15): "shall not exceed 6 lpm averaged over 1 minute". *Unknown Issues* 1 (p. 12) dice que "some designs fundamentally limit the minimum oxygen flow" y que "if consumption in the range 10l/min is acceptable then any possible design can be considered". No lo vuelve aceptable. Con los valores por defecto (FiO2 100 %, 400 mL × 20) el consumo es de ~8 L/min más la compresión del circuito | Declararlo como **incumplimiento de un Must** en la matriz, con la cita textual de Gas 1d y la mitigación (bajar la FiO2 cuando la clínica lo permita). No presentarlo como reconocido por RMVS |
| R-10 | menor | `registro_decisiones_ia.md:384` (D-019) | "Consigna (red de ≈ 3,5 bar; clase 06, diap. 13)" | La consigna no menciona 3,5 bar (búsqueda en el texto completo). Lo dicen M §3.1 ("3,5 bar manométricos por defecto"), M §6.1 y la diap. 13 ("cercanas a 3,5 bar (50 psi)") | Cambiar "Consigna" por "M §3.1" |
| R-11 | menor | `fase1_diseno.md:96` | "La consigna pide un reservorio … de al menos 1 L" | C p. 7: "Se **sugiere** un volumen de al menos un litro". D-008 lo dice bien | Cambiar "pide" por "sugiere" |
| R-12 | menor | `registro_decisiones_ia.md:231`, `:233` (D-011) | "Es una de las funciones propuestas que sugiere la consigna ('sugerencia de ajustes de ventilación protectora')" | La frase está en C p. 11, "Previsión para inteligencia artificial": son funciones futuras "aunque no se implementen en esta etapa", que se conectan por API a un "módulo de análisis externo" y "solo pueden sugerir". La cita está fuera de contexto | Apoyar D-011 en C p. 6 (Vt "según peso ideal") y citar p. 11 solo como antecedente, aclarando que se implementa como cálculo determinista que el operador confirma |
| R-13 | menor | `dimensionado.py:339-427`, `registro_decisiones_ia.md:469` (IA-006), `fase1_diseno.md:155` | "15 chequeos OK" | Seis chequeos se cumplen por construcción y no pueden fallar. (1) Estrangulado en el tope: `preg` se calcula como el techo de `preg_min`. (2) Alivio del reservorio > banda: alivio = banda + 0,05. (3) La resolución del piloto y (4) que cubra la PEEP máxima dependen de constantes (75/255). (5) La cadena Plím < piloto < alivio: el bucle `range(80, piloto, -1)` y el respaldo `piloto + 1` garantizan alivio > piloto. (6) "p_res mínima > 0" (informativo). Los que pueden fallar son 9. Las entradas que fallan sí funcionan: `--oido 0.8` da 4 FALLA, `--orificio 2.70` y `3.5` dan 1 FALLA, y el código de salida es 1 | Distinguir en el texto "chequeos de construcción" de "chequeos de verificación", o convertir los primeros en `assert` |
| R-14 | menor | `dimensionado.py:287`, `registro_decisiones_ia.md:412`, `fase1_diseno.md:100` | Prueba ocluida: 80,4–80,5 con alivio a 80 y 78,7–78,9 con 78 | `paw_ocluido` usa siempre O2 (`x = 1.0`). El aire, más liviano, pasa más flujo y es el peor caso: con alivio a 80 da **80,39–80,60** y con 78 da **78,73–78,93**, según la presión del reservorio entre 0,8 y 0,975 bar (`B/calc_indep.py`). La conclusión no cambia | Evaluar con aire, o tomar el máximo de los dos gases. Corregir "80,4–80,5" a "80,4–80,6" |
| R-15 | menor | `registro_decisiones_ia.md:413` (D-021), `fase1_diseno.md:100` | "Sin alivio la presión podría llegar a la del reservorio (~800 cmH2O)" | Con el piloto en 255, la válvula espiratoria descarga (paw − 75)/5 L/s, como dice el propio D-020. Sin alivio, el equilibrio ocluido es de **82,7 cmH2O** por cálculo, y de **82,2 (aire) / 81,9 (O2)** en el simulador del banco (`B/extra.py`, alivio `null`). Solo llegaría a ~800 si además fallara la válvula espiratoria | Reemplazar por "sin alivio, ~82 cmH2O: supera 80, por eso hace falta" |
| R-16 | menor | `fase1_diseno.md:60-61`, `dimensionado.py:79-83` | La grilla "cubre los pulmones de ensayo de RMVS App. B" | Cubre sus R y C, pero no sus **ajustes**: App. B ensaya Vt 500 y 300 con C 10 y C 20, f 12 y 20, 1:2 y PEEP de hasta 15. La grilla impone Vt = C·(30 − PEEP). En C10/R50 con Vt 500, f 20, 1:2 y PEEP 15, la meseta es de 65 y el pico estimado es de 65 + 50·0,5/0,95 ≈ 91 > 70: el ensayo no se puede cumplir con Plím ≤ 70 | Agregar los ensayos de App. B como casos explícitos de verificación, y declarar en la matriz cuáles se esperan fuera de rango y con qué alarma |
| R-17 | menor | `fase1_diseno.md:67`, `dimensionado.py:176-178` | Se descartan los casos con f < 6 | Son 27 combinaciones de R alta y C alta (por ejemplo R30 C80, R50 C60): justo los obstructivos que motivan D-007. No hay razón para descartarlos: corresponde ventilarlos con f = 6 aceptando auto-PEEP. Corridos con f = 6 (`B/descartados.py`, aire), entregan sin problema neumático: p_res mínima ≥ 0,645 bar y pico inspiratorio ≤ 89 L/min. Paw llega a 70,3 por el sobrepaso de un tick del corte reactivo en 65 | Incluirlos con f = 6 en los dos scripts e informar la auto-PEEP esperada |
| R-18 | menor | `dimensionado.py:325`, `:357-370` | `--volumen-medido` recalcula todo | `--volumen-medido 0.5` pasa los 15 chequeos (`dimensionado.py --volumen-medido 0.5`, código de salida 0), aunque la consigna sugiere ≥ 1 L. No hay chequeo de volumen mínimo. `--volumen-medido 0` cae en silencio al nominal (`a.volumen_medido or …`) | Agregar el chequeo "volumen ≥ 1 L (sugerencia de C p. 7)" y validar > 0 |
| R-19 | menor | `registro_decisiones_ia.md:62`, `:80`, `:97`, `:112`, `:167`, `:197`, `:250`, `:285`, `:303`, `:308`, `:346`, `:418`, `:432`; `dimensionado.py:24`, `:368`, `:477`; `verificacion_banco.py:3`; `06_interfaces_otros_carriles.md:31` | Referencias a "paso 3/4/5/6" | Los "pasos" vienen del roadmap de claude.ai (IA-001), que no está en la carpeta. Ningún documento los define, así que el lector no los puede ubicar. "Diseño/dimensionado.py (paso 5)" no corresponde a ninguna sección del script. No hay referencias a `scratchpad/…`, `paso3.py` ni `p4d.py` | Reemplazar por secciones concretas ("`dimensionado.py`, sección 5", "`fase1_diseno.md` §2.4") o agregar el roadmap a la carpeta |
| R-20 | menor | `notas_diseno_documentacion/02_fase1_diseno_clinico_neumatico.md:157`, `00_indice.md:20`, `:79` | Entregable del roadmap: `calibracion/dimensionado.py` | `OBL2 - Entrega/calibracion/` está vacía. El script está en `Diseño/`. `02_…md:162` sigue diciendo que el `equipo.json` de `banco_pruebas/` es "provisional, con todos los valores en 1" (desactualizado) | Copiar `dimensionado.py` y `verificacion_banco.py` a la entrega, o actualizar las notas. Corregir la nota 02 |
| R-21 | menor | `fase1_diseno.md:86` | "Con 80–97 L/min, un tick de `vinsp` equivale a 14–16 mL" | 80 L/min son 13,3 mL por tick. El rango 14–16 corresponde a 85–97 L/min, como dicen §2.4 y la nota 06 | Escribir "13–16 mL" o "85–97 L/min" |
| R-22 | menor | `registro_decisiones_ia.md:244` (D-012) | Alternativa: "19,4 L/min, que supone Ppico ≤ 35" | (600 + 1,5·30)·30 = 19,35 L/min **a la presión del circuito**. Pasado a presión atmosférica, como los 22,3, da 20,0 L/min. Se comparan magnitudes con bases distintas | Escribir "20,0 L/min (atm)" |
| R-23 | menor | `fase1_diseno.md:92` | "Queda 1,0 bar por debajo de la red del banco (3,5 bar) y de la red real (3,7–4,5 bar, RMVS Gas 1b)" | Respecto de 3,7–4,5 quedan 1,2–2,0 bar, no 1,0. Además, Gas 1b habla de la red de **oxígeno** ("Oxygen pipeline pressure is approximately 3.7 – 4.5 bar"). D-019 lo dice bien ("y más por debajo") | Corregir la frase |
| R-24 | menor | `registro_decisiones_ia.md:340` (D-017) | "…(pico de 97,1 L/min en aire) (100 L/min en O2 y 104 en aire, con un 16 % de margen…)" | Dos paréntesis seguidos, y los límites de 100/104 se pueden confundir con picos | Escribir "pico de 97,1 L/min (aire), contra un límite de 103,9 (aire) y 100,0 (O2)" |
| R-25 | menor | `registro_decisiones_ia.md:75`, `:78` (D-003) | Cita a la clase 06, diap. 78–80, para "si aumenta R sube el pico y la meseta no cambia" | Solo la diap. 78 lo muestra ("sube el pico (25), la meseta no cambia (15)"). La 79 trata demanda de flujo, atrapamiento y fuga, y la 80 asincronías | Citar la diap. 78 |
| R-26 | menor | `registro_decisiones_ia.md:192` (D-009) | Qadir 2024 "respalda una PEEP de hasta 20" | El abstract recomienda "higher PEEP without lung recruitment maneuvers" en SDRA moderado a severo, pero no da un valor. "Hasta 20" es inferencia del grupo; el 20 sale de RMVS Vent 4a | Escribir "respalda PEEP alta; el tope de 20 sale de RMVS Vent 4a" |
| R-27 | menor | `06_interfaces_otros_carriles.md:39` | "La consigna pide evaluar en el informe el efecto de la resolución de 10 ms" | Lo pide M §3.4 ("debe evaluar su efecto sobre la exactitud del volumen entregado"), no la consigna. `fase1_diseno.md:139` lo cita bien | Cambiar "consigna" por "M §3.4" |
| R-28 | menor | `registro_decisiones_ia.md:162`, `:304` (D-008, D-015), `fase1_diseno.md:148` | Prueba hidrostática a 1,5 × alivio ≈ 1,3 bar | Con una línea trabada, el reservorio se estabiliza en 0,975 bar, por encima del alivio. Si 1,5× se refiere a la presión máxima alcanzable, serían ~1,46 bar. Si falla el alivio, el reservorio llega a la salida del regulador (2,5 bar) | Es un supuesto. Decidir y justificar la referencia (0,975 bar, o el alivio con la falla del regulador declarada) |
| R-29 | importante | `registro_decisiones_ia.md:396` (D-020); margen de D-018 (b) en `registro_decisiones_ia.md:353`; `verificacion_banco.py:48` | "Ese margen [5 cmH2O] cubre la subida de presión entre lecturas de 10 ms" | **Falso con R alta.** Con `vinsp` abierta y el circuito ocluido, paw sube hasta **11,1 cmH2O por tick**: ~100 L/min sobre 1,5 mL/cmH2O (`D/margen.py`, verificado también a mano: 16,7 mL / 1,5). Con corte reactivo y margen 5, el Plím se supera: con `aumento_r:5` da 72,2–73,9 con Plím 70 y 38,3–39,9 con Plím 35; sin margen, 74,2–77,8. Con R de la grilla el sobrepaso es menor: +3,9 en `verificacion_banco.py --integ rect` (68,9 en R50 C15) y +5,3 en `B/descartados.py` (70,3). La cadena Plím < piloto 75 < alivio 78 sigue protegiendo (máximo observado 78,5–78,8). Lo que falla es el límite que el banco compara: pico real contra `plim` | Pasar como requisito al firmware un corte **predictivo**: cerrar si paw + subida estimada del próximo tick ≥ Plím, o usar un margen ≥ 10–12 con R alta. Tiene costo de Vt (R20×5 C60, Plím 70: 598 → 553 mL con margen 12). Corregir el texto de D-020 |
| R-30 | menor | `fase1_diseno.md:100`, `registro_decisiones_ia.md:411` (D-021) | La prueba de App. B solo pide que no supere 80 | RMVS p. 24: "Confirm that pressure in system does not exceed 80 cmH2O **and that alarm is activated**". El requisito de que el firmware active `PAW_ALTA` con el extremo ocluido no figura en §2.3 | Agregarlo a los requisitos al firmware |
| R-31 | importante | `fase1_diseno.md:113-122` (§2.3), `06_interfaces_otros_carriles.md:25-29` | Requisitos que el diseño neumático impone al firmware | **Falta pasar a la línea sana.** Ante una falla total de la línea en uso (`caida_o2` con FiO2 100 % o `caida_aire` con 21 %), el reservorio se vacía y el Vt cae a **37–39 mL** durante todo el evento, aunque la otra línea esté disponible (`D/failover.py`, re-corrido en `B/rv_failover.txt`). Si el firmware bloquea la línea caída después de 200 ms bajo 0,6 bar y pasa a la sana, entrega 599–602 mL, con la FiO2 forzada a 21 % o 100 % (eso dispara `FIO2_BAJA`/`FIO2_ALTA`, a coordinar con `ALARMAS_ESPERADAS`). RMVS pide alarmar la falla de gas. Seguir ventilando es lo que motiva la consigna ("debe seguir ventilando") | Agregar a §2.3: detectar la falla, bloquear la línea, ventilar con la otra y alarmar. Revisar qué alarmas acepta el banco para cada evento: `caida_aire` solo acepta `GAS_FALLA`, así que un `FIO2_ALTA` se listaría como no explicado |
| R-32 | importante | `registro_decisiones_ia.md:352` (D-018 a), `verificacion_banco.py:130`, `fase1_diseno.md:119` | Con pulsado, el Vt se reparte en "Ti − pausa", y la meseta medida "queda por encima de la real, del lado seguro" | `verificacion_banco.py:130` reparte en `Ti − PAUSA_MIN` (50 ms), no en Ti − 150 ms. Justo en los ciclos pulsados (R alta), una pausa de 50 ms sobreestima la meseta en **6,0–12,3 cmH2O** (R30C30: 37,5 contra 31,5 equilibrada; R50C40: 38,0 contra 26,9). Con 150 ms el error es 0,6–2,6 (`D/meseta_pulsado.py`, re-corrido en `B/rv_meseta.txt`). Es del lado seguro, pero hace ver mesetas > 30 y una ΔP alta que no existen: el operador bajaría el Vt sin necesidad, y la regla A se dispararía en falso | En el modo pulsado, repartir en Ti − 150 ms. Exigir pausa ≥ ~3·R·C_circ para reportar la meseta (vacía si no), en lugar de un umbral fijo de 50 ms |
| R-33 | menor | `registro_decisiones_ia.md:142` (D-007) | "Para τ_esp = 2,7 s la auto-PEEP estimada pasa de unos 2 a unos 0,9 cmH2O" | No se reproduce en las condiciones de la regla (I:E 1:3). Con R40 C60 (τ 2,7 s), de f 10 a f 6: Vt 400 va de 1,43 a 0,41 y Vt 600 de 2,19 a 0,62 (simulador y fórmula (Vt/C)·x/(1 − x), `D/autopeep.py`, re-corrido en `B/rv_autopeep.txt`). El "2 → 0,9" aparece con I:E 1:2 o 1:1. Además, τ = 2,7 s con f 6 y 1:3 da Te/τ = 2,78 < 3: tampoco cumple la regla D | Rehacer el ejemplo indicando Vt e I:E, o quitarlo |
| R-34 | menor | `registro_decisiones_ia.md:425` (D-022) | El reservorio < 0,6 es indicio de falla de gas | Si el firmware deja `vinsp` abierta toda la Ti (por ejemplo durante una desconexión, cuando el volumen medido no llega al objetivo), el reservorio baja a 0,44–0,63 bar según f e I:E (f 10 1:1: 0,437; f 30 1:3: 0,622; `D/extra_e.py`). Eso daría un `GAS_FALLA` falso, fuera de la ventana de `desconexion`, que espera `PAW_BAJA`. Con el cierre por volumen, como está diseñado, el mínimo es 0,654 | Evaluar el umbral filtrado, o solo al inicio de la inspiración, o al menos tick a tick con persistencia. Coordinar con el carril de firmware |
| R-35 | menor | `fase1_diseno.md:81` (margen del SDP810) | El pico de flujo no satura el sensor | En `desconexion`, el flujo estable por el sensor es de 95 L/min (O2) y 100 L/min (aire), bajo el 84 %. En 1 de 12 fases de inicio probadas, **un tick** llega a 129 L/min, por encima de la saturación de aire del peor juego (123,7) (`D/desc_muestreo.py`, re-corrido). Los picos dentro del tick (300–1476 L/min) no los ve el firmware | Mencionarlo en las limitaciones. No cambia el diseño |
| R-36 | menor | `registro_decisiones_ia.md:363` (D-018) | "El banco lo admite: solo cuenta una respiración nueva después de ≥ 30 ticks con `vinsp` cerrada" | Con Plím bajo (15–25) y R alta, el corte reactivo deja `vinsp` cerrada 25–186 ticks dentro de una misma inspiración (`D/margen.py`, por ejemplo R40C60 Vt 600 f 8 con Plím 15: 186 ticks). El informe del banco cuenta entonces varias respiraciones. Con Plím 35 el máximo fue de 25 ticks | Agregar como requisito: si `vinsp` va a quedar cerrada ≥ 25 ticks antes de terminar la Ti, dar por terminada la entrega (y `VT_BAJO`) en lugar de esperar para reabrir |


---

## 3. Verificado y correcto

Lo que sigue ya no hace falta volver a revisar.

### 3.1 Cálculos rehechos con código propio

Fuente: `B/calc_indep.py`, que no importa ni `dimensionado.py` ni el banco.

| Cifra | Valor publicado | Valor rehecho | Coincide |
|---|---|---|---|
| Relación crítica | 0,528 | 0,52828 (p1/p2 = 1,8929) | ✓ |
| Regulador mínimo para estrangulado en 0,8 bar | ≥ 2,42 bar | 2,4191 bar; relación con 2,5: 0,5161 | ✓ |
| Oídos de 1,70 mm a 2,5 bar | 75,0 / 71,4 L/min | 75,04 / 71,39 | ✓ |
| Oídos de 0,8 mm a 2,5 bar | 16,6 / 15,8 L/min | 16,62 / 15,81 | ✓ |
| Diámetro exacto para O2 | 1,74 mm | 1,742 mm | ✓ |
| Volumen minuto de diseño | 20,9 → 22,3 L/min | 20,925 × 1,0677 = 22,34 | ✓ |
| Saturación del SDP810, peor juego (a y b +5 %) | 119,1 / 123,7 L/min | 119,07 (O2) / 123,69 (aire) | ✓ |
| Límite al 84 % | 100,0 / 103,9 | 100,02 / 103,90 | ✓ |
| ¿a y b +5 % es el peor juego? | — | Sí. Las combinaciones cruzadas dan 121,7–123,7 en O2 | ✓ |
| Saturación del MPX5100DP (cero +25 mV) | 1,039 bar | 1,0389 bar | ✓ |
| Saturación del MPX5010DP (cero +30 mV) | ~106 cmH2O | 105,8 cmH2O | ✓ |
| Exceso del alivio del reservorio con la línea trabada | 0,125 bar | 0,1250. El equilibrio real, ya subsónico, es 0,9747 bar | ✓ |
| Subida por tick | 0,013 bar | 0,01267 bar | ✓ |
| Resolución del piloto | 0,29 cmH2O/cuenta; PEEP 17–68 cuentas; error ≤ 0,15 | 0,2941; 17,00–68,00; 0,147 | ✓ |
| Prueba ocluida con alivio 78 / 79 / 80 | 78,7–78,9 / 79,6–79,7 / 80,4–80,5 | 78,73–78,93 / 79,56–79,76 / 80,39–80,60, con el reservorio entre 0,8 y 0,975 bar | ✓ (matiz en R-14) |
| Flujos medios de la esquina | 72 / 80 / 90 / 103 / 120 L/min | 72,0 / 80,0 / 90,0 / 102,9 / 120,0 | ✓ |
| f ≤ 15/τ_esp con I:E 1:3 | — | Te = 0,75·60/f ≥ 3τ, así que f ≤ 15/τ. τ 2,5 s da f 6; τ 1,5 s da f 10 | ✓ |
| Peso predicho | 70,6 / 57,0 / 66,0; 600 mL = 8 mL/kg hasta 75 kg y 6 mL/kg hasta 100 kg | Igual. La fórmula coincide con `Paciente.peso_ideal` y con ARDSNet | ✓ |
| mL por tick | 14–16 | 85 L/min = 14,2 y 97 L/min = 16,2 (80 L/min = 13,3; ver R-21) | ✓ |
| τ de la pausa = R·C_circuito | 150 ms = 3τ con R ≈ 33 | 33 × 1,5 mL/cmH2O = 49,5 ms. El τ exacto, R·Cc·Cl/(Cc + Cl), es apenas menor, del lado conservador | ✓ |
| Ejemplos de D-018, D-013 y D-004 | — | R40 C30 f 11: 27,4 L/min; caída de 56,7 cmH2O a 85 L/min; pausa de 0,55 s (f 20, 1:2, 600 mL a 80 L/min); f 35 → 84 L/min; 1:4 → 90 L/min | ✓ |
| Renovación del reservorio | ~12 s con 1 L, ~24 s con 2 L | ~1,7 L atm / ~8,5 L/min = 12 s | ✓ |
| Grilla | 148 pacientes | 189 − 14 (Vt < 200) − 27 (f < 6) = 148 | ✓ |

### 3.2 Código contra el banco

- **Constantes de `dimensionado.py`.** Son idénticas a las de `constantes.py`, `simulacion.py` y `sensores.py`: PATM, T_GAS, R_UNIV, GAMMA, CD, M_O2, M_AIRE, X_O2_AIRE, M_RESTO, CMH2O, C_CIRCUITO 1,5, R_ESPIRATORIA 5, R_ALIVIO 1, G_ALIVIO 1e-7, PASO 0,00025, A 1,5, B 0,019, DP_MAX 500, tope 4900 mV y errores de cero ±25 / ±30 mV.
- **`flujo_molar` y `masa_molar`.** Son copia fiel de `flujo_molar_orificio` (`simulacion.py:103-123`) y `masa_molar` (`constantes.py:21-25`). La conversión a L/min atm es correcta.
- **`inspiracion()`.** Integra igual que `Simulador._paso` en la parte que modela: reservorio, orificio, circuito y pulmón. Las simplificaciones están declaradas.
- **Uso del simulador en `verificacion_banco.py`.** Es legítimo:
  - `prellenar` y la asignación inicial de `paw` y `v_pulmon` solo fijan el estado inicial;
  - `tick()` reproduce `paso_tick` con 40 pasos de 0,25 ms y `sim.t += 0,01`, y solo agrega el registro de máximos;
  - no altera parámetros ni la física;
  - el controlador lee la verdad, no los sensores. Está declarado y es válido para la neumática, pero por eso no puede ver saturaciones de sensores.
- **Corridas de los scripts.** Todas reproducen las cifras publicadas:
  - `dimensionado.py` da 15 OK y código 0;
  - `--oido 1.32` da 2,85 mm, holgura de 1 ms y margen de 1,1 L/min (D-015);
  - `--oido 1.6` da 2,80 mm y margen de 3,8 L/min (§2.5);
  - `--orificio 2.70` da una pausa de 45 ms (§2.2).
- **`verificacion_banco.py`** reproduce todo §2.4:
  - presión máxima 0,813 bar, sin alivio;
  - pausa de 60 ms (R10 C30 PEEP 10, O2);
  - pico de 97,0 L/min (R5 C100, aire);
  - prueba ocluida 78,70 / 78,71 cmH2O, con el reservorio en 0,475 bar;
  - 42 pacientes pulsados, 0 sin completar;
  - paw máxima 65,2.
- **Opciones de `verificacion_banco.py`.**
  - `--histeresis` da 60 ms contra 30 ms (D-022).
  - `--vt400` da 92 % dentro de ±10 mL, máx 13,6.
  - `--vt400 --integ rect` da máx 27,6 en los pulsados, contra 11,1 con trapecios: es el "28 → 11" de §2.4.
  - `--vt400 --ganancia 0.4` da 96 % y máx 9,9 en los pulsados, lo que respalda la nota 06.
- **`equipo.json`.** Las dos copias son idénticas (`cmp`) y `Equipo.desde_archivo` las acepta. `banco.py` las valida y recién falla al abrir el puerto, es decir, después de la validación. `grupo` = "GRUPO-A-C-O" no tiene comas, y la trama H queda en ~23 caracteres.
- **Numeración y estados.** D-001 a D-023 e IA-001 a IA-006 son correlativos y sin saltos. Las referencias cruzadas entre D e IA apuntan bien. Los estados son coherentes: D-004 reemplazada por D-007 en la f, y D-015 reemplazada por D-022 en la regla de la banda.
- **Consistencia de cifras.** Coinciden en el registro, `fase1_diseno.md`, la nota 06, `equipo.json` y la salida de los scripts, salvo lo señalado en R-14, R-21, R-22 y R-23.
- **Grilla ampliada con el simulador del banco.** La corrió el subagente de eventos (`D/grid_c.py`, 2576 corridas):
  - I:E 1:1, 1:2 y 1:3 × PEEP 5, 10, 15 y 20 × FiO2 21, 60 (dos controladores de mezcla) y 100.
  - Reservorio entre 0,647 y 0,813 bar; el alivio del reservorio nunca abrió; pico de 97,0 L/min; paw máxima 65,2; todos los ciclos completan el Vt.
  - **I:E 1:1 y 1:2, PEEP 15 y la mezcla intermedia no empeoran nada.** La esquina f 30 con 1:3 sigue siendo el peor caso.
  - El mínimo de 0,647 coincide con el que medí yo con el controlador original (`B/pmin_verif.py`).
- **Eventos sin efecto negativo sobre los ocho valores.** También del subagente, con las cifras clave re-corridas en `D/extra_e.py`:
  - `fuga` y `desconexion` no bajan el reservorio (0,653–0,654) mientras el volumen se cierre con el sensor.
  - `aumento_r:3` no abre ningún alivio (paw máx 67,2).
  - `falla_alimentacion` no toca la física: solo cambia `din`.
  - Con `fuga` (80 cmH2O/(L/s)) el Vt entregado cae a 433 mL. Es lo esperable, y `VT_BAJO`/`PAW_BAJA` son las alarmas que acepta el banco.
- **Prueba ocluida, robustez.** Da 78,42–78,79 cmH2O en 12 combinaciones: aire u O2, línea regulada o trabada, reservorio inicial de 0, 0,8 o 0,975 bar (`D/ocluido.py`). Coincide con mi cálculo y con `verificacion_banco.py`.
- **τ_esp = (R + 5)·C.** Es correcta dentro del 1 % (`D/clinico.py`, 10 pares). La compliancia del circuito agrega un polo de 4–7 ms, y el retardo del piloto solo desplaza el inicio. Una pausa corta sobreestima la meseta en todos los casos, nunca la subestima.
- **Estrategia protectora (D-009).** El orden A > B > C > D, que sigue la solidez de la evidencia, es defendible. A y B salen de un ECA y de una guía con recomendación fuerte vigente en 2024. C es asociativa y la clase la llama orientativa. Matiz: bajar el Vt por debajo de 4 mL/kg va más allá de lo que estudió ARDSNet, y eso debería decirse explícitamente.
- **Cumplimiento de RMVS de los rangos.** Vt 200–600 en pasos de 10 contiene 400 ± 10, 350/450 y 250–600 en pasos de 50 (7a–c). f 6–30 en pasos de 1 contiene 10–30 en pasos de 2 (6a). PEEP 5–20 en pasos de 1 cumple 4a. Plím 15–70 cumple 3c. I:E 1:2 por defecto y 1:1–1:3 cumplen 5a y 5b. FiO2 21–100 % en pasos de 1 cumple Gas 3b y 3c. **Excepciones declaradas:** 3b (Should) no se cumple; Gas 1d, ver R-09; el alivio de 3d está a 78 y no a 80, interpretación justificada en D-021.
- **Independencia de escenarios en el código.** Ni `dimensionado.py` ni `verificacion_banco.py` usan sano, sdra, epoc, lote01 ni las desviaciones de ningún juego. Los sensores se toman con la curva nominal y la tolerancia de peor caso. La única dependencia está en el texto de D-007 (R-04).

### 3.3 Fuentes

- **RMVS001 v4.0.** La tabla *Version Control* (p. 1) tiene como última fila "4.0 10/4/20 Added Update on recent clinical experience…".
  - Vent 3a: meseta 35 por defecto, hasta 70 con "positive decision and action".
  - Vent 3b: pico ≤ meseta + 2 (Should).
  - Vent 3c: 15–40 en pasos de 5. Vent 3d: válvula mecánica a 80 (Must).
  - Vent 4a: 5–20 en pasos de 5.
  - Vent 5a: 1:2 (Must). Vent 5b: 1:1–1:3 (Could).
  - Vent 6a: 10–30 en pasos de 2.
  - Vent 7a: 400 ± 10 (Must). 7b: 350/450 (Should). 7c: 250–600 en pasos de 50 (Could). 7d: hasta 800 (Could).
  - Gas 1b: 3,7–4,5 bar (O2). Gas 1d: ≤ 6 L/min (Must).
  - Gas 3a: control de FiO2. Gas 3b: 50–60 % y 90–100 %. Gas 3c: 30–100 % en pasos de 10 (Should).
  - App. B: exactitud de FiO2 ± 5 %, texto de la prueba de alivio (p. 24) y pulmones de ensayo R 5–50 / C 10–50.
  - **Sugerencia:** Gas 1c (p. 6) dice "RMVS should provide for a gas reservoir to manage peak inspiratory flow rates of up to 100 lpm". Respalda el pico de diseño de D-014 y hoy no se cita.
- **Consigna.**
  - p. 6: estrategia protectora con "rangos de volumen corriente según peso ideal, PEEP, límites de presión pico y meseta, y tiempos inspiratorio y espiratorio adecuados al paciente asignado".
  - p. 7: la cita del reservorio de D-008 es textual.
  - p. 1: obligación de citar y verificar el uso de IA.
- **Manual.** Las citas a §3.1, §3.3, §3.4, §4 / §4.6 (tramas H y P, `ie_x10`) y §10.2 son correctas.
- **Clase 06.** Son correctas las citas a las diap. 13 (≈ 3,5 bar), 17 (las válvulas del mezclador nunca abren a la vez), 57–58, 59 (37 % / 5 % / < 1 %), 62, 63, 70, 78, 93 (≈ 6 mL/kg y meseta ≤ 30) y 94 ("referencia orientativa").
- **PubMed** (E-utilities, consultado en esta sesión solo por PMID):
  - **10793162.** NEJM 2000;342(18):1301–8, ARDS Network. El **abstract** incluye la pausa de 0,5 s, 6 mL/kg, meseta ≤ 30 y la mortalidad de 31,0 % contra 39,8 %.
  - **28459336.** Fan E, AJRCCM 2017;195(9):1253–63. El abstract incluye "strong … 4-8 ml/kg … plateau pressure < 30".
  - **38032683.** Qadir N, AJRCCM 2024;209(1):24–36. El texto completo (PMC10870893) dice: "Recommendations from the 2017 guideline that remain in place include: … limit tidal volume (4–8 mL/kg predicted body weight) and inspiratory pressures (plateau pressure <30 cm H2O)".
  - **25693014.** Amato 2015, NEJM 372(8):747–55. El abstract no fija un umbral de 15, así que D-010 es correcto.
  - Los autores, revista, año, volumen y páginas de `fase1_diseno.md` §4 son correctos.

---

## 4. No verificado

- **Roadmap.** No está en la carpeta, así que no pude verificar la cita "Lleven desde hoy…" (`registro:5`), la "nota del roadmap" de 4–6 mL/kg (`registro:180`) ni el significado de los "pasos".
- **Versión de RMVS.** No consulté a la MHRA para saber si existe una versión posterior a la v4.0 (D-001).
- **ARDSNet "f hasta 35 rpm"** (D-004). No está en el abstract. Haría falta el texto completo del protocolo.
- **Disponibilidad de materiales.** No es verificable desde la documentación: oídos de 0,8 mm, mecha de 1,7 mm, que el paso interno del oído sea ≥ 1,7 mm, termo de 1 L y su resistencia a presión.
- **Firmware real.** Todo el comportamiento con el firmware real queda pendiente: integración con sensores reales, saturación vista en `dp` y comportamiento de `--rapido`. Los dos scripts usan un controlador mínimo que lee la verdad del simulador.
- **Hardware real.** El Cd de un oído agrandado con mecha no es verificable sin hardware.
- **Pasos intermedios de I:E** (1:1,5 y 1:2,5) y **eventos encadenados** (por ejemplo, una fuga durante una caída de O2). No se probaron.
- **Texto de la guía de 2024 sobre la driving pressure como meta.** Solo se buscó la cita de Vt y meseta.

---

## 6. Archivos de esta revisión

Todos están en el scratchpad de la sesión, `C:\Users\sacos\AppData\Local\Temp\claude\ab2717f8d53a6088\a594ddca-765c-423b-89e5-f387bc4f42ab\scratchpad\`. Es un directorio temporal: si se quieren conservar, hay que copiarlos.

- `B/calc_indep.py`: cálculo independiente de las 14 cifras.
- `B/pico_espiratorio.py`, `B/pico_esp2.py`: pico espiratorio en la grilla y en ajustes no protectores.
- `B/extra.py`: mínimo del reservorio y prueba ocluida sin alivio.
- `B/pmin_verif.py`: mínimo del reservorio con el controlador original, instrumentado en memoria.
- `B/red_parcial.py`: caídas parciales de la red.
- `B/descartados.py`: casos con f < 6.
- `B/verif.txt`: salidas de `verificacion_banco.py` con todas sus opciones.
- `B/rv_*.txt`: re-corridas de los scripts del subagente de eventos.
- `A/informe_fuentes.md`: informe completo del subagente de fuentes.
- `D/informe_eventos.md` y `D/*.py`: informe y scripts del subagente de eventos. `D/lib.py` es el controlador adaptado de `verificacion_banco.ventilar()`, con I:E, FiO2 intermedia, eventos y paso a la línea sana.

---

## 5. Preguntas probables de la defensa

| # | Pregunta probable del docente | ¿Los documentos permiten responderla? |
|---|---|---|
| 1 | ¿Por qué el regulador está en 2,5 bar y no en 3,5, que es la red? ¿Qué pasa si la red cae a 2 bar? | **En parte.** El 2,42 bar está bien justificado (D-019). La respuesta sobre la caída parcial es incorrecta (R-05): con 2 bar la línea da 63,6 L/min y el reservorio sigue llenándose |
| 2 | ¿Cómo detecta el equipo una falla de aire cuando trabaja con FiO2 100 %? | **No.** El 0,6 bar no la detecta porque la línea de aire no se usa (R-03). Hace falta definir una prueba periódica de la línea inactiva |
| 3 | Derive la relación crítica 0,528 y diga por qué importa que el oído trabaje estrangulado | **Sí** (D-019, `fase1_diseno.md` §2.2). Conviene practicar la derivación desde (2/(γ+1))^(γ/(γ−1)) |
| 4 | ¿Por qué un orificio inspiratorio de 2,75 mm y no de 3 mm? ¿Qué limita por arriba y qué por abajo? | **Sí** (D-014, D-017). Abajo, la pausa mínima en la esquina; arriba, el margen del SDP810 |
| 5 | ¿Verificaron que el sensor de flujo no sature en la espiración? | **No.** Ver R-01. En la grilla protectora queda por debajo de la saturación pero pasa el 84 % propio. Con ajustes no protectores satura |
| 6 | Un paciente con C = 10 y PEEP 15: ¿qué Vt le pone? ¿El equipo lo permite? | **No, y lo escrito es incorrecto** (R-02): la regla A pide 150 mL y el mínimo es 200 |
| 7 | ¿Por qué un alivio del circuito de 78 si RMVS pide 80? ¿Qué pasa sin alivio? | **En parte.** El 78 está bien justificado. El "~800 cmH2O sin alivio" es incorrecto: son ~82 (R-15) |
| 8 | Justifique el Plím de 70 cuando RMVS habla de meseta 35/70. ¿No es peligroso? | **Sí.** D-003 lo marca como interpretación del grupo, con la confirmación por encima de 35. Hay que corregir el ejemplo de R50 (R-07) |
| 9 | ¿Por qué una f mínima de 6 si RMVS pide 10–30? ¿De dónde sale la regla f ≤ 15/τ? | **Sí**, pero la cita de la diap. 60 está mal y usa el escenario `epoc` (R-04). Hay que corregirla antes de la defensa |
| 10 | ¿Qué pasa con el volumen entregado por la resolución de 10 ms? ¿Cumplen 400 ± 10 mL? | **Sí** (§2.4 y nota 06): ±7–8 mL por cuantización y 92 % de los ciclos dentro de ±10 mL con el controlador mínimo. Hay que aclarar que el resultado que cuenta es el del firmware |
| 11 | ¿Cómo sabe que sus números no están ajustados a los escenarios publicados ni a lote01? | **Sí.** Grilla genérica, peor juego de sensores ±5 % y ningún uso de sano/sdra/epoc en el código. Excepción: D-007 (R-04) |
| 12 | ¿El consumo de O2 cumple RMVS? | **Mal respondida hoy** (R-09). Es un Must que se incumple con los valores por defecto. Hay que declararlo como incumplimiento, con su mitigación |
| 13 | ¿Por qué un reservorio de 1 L? ¿Qué ganan y qué pierden contra uno de 2 L? | **Sí** (D-015): recambio de 12 s contra 24 s, y la línea de 75 L/min que repone en la inspiración |
| 14 | ¿Qué parte de este diseño hizo la IA y cómo la verificaron ustedes? | **En parte.** IA-006 lista lo que verificó la IA. Lo que tiene que verificar el grupo sigue pendiente, y "Revisada por" está vacío en D-002 a D-023 |
| 15 | ¿Cómo miden la meseta con pausas de 50–150 ms si ARDSNet usa 0,5 s? ¿El error es del lado seguro? | **Sí, el argumento es correcto**: se verificó que nunca se subestima. Pero en los ciclos pulsados la pausa real es de 50 ms y el error llega a 12 cmH2O (R-32). Conviene tener ese número a mano |
| 16 | ¿Qué hace el diseño ante un aumento de R ×3 o ante una fuga? ¿Y si se cae la línea de O2 con FiO2 100 %? | **En parte.** Los ocho valores aguantan todos los eventos (sección 3.2). Faltan los requisitos al firmware de pasar a la línea sana (R-31), del corte predictivo en Plím (R-29) y de la vigilancia de la línea inactiva (R-03) |
