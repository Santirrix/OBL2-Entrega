# Revisión crítica de la fase 8 (acondicionamiento, esquema eléctrico, esquema neumático y materiales)

*Revisión del 20/11/2026, hecha con Claude Code. La revisión no modificó ningún archivo del proyecto: las correcciones eran propuestas, para decidir. Más tarde, el mismo día, se aplicaron a pedido de Santiago: el estado de cada hallazgo está en la sección 7, y R8-18 quedó retirado. Los comandos que escriben archivos (`verificar_esquema.py`, exportación del netlist neumático) se corrieron sobre copias en el scratchpad de la sesión.*

**Alcance.** Se revisaron:

- `Diseño/fase8_diseno.md`, `Diseño/fase8_esquema_electrico.md` y `Diseño/fase8_esquema_neumatico.md`;
- `OBL2 - Entrega/informe/esquema_electrico/` (cinco `.kicad_sch`, `conexiones_previstas.json`, netlist, ERC y biblioteca propia);
- `OBL2 - Entrega/informe/esquema_neumatico/` (`.kicad_sch` y biblioteca ISO 1219-1);
- `Diseño/neumatica_calculos.py`, `Diseño/dimensionado.py`, `Diseño/kicad_scripts/verificar_esquema.py` y `gen_esquema_neumatico.py`;
- `Diseño/simulaciones_esquema/` (logs) y `OBL2 - Entrega/ltspice/` (solo la lista de archivos; no se abrieron los `.asc`);
- `Diseño/registro_decisiones_ia.md` (D-040 a D-059, IA-012 a IA-018) y `notas_diseno_documentacion/00_indice.md`;
- las dos copias de `equipo.json`.

**Método.**

- **Evidencia válida:** la consigna (pp. 5–12), el manual del banco, el código del banco, RMVS001 v4.0 y las hojas de `Diseño/datasheets/`. Las hojas se leyeron con pymupdf; las tablas que el texto extraído desordena se leyeron como imagen de página.
- **Conexiones:** el netlist de kicad-cli, no el dibujo. La revisión visual quedó fuera de alcance.
- **Números:** se volvieron a correr los dos scripts con las opciones que citan los documentos. Lo que los scripts no calculan (procedimiento 5.3, caudal del alivio con el reservorio en 0,975 bar, presupuesto de carga, autonomía) se rehízo con scripts propios en el scratchpad, que importan las funciones del proyecto sin modificarlas.

**Abreviaturas.** C = consigna (página del PDF); M = manual RE-MDB-001 v1.1; RMVS = RMVS001 v4.0 (página del PDF, de 25); E = `fase8_esquema_electrico.md`; N = `fase8_esquema_neumatico.md`; D8 = `fase8_diseno.md`; Reg = `registro_decisiones_ia.md`. Las páginas del catálogo SMC se dan con el número impreso y, entre paréntesis, el del PDF.

---

## 1. Resumen

- **Veredicto.** La fase 8 está bien hecha en lo que más pesa: el esquema eléctrico es coherente con lo descrito, sus componentes están bien dimensionados contra las hojas y casi todas las cifras se reproducen. ERC 0/0, netlist idéntico a las conexiones previstas, y **todas las cifras de los scripts coinciden con los documentos**: OR3 de 2,85 mm, envolvente de −1,4 a +3,9 %, pausas de 57 y 53 ms, pico de 100,7 L/min, ocluida de 78,985/78,993 cmH2O y autonomía de 104/43/36 min.
- **No hay hallazgos bloqueantes.** Hay **9 importantes** y **13 menores**.
- **El defecto más concreto está en el `.kicad_sch` neumático:** en el netlist de KiCad las entradas de los antirretornos CV1 y CV2 quedan sin conexión. La salida de cada regulador llega solo al reductor del piloto (R8-01).
- **Los procedimientos de medición de la neumática tienen dos fallas de criterio.** La tolerancia de ajuste de OR3 admite conjuntos que no cumplen la pausa de 50 ms (R8-02), y el método por dP/dt supone un reservorio isotérmico en un transitorio de ~0,1 s (R8-03).
- **El requisito de caudal del alivio del circuito (D-057) está subestimado:** 47,5 contra 56–59 L/min (R8-04).
- **Lo que el esquema le pide a la firmware tiene dos huecos:** SoftwareSerial no es equivalente a AltSoftSerial junto a un enlace USB de 250 000 baudios (R8-05), y apagar el buzzer en el `setup()` contradice la consigna después de un watchdog (R8-06).
- **RMVS.** "Máquina apagada en ventilación obligatoria" (Mon. 1b, Must) no está cubierto: SW101 corta todo (R8-07). "Apta para O2" no está respaldado por la hoja de SMC (R8-08). La lista de materiales eléctrica no tiene plazo de entrega (R8-09).
- **Banco.** Nada depende de los escenarios publicados ni de `lote01`.

---

## 2. Matriz consigna → evidencia

Estados: **Cumple**, **Parcial**, **No**, **No aplica**. La última columna remite a los hallazgos.

| Requisito | Fuente | Evidencia | Estado | Hallazgo |
|---|---|---|---|---|
| Circuito de una rama con válvula espiratoria activa junto al paciente, comandada por línea piloto (cerrada en inspiración, PEEP en espiración) | C p. 6 | N 2.3 y 2.4; esquema neumático: V1 pilotada por U203, línea a trazos | Cumple | — |
| Sensor de flujo y toma de presión proximales, junto al paciente | C p. 6 | N 2.3 (FS1 Hamilton 281637, U302 desde el lado del paciente); D-039 | Cumple | — |
| Cada gas: reductor → restricción fija → válvula on-off, descargando en un reservorio rígido con transductor | C p. 7 | N 2.1; esquema: Z → F → F → PR → CV → (PG) → OR → Y → T1, U303 | Cumple en N y en el dibujo. **Parcial en el `.kicad_sch`**: CV1/CV2 sin entrada en el netlist | R8-01 |
| Oído de garrafa nuevo y libre de grasa; diámetro según presión, flujo y régimen | C p. 7 | D-016, D-019, N 2.1 y sección A; PL-O2-01 (N 4) | Cumple | — |
| Reservorio rígido, metálico, compatible con O2, apto para la presión, con alivio (≥ 1 L sugerido) | C p. 7 | N 2.2 (T1 inox. 304, RV1 0,85 bar, U303), D-030, D-052 | Cumple. La tolerancia del alivio sigue abierta (D-052) | Pend. |
| Procedimiento para el flujo real de cada línea por velocidad de llenado | C p. 7 | Fase 3 (fuera de alcance). En la fase 8, la prueba análoga de N 5.3 | No aplica a la fase 8; el método análogo tiene un error sistemático | R8-03 |
| Sensor de flujo tipo Hamilton y toda su electrónica (transductor, acondicionamiento) | C p. 7 | D-039; E 3.3; SDP810 por I2C con pull-ups | Cumple | — |
| Transductor de Paw en la toma proximal | C p. 7 | U302 (MPX5010DP), tubo desde FS1 | Cumple | — |
| Celda galvánica con plug de audio y su acondicionamiento; potenciómetro como reemplazo | C p. 7 | D-033 a D-037; J301; D8 2.1 y 2.6 | Cumple | — |
| Componentes preferentemente en plaza | C pp. 7–8 | E 12 y N 8 (criterio de compra, plaza / equivalente / exterior) | Cumple | — |
| Mínimo en las entradas: reductores, filtros coalescentes, trampas de agua, transductores | C p. 8 | F1–F4, PR1/PR2 (D-054) | Cumple | — |
| Lista de materiales con proveedor, precio, **plazo de entrega** y alternativa de cada crítico | C p. 8 | E 12.1–12.5; N 8 | **Parcial**: E no tiene plazo y faltan precios; hay críticos sin alternativa | R8-09 |
| Antirretorno en cada entrada (sugerido) | C p. 8 | CV1/CV2 (N 2.1, D-055) | Cumple. En KiCad, entrada sin conectar | R8-01 |
| Materiales compatibles con O2 (sugerido) | C p. 8 | N 3 y 4 (AIGA 012/021, NASA) | Parcial: válvulas SMC fuera de los fluidos de su hoja | R8-08 |
| Acondicionamiento justificado por rango, resolución y ruido | C p. 8 | D8 1 (tabla por señal) | Cumple | — |
| LTspice solo de las etapas agregadas (celda; RC de los MPX) | C p. 8 | `OBL2 - Entrega/ltspice/` (6 `.asc` y gráficas); D8 2.7 y 3.4 | Cumple | — |
| Control: válvulas on-off y línea piloto | C p. 8 | E 3.2, 5.1–5.3 (IRLZ44N, E/P MD3100 con PWM de timer2) | Cumple | — |
| Alarmas críticas independientes del procesamiento (lo que toca al esquema) | C p. 8 | D2 (AC OK → `ALIM_FALLA`), D12 (riel de 24 V), A3 (batería) | Cumple | — |
| Buzzer propio del control para fallas, con pitido continuo ante watchdog | C p. 8 | BZ201 + pull-up que suena en reset (D-047); E 10 | **Parcial**: la instrucción de E 10 lo apaga después de un watchdog | R8-06 |
| Si el procesamiento falla, el control sigue ventilando | C p. 8 | RPi con DC/DC aislado propio (PS102, D-046) | Cumple (hardware) | — |
| Alarmas clínicas en el procesamiento con patrones IEC 60601-1-8 | C p. 8 | GPIO18 PWM → AO3400A → parlante (D-049). Parlante en lugar de buzzer, justificado | Cumple; nivel sonoro no verificado | — |
| UART por GPIO con puerto serie por software, teniendo en cuenta sus límites | C p. 9 | D8/D9 (D-048) | **Parcial**: SoftwareSerial se presenta como equivalente | R8-05 |
| Solución para los niveles distintos Arduino/RPi | C p. 9 | Dos BSS138 y simulación (E 7.3) | Cumple | — |
| Flag clínico/ingeniería; capa de sensores/actuadores separada (transferencias para ambos modos) | C p. 10 | D8 5; E 10 (A3 y D12 en modo ingeniería) | Cumple en lo que corresponde a la fase 8 | — |
| Señales que el banco simula, con equivalente real (dp, Paw, O2, reservorio, red) | C p. 10 | SDP810, MPX5010DP, celda, MPX5100DP, AC OK | Cumple | — |
| Alcance y limitaciones | C p. 11 | D8 8, E 11, N 7 | Cumple | — |
| Entregable: esquema neumático | C p. 11 | `esquema_neumatico.kicad_sch`, PDF, SVG | Cumple (R8-01 en el archivo KiCad) | R8-01 |
| Entregable: simulación LTspice del acondicionamiento | C p. 11 | `OBL2 - Entrega/ltspice/` | Cumple | — |
| Entregable: lista de materiales | C p. 12 | E 12, N 8 (sin unir) | Parcial | R8-09 |
| Esquema eléctrico general | Roadmap [R], no la consigna | `esquema_electrico/` | No aplica a la consigna; hecho | R8-21 |
| Simbología normalizada, con presiones, diámetros y flujos | Roadmap [R] (nota 04) | Biblioteca ISO 1219-1, notas y tabla de valores del esquema | Cumple | — |
| Limpieza para servicio con O2 | Derivado de C pp. 7–8 y RMVS Gas 4 | PL-O2-01 (N 4), basada en AIGA 012/19 | Cumple | — |
| Orden de componentes de cada línea | C p. 7, D-054 | Entrada → trampa → coalescente → regulador → antirretorno → oído → válvula | Cumple (R8-01 en KiCad) | R8-01 |
| RMVS Elec. 2c: batería ≥ 20 min | C p. 11; RMVS p. 7 | 104 min degradada; 36 min en la cota absurda (reproducido) | Cumple | — |
| RMVS Mon. 1a: alarma por falla de gas o de electricidad | RMVS p. 8 | D2 (AC OK); gas por firmware (D-028) | Cumple (hardware de red) | — |
| RMVS Mon. 1b: alarma con la máquina apagada en ventilación obligatoria (Must) | RMVS p. 8 | SW101 corta el bus; ningún buzzer queda alimentado | **No** | R8-07 |
| RMVS Vent 3d: alivio mecánico a 80 cmH2O (Must) | RMVS | RV2 sin modelo (D-057), con requisito subestimado | Parcial | R8-04 |
| RMVS Gas 1a/1b: mangueras ISO 5359 y sondas BS 5682/NIST | RMVS p. 6 | N 7 (declarado como limitación) | No (declarado) | — |
| RMVS Gas 3d: salida macho de 22 mm rígida, no plástica | RMVS p. 7 | N 2.3 y 8.4 (conector metálico) | Cumple | — |
| RMVS Gas 4: materiales con seguridad biológica y para O2 a baja presión (Must) | RMVS p. 7 | N 3 y 4 | Parcial | R8-08 |
| RMVS *Infection control* 4: HMEF entre máquina y paciente | RMVS p. 7 | F5 en la salida del gabinete | Cumple (nota en R8-20) | R8-20 |
| RMVS App. B, entradas a presión: filtro ≤ 100 µm, fuga inversa < 100 mL/min, rótulo de gas y presión, "High-Flow Device" | RMVS p. 15 | Trampa de 5 µm; CV1/CV2 y ensayo 5.5; N 7 | Cumple | — |
| RMVS Elec. 2a (enchufe del Reino Unido) | RMVS p. 7 | IEC C14 y 230 V | No aplica (Uruguay) | — |
| RMVS Elec. 2b y 2e (PAT/IEC 62353, emisiones) y App. B IP22 | RMVS pp. 7 y 14 | E 11 declara que no hay ensayos de CEM ni de seguridad eléctrica; IP22 no se trata | No verificado | — |

---

## 3. Hallazgos

Severidad:

- **bloqueante**: impide cerrar la fase o hace falsa una afirmación central;
- **importante**: hay que corregirlo antes del informe o de la defensa;
- **menor**: redacción, consistencia, precisión.

Los números de línea corresponden al estado de los archivos del 20/11/2026 a las 10:37.

### 3.1 Bloqueantes

Ninguno.

### 3.2 Importantes

| ID | Archivo:línea | Evidencia | Impacto | Corrección propuesta |
|---|---|---|---|---|
| R8-01 | `OBL2 - Entrega/informe/esquema_neumatico/esquema_neumatico.kicad_sch:4274-4284` (cable PR1 → CV1, y su gemelo en y = 125); N:38 | **En el netlist del `.kicad_sch` neumático, CV1:1 y CV2:1 quedan sin conexión.** La red de PR1:2 solo contiene a PR4:1, y la de PR2:2 solo a PR3:1 (`kicad-cli sch export netlist`, en una copia en el scratchpad). El ERC da `pin_not_connected` en "Symbol CV1 Pin 1 @(84,19 mm, 70,00 mm)" y en CV2. **Causa:** el cable de PR1:2 a CV1:1 es un solo tramo, de (72,35; 70) a (84,19; 70), y la toma del piloto cae en el medio, con una unión en (76; 70). KiCad parte el cable en esa unión, y el segundo tramo, con extremos fuera de la grilla, queda sin conectar al pin. **Prueba:** partiendo el cable en dos tramos explícitos (72,35→76 y 76→84,19) en la copia, el netlist une CV1:1 con PR1:2 y PR4:1, y lo mismo pasa con CV2. El PDF probablemente se ve bien: no se miró, por estar fuera de alcance | El archivo fuente del entregable dice que la línea principal de cada gas está abierta entre el regulador y el antirretorno. Cualquiera que abra el proyecto y mire el netlist o el ERC lo ve. N:38 dice que "el generador controla que ningún puerto quede en medio de una línea sin unión", pero ese control no detecta este caso, y el ERC, que sí lo detecta, se declara inútil | Partir a mano los dos cables en la unión: es una edición de dos líneas del `.kicad_sch`, sin regenerar. También se puede poner la toma sobre la grilla de 1,27 mm. Agregar un control de netlist para el neumático, como `verificar_esquema.py`, con la lista de puertos esperada. En N, aclarar qué errores del ERC son esperables (líneas a trazos a sensores y piloto, referencias FUGA/PAC) y cuáles no |
| R8-02 | N:396 (paso 5 de 5.3); Reg:1032 (D-053) | El criterio de ajuste es "d_eq … 2,75 ± 0,05 mm", con d_eq medido con el reservorio en 0,7 y 0,6 bar y el puerto abierto (Paw = 0). **(1)** `dimensionado.py --orificio 2.70` da "pausa 45 ms >= 50 ms" **[FALLA]**, y `--orificio 2.72` da 50 ms, también FALLA. El borde inferior de la tolerancia ya incumple D-013 con un orificio ideal: 2,75 era "el menor de la grilla con pausa ≥ 50 ms". **(2)** El conjunto en serie no tiene la curva de un orificio. Con mi script (`proc53.py`, funciones de `neumatica_calculos.py`), el d_eq mínimo en la banda (reservorio 0,45, Paw 70) es un **1,5 % menor** que el medido en las condiciones de 5.3. Por ejemplo, OR3 = 2,85 mm (C y b) da 2,780/2,766 mm medidos y 2,731 en la banda | El procedimiento puede dar por bueno un conjunto con pausa de ~35–45 ms en la esquina: medido en 2,70, en la banda queda en ~2,66. Eso contradice D-013 y D-053, que piden 53 ms ≥ 50 | Fijar la ventana de aceptación en la condición de medición, no sobre el valor nominal. Con los modelos actuales, el medido tiene que quedar en **~2,77–2,83 mm**: abajo, 2,725 mm (pausa ≥ 50 ms) / 0,985; arriba, el pico de 103,9 L/min se alcanza en ~2,85 mm con el factor de la banda. O medir también con Paw alta (puerto con restricción). D-053 está en Propuesta: lo decide el grupo |
| R8-03 | N:394 ("n = (V/RT)·dP/dt"); N:400 (prueba análoga para V_O2/V_AIRE) | El vaciado de 0,8 a 0,6 bar por ~2,75 mm saca ~0,2 L atm en **~0,12 s**, y el llenado por un oído es parecido. Un termo metálico de 1 L no intercambia calor en ese tiempo, así que el proceso es casi adiabático. En ese caso dP/dt = γ·(RT/V)·ṅ, con γ = 1,4 para aire y O2. Calcular ṅ con la fórmula isotérmica **sobreestima el caudal hasta un 40 %** (√1,4: hasta un 18 % en d_eq). El banco no lo muestra, porque modela el reservorio isotérmico [M §3.1] y "a temperatura constante" [M §10.2]. *Es un argumento físico; no hay hoja que lo cuantifique para este termo* | En el equipo construido, el ajuste de OR3 por 5.3 podría dejar el orificio hasta un 18 % más chico que lo buscado: fuera de la pausa de D-013 por mucho. La misma objeción alcanza a la calibración de las líneas por velocidad de llenado (fase 3), que los documentos de la fase 8 dan por exacta (N:112, D-059) | Medir el cambio de presión **en equilibrio térmico**: abrir un tiempo conocido, cerrar, esperar a que P se estabilice y usar Δn = V·ΔP_eq/(R·T), con la temperatura ambiente. O medir el exponente politrópico con una apertura de prueba. Agregarlo a N 5.3 y a las limitaciones, y avisar al carril de calibración (fase 3) |
| R8-04 | N:139, N:503 ("≥ 48 L/min"), N:404 (ensayo 5.4 con el reservorio en 0,8 bar); Reg:1111 (D-057) | D-057 especifica RV2 por "47,5 L/min (aire, reservorio en 0,8 bar)". Pero el peor caso de la ocluida que usa el mismo documento es **el reservorio en 0,975 bar** (línea trabada, N:170; `neumatica_calculos.py` H). Con el modelo del banco, `paw_ocluido` da: 0,975 bar, aire, 2,75 mm → **56,0 L/min** por el alivio; cota alta de OR3 (2,803 mm) → **59,3**; conjunto OR3 2,85 + VX214 (C y b) → **59,1**. Aun con 0,8 bar, la cota alta da 50,5 L/min, más que el "≥ 48" de la lista | El requisito de la pieza crítica abierta, y su ensayo, quedan ~25 % por debajo del caso con el que se justifica el margen de 79 cmH2O (D-021, D-053). Una válvula que cumpla 48 L/min con 1 cmH2O de sobrepresión no garantiza ≤ 80 cmH2O en ese caso | Especificar RV2 para ≥ 60 L/min con ≤ 1 cmH2O sobre la apertura, y hacer el ensayo 5.4 también con el reservorio en su máximo (línea trabada). O justificar por qué la ocluida de RMVS se evalúa solo en condición normal (0,8 bar) y separar los dos casos en D-021/D-057. D-057 está en Propuesta |
| R8-05 | E:58, E:127, E:500; Reg:939 (D-048) | El esquema y D-048 presentan SoftwareSerial como equivalente a AltSoftSerial en D8/D9. El enlace con el banco es por la UART por hardware a **250 000 baudios**: un byte cada 40 µs, con el búfer de 2 bytes de la USART más el registro de desplazamiento. M §10.1 pide "leer el puerto serie en cada vuelta del lazo". La SoftwareSerial de Arduino deshabilita las interrupciones durante cada byte que transmite, y su recepción ocupa la interrupción durante el byte entero: ~1 ms a 9600 baudios, ~170 µs a 57 600. En ese tiempo llegan del banco entre 4 y 26 bytes y se pierden. *Esto sale de la implementación de la biblioteca, no de un documento de la carpeta: lo tiene que confirmar el carril de firmware.* AltSoftSerial usa el timer1 y no bloquea las interrupciones por byte | Con SoftwareSerial, las tramas S llegarían truncadas: `TRAMA_INVALIDA`, plazos vencidos (el banco tolera ≤ 5 %) y respuestas A tardías, justo cuando hay tráfico con la RPi | En E 10 y en la nota de E 2, pedir **AltSoftSerial**, y dejar SoftwareSerial solo si se demuestra en el banco, con tráfico continuo hacia la RPi, que no hay pérdidas. No cambia el esquema. D-048 está Vigente: se reporta, no se cambia |
| R8-06 | E:499 ("D7: escribir LOW en el `setup()` lo antes posible"); E:426; Reg:923 y :930 (D-047) | C p. 8: el buzzer propio se reserva para "pérdida de comunicación…, activación del watchdog o cualquier evento no esperado. **Ante esa falla, el buzzer queda activado con un pitido continuo**". El pull-up lo hace sonar mientras el Uno está en reset. Pero después de un reset por watchdog la firmware arranca otra vez, y la instrucción de E 10 lo apaga en el `setup()` | El watchdog, que es una de las tres fallas que la consigna nombra, quedaría como un pitido corto. No cumple "queda activado" | Agregar a E 10: leer la causa del reset al arrancar (bit WDRF de MCUSR) y, si fue el watchdog, dejar D7 en alto y mandar `E,…,WATCHDOG`. **A verificar con el carril de firmware:** el cargador de arranque del Uno puede borrar MCUSR antes de que corra el programa (Optiboot lo pasa en un registro), así que hay que comprobarlo en la placa |
| R8-07 | E:89 ("SW101 está después de la fuente"), E:520; `notas_diseno_documentacion/07_rmvs001.md:79` | RMVS p. 8, *Monitoring and Alarms*: "Must alarm at: … b. Machine switched off while in mandatory ventilation mode". SW101 corta el bus +13V8: Uno, RPi, BZ201 y el parlante quedan sin alimentación, así que apagar el equipo en plena ventilación es silencioso. E:520 solo dice que "RMVS pide alarma por falla de la alimentación de red, que sí está cubierta". La nota 07 lo marca como Parcial con la trama E `REINICIO`, pero esa justificación no aplica al apagado por SW101 | Incumplimiento de un **Must** que nace de una decisión de hardware de esta fase (D-040/D-042) y que E no declara | Elegir y documentar. (a) SW101 como entrada al Arduino ("pedido de apagado"), con confirmación desde la interfaz, y corte real recién después; más un buzzer con reserva propia (el supercapacitor que ya menciona E:520). (b) Declararlo como incumplimiento en E 11 y en la matriz RMVS, con la mitigación. Las decisiones son Vigentes: se reporta |
| R8-08 | E:588 (columna "Componente": "apta para O2"); N:58, N:273 | Catálogo SMC VX21/22/23: los fluidos aplicables son "Air, Water, Oil, Steam" y "Medium vacuum" (pág. 1 (PDF 2), tabla *Applicable fluid*). Precauciones: "Material depends on fluid. Select optimal models for the fluid" (pág. 44 (PDF 48)). **El oxígeno no figura.** La alternativa Bürkert 6013 declara como fluido "technical vacuum, **neutral gases** and liquids" (DS6013, PDF 4). N:273 dice correctamente que "sin aceite no es limpia para O2", pero no que el O2 queda fuera de la hoja | El equipo usa la VX214 con hasta 100 % de O2. RMVS Gas 4 (Must) pide materiales con seguridad para O2 a baja presión. Escribir "apta para O2" atribuye al fabricante algo que su hoja no dice | Quitar "apta para O2" y marcar el uso con O2 como **supuesto**, apoyado en los materiales (latón y FKM, AIGA 021) y en PL-O2-01. Consultar a Seler si SMC ofrece una versión para O2, o elegir una válvula declarada para O2 (por ejemplo, la versión "Oxygen" de Bürkert que IA-017 menciona por Tameson). Llevarlo a la matriz RMVS (Gas 4) |
| R8-09 | E:552, E:576, E:586, E:620 (encabezados de 12.1, 12.2, 12.3 y 12.5); N:501, N:521, N:523 | C p. 8: "lista de materiales con proveedor, precio, **plazo de entrega** y una alternativa para cada componente crítico". **(1)** Ninguna tabla de E tiene columna de plazo. **(2)** 12.2 y 12.3 no tienen columna de precio, y en 12.1 los críticos de Digi-Key (PS101, PS102, PS103, U202, Q403) figuran con "—". **(3)** En N 8 hay críticos sin alternativa: el tapón metálico (N:501), el conector de salida (N:523), el HMEF (N:521) y RV2, sin modelo. D8:306 solo registra como pendiente la unión de las tres listas | La lista no cumple hoy las columnas que pide la consigna | Agregar a E la columna de plazo, con el mismo criterio de **supuesto** por tipo de proveedor que usa N 8 ("1–3 días", "2–3 semanas"…). Poner "A cotizar" donde falta el precio. Dar una alternativa a cada crítico (por ejemplo, un tapón soldado o roscado de otro termo; un conector de 22 mm de otro proveedor médico; otro HMEF) |

### 3.3 Menores

| ID | Archivo:línea | Evidencia | Impacto | Corrección propuesta |
|---|---|---|---|---|
| R8-10 | E:365 | El divisor de A3 consume 13,8 V / 133 kΩ = 0,104 mA, o sea **74,7 mAh por mes = 0,83 % de 9 Ah**, no "0,1 %". La conclusión, menos que la autodescarga de < 3 % por mes, sigue en pie | Cifra errada | Corregir a "~0,8 % de 9 Ah por mes" |
| R8-11 | E:190–191, E:207; Reg:820–821 | Los picos de 53,2 W y 59,4 W no salen de las cargas de 4.2. Con las cargas actuales (RPi 21,1 + E/P 4 + 1,2 + 0,5) dan **38,8 W** con dos válvulas (2 × 4,5 / 0,75) y **44,8 W** con tres. Con las bobinas viejas de la nota (20,6 / 30,9 W) dan 47,4 / 57,7, tampoco 53,2 / 59,4. La autonomía con 53,2 / 59,4 se reproduce (43 / 36 min) | Conservador, pero el cálculo no se puede rehacer desde el documento | Rehacer la tabla con las cargas actuales (71 y 59 min degradada), o explicar de dónde salen 53,2 y 59,4 |
| R8-12 | N:79, N:273, N:315, N:559; E:588; Reg:1041, :1051, :1152, :1156 | Las páginas del catálogo SMC se citan con dos numeraciones. 3, 5, 10 y 11 son números impresos y son correctas. "pág. 37" (glosario, "oil-free") es la **35** impresa (PDF 39); "pág. 38" (fórmulas de ISO 6358) es la **36** (PDF 40); "pág. 45" (corrosión bajo tensión) es la **43** (PDF 47). La pág. 3 impresa remite al glosario "on page 35" | Citas que no se encuentran | Unificar en números impresos: 35, 36 y 43 |
| R8-13 | `respirador.kicad_sym` (SD-25A-5, SD-25A-24, PSC-100A, buzzer); E:17 ("Pines tomados de las hojas de datos") | **(1)** SD-25: el símbolo numera 1 +Vin, 2 −Vin, 3 +Vo, 4 −Vo, y la hoja da 1 −Vo, 2 +Vo, 3 FG, 4 +Vin, 5 −Vin (hoja SD-25, pág. 2). Además, el borne FG no está en el símbolo. **(2)** PSC-100: la hoja da los pines de CN2 en pares (1,2 −V; 3,4 +V; 5,6 Bat+; 7,8 Bat−), y el símbolo tiene solo 1, 3, 5 y 7. **(3)** BZ201 es un buzzer de 2 pines, pero el KY-012 tiene 3 (S, +, −): la conexión de S a +5V que describe E:100 no está en el netlist | El armado no puede seguir el número de pin del esquema, y FG queda sin destino. (1) ya está en IA-018 | Corregir los símbolos (cambia la numeración de pines y obliga a actualizar `conexiones_previstas.json`), o poner una nota visible de que el armado sigue la hoja. Agregar FG (a tierra del gabinete) y el pin S del módulo |
| R8-14 | `conexiones_previstas.json`; E:90 | D-046 dice que la única unión de masa entre la RPi y el Arduino es el hilo GND del cable. En el netlist, los GND de J402 (RPi) están en la misma red GND que el Arduino; J102 (USB-C) está en GND_RPI, sin vínculo con J402; y Q403/LS401 vuelven a "GND". Comparar contra las conexiones previstas no puede verificar esa topología | La afirmación central de D-046 no se refleja en el esquema ni se verifica | Dar al lado de la RPi una red propia (J402 GND, J102:2, Q403, R406) y unirla a GND solo a través de J401:4, con un NetTie que represente el hilo |
| R8-15 | E:81 ("F104 4 A"); valor de F104 en el netlist: "4 A"; E:624 ("4 A lento") | El esquema y el diagrama no dicen "lento" para F104; la lista de materiales sí | Inconsistencia de valor | Poner "4 A lento" en el valor de F104 |
| R8-16 | E:588–589 (alternativa Bürkert); N:101 | DS6013 (pág. 20): las 137828 y 137832 tienen **bobina de 8 W**, no de 4,5 W. Tres bobinas son 24 W, el 91 % de los 26,4 W de PS103, por encima de la reducción de la serie SD-25A (70 % a 60 °C y 80 % a −10 °C, curva de la hoja). En el presupuesto, 0,85 × 8 / 0,75 = 9,1 W, más que la cota de 8,8 W | La alternativa de un componente crítico no está evaluada contra el convertidor ni contra la autonomía | Agregar la potencia de bobina a la columna de alternativa y verificar PS103 (con dos válvulas, 16 W = 61 %, alcanza; con tres, solo en falla) |
| R8-17 | N 2.5 (N:220) y N 7 | Catálogo SMC, pág. 10 (PDF 12): "if the pressure in port 2 is higher than port 1, the valve will not be able to block the fluid". Para V_INSP: con una falla total de gas (reservorio por debajo de Paw), la válvula cerrada deja volver el gas del paciente al reservorio durante la espiración. El banco la modela ideal | Comportamiento real no declarado | Agregarlo a "lo que el banco no modela" y a las limitaciones (la detección por `GAS_FALLA`/`PAW_BAJA` ya cubre el caso) |
| R8-18 | E:336 | **Retirado el 20/11 (sección 7): la nota de ±30 mA es de la corriente de inyección.** La hoja ATmega328P Automotive, en los máximos absolutos, dice "Maximum current per port = ±30 mA". El "100 mA por grupo" que cita E es la nota de IOL en régimen. D4–D7 (puerto D) pueden tener picos simultáneos de carga de compuerta de 4 × 15 mA = 60 mA durante microsegundos | Riesgo bajo: es un transitorio de µs | Citar el límite por puerto y, si se quiere margen, no conmutar las tres válvulas en la misma instrucción |
| R8-19 | Reg:910 (D-046); Reg:770 (D-040) | D-046 justifica la masa separada con "una válvula de ~1 A"; con las bobinas de 24 V son 0,19 A. D-040 habla de un "convertidor elevador": la SD-25A-24 es un DC/DC aislado que, en este uso, eleva | Texto desactualizado | Actualizar a ~0,2 A (el argumento sigue valiendo por los flancos de conmutación) |
| R8-20 | N:141; esquema neumático (F5 en la salida del gabinete) | RMVS *Infection control* 4 pide un "HMEF-bacterial-viral filter between the machine and patient", y la posición cumple. Pero en una rama única con la válvula espiratoria junto al paciente, el gas espirado no vuelve por F5: ahí actúa como filtro bacteriano/viral, sin intercambio de calor ni de humedad | Puede confundir en la defensa ("¿quién humidifica?") | Aclarar que en esa posición es un filtro bacteriano/viral, y declarar la humidificación (gas seco) en las limitaciones |
| R8-21 | `notas_diseno_documentacion/00_indice.md:47` y :73; `04_fase8_esquema_neumatico_y_materiales.md:30`; Reg:1069 | **(1)** El índice lista "Esquema eléctrico general" entre los "Entregables de la consigna [C p.11-12]", y la consigna no lo pide: es del roadmap. **(2)** La lista de control de la fase 1 está toda sin marcar, aunque la fase está cerrada. **(3)** D-054 dice que impacta en la nota 04 (orden de los filtros), y la nota sigue mostrando coalescente → trampa | Índice desactualizado | Marcar el origen [R] del esquema eléctrico, actualizar la lista de la fase 1 y anotar en la nota 04 que D-054 cambió el orden |
| R8-22 | `Diseño/neumatica_calculos.py:96` | La sección C imprime "evacúa ~40 L/min", y las filas de arriba dan 47,5 L/min (ver también R8-04) | Texto de salida inconsistente | Corregir el texto, o calcularlo |

### 3.4 Verificado sin observaciones

Esto ya no hace falta volver a revisar.

- **ERC y netlist del esquema eléctrico.** ERC 0 errores y 0 avisos. Netlist idéntico a las conexiones previstas: 116 redes, 66 previstas, 40 pines sin conexión. Coincide con E 8.
- **El netlist representa lo que describen E y D8:**
  - etapas de las válvulas: compuerta con 330 Ω, 100 kΩ a GNDPWR y UF4007 con el cátodo en +V_VALV;
  - piloto: filtro de 2 polos, LM358B con G = 1 + 4,99/10, 100 Ω al CMD, unidad B como seguidor a GND, U203 con 0V y COM en GNDPWR;
  - buzzer: pull-up del lado de la compuerta. Con D7 en bajo la compuerta queda en 0,16 V, por debajo de 0,8 V;
  - AC OK: 1 kΩ, 10 kΩ y 100 nF a D2, con CN3-2 a GND;
  - divisores de A3 y D12;
  - celda, MPX y SDP810, con los pines correctos;
  - conversor de nivel y alarma de la RPi;
  - pines del Uno: D2–D9, D12 y A0–A5 sin repetir. Los timers son correctos: OC2B = D3, OC2A = D11, OC0A/B = D6/D5, OC1A/B = D9/D10, ICP1 = D8.
- **Hojas de datos.** Coinciden todas las cifras citadas de:
  - **PSC-100A:** 4,75 A (0–7 A), CH2 2,5 A, 100,05 W, corte a 10 ± 0,5 V, AC OK de 30 V / 1 A, "−V and Bat− can not be shorted", CN1 1 AC/N, 3 AC/L;
  - **SD-25:** 9,2–18 V, 24 V ± 1 %, 1,1 A, 26,4 W, 75 % (y 71 % del SD-25A-5), arranque de 2,5 s, sobretensión de 31,5–37,5 V, hipo, −10 a +60 °C, 1,5 kV CA;
  - **RT1290:** tabla a potencia constante hasta 11,1 V, 2,7 A, flote de 13,7–13,9 V, < 3 % por mes. NP7-12: 1,75 A;
  - **IRLZ44N:** 0,025 / 0,035 Ω, 1–2 V, 48 nC, 55 V. UF4007: 1,7 V, 75 ns;
  - **L7809C**, tabla 14: 8,64–9,36 V y 8,55–9,45 V, 8 mA, 2 V. MC7809C: 8,65–9,35 V;
  - **LM358B:** 1,61 V a 5 mA, ±3 / ±4 mV, −35 nA (−50 nA en todo el rango de temperatura: el offset del piloto pasa de 0,12 a 0,14 cmH2O, sin efecto). LM358: 3 V, 7 mV, 250 / 500 nA;
  - **BSS138:** 0,8–1,5 V, 6 Ω con 4,5 V, 27 pF, 0,22 A. **AO3400A:** 0,65 / 1,05 / 1,45 V, < 48 mΩ con 2,5 V, 630 pF, ±12 V. 1N5819: 0,34 V a 0,1 A;
  - **ATmega328P Automotive:** VOH 4,1 V a 20 mA, VIH 0,6 Vcc, VIL 0,3 Vcc, pull-up de 20–50 kΩ, tabla 28-8;
  - **Pi 4**, tabla 3: VOH = VDDIO − 0,4 V con 2 mA, VOL 0,4 V, CIN 5 pF;
  - **SDP8xx:** pines 1 SCL, 2 VDD, 3 GND, 4 SDA; hasta 5,5 V. MPX5010: pines 4–6 internos;
  - **SGX-VOX:** 9–13 mV, < 5 s, ≥ 10 kΩ, 500–2000 mbar, < 2 %, 375 000 %O2·h, 0,3 % por 1 % de CO2;
  - **MD3100 / T3110:** opción de 12 V, 80 / 250 mA, 0–10 V sobre 10 kΩ, ≤ 20 psig de entrada para salidas de hasta 5 psig, 35,4 L/min, partes mojadas, limpio para O2, falla hacia arriba o hacia abajo como versión especial, código 14;
  - **SMC VX214:** C, b y Cv de la pág. 10, bobina de tamaño 1 de 4,5 W y ±10 % (pág. 3), códigos B/F + A (24 V CC con cable) + A (rosca G) en la pág. 11;
  - **Bürkert:** 137828 / 137832 con kv 0,16 / 0,30;
  - **Circle Seal L500:** 0,2–15 psig, asiento 32 = Viton, resorte de 302, caudales. **Swagelok RL3:** ±0,20 bar o ±5 % entre 15 y 26 °C;
  - **Hamilton 281637:** 0–180 L/min, < 0,03 cmH2O/(L/min), < 11 mL. **WITT:** limpio según EIGA 33 / CGA G-4.1. **SMC AF/AFM:** 5 µm / 0,3 µm al 99,9 %, juntas lubricadas;
  - **AIGA 012:** 23,5 %, −40 °C y 5 mg/m³, ±0,2 de pH, prueba de olor en uso médico, 220 mg/m², 22 partículas/m² de 500–1000 µm, 825 por m², pelusa de 2000 µm;
  - **AIGA 021:** 20,68 MPa, 1,38 MPa con ≥ 3,18 mm, < 0,21 MPa. **NASA:** tablas 1 y 2.
- **Cálculos propios.** Coinciden con los documentos:
  - cadena de la celda: G = 64,4; 63,76; 4,47 V; τ = 49,2 ms; fc = 3,23 Hz; α = 0,184; 117–170 y 560–810 cuentas; umbrales de 104 y 183;
  - divisor de D12: 4,33 V, 16,6 V y 8,3 V, 1,8 ms, 70 µA;
  - corrientes de los GPIO; parlante: 143 mA, 82 mW, 0,28 / 0,55 W;
  - L7809: 0,43 / 0,55 W;
  - escala del piloto: 7,495 V → 76,2 cmH2O; 7,347 V → 74,6.
- **Logs de las simulaciones del esquema.**
  - `piloto_pwm.log`: 0,156 mV y 548 mV pp con 51; 0,10 mV y 207 mV con 17; 7,3466 V con 255; 39 mV con 0.
  - `conversor_nivel.log`: 46 / 74 mV; 1,735 mA; 0,98 / 0,19 µs; 11 / 9 ns; 0,13 / 0,035 µs.
- **Banco.**
  - Los documentos, scripts y esquemas de la fase 8 no nombran sano, sdra, epoc ni lote01.
  - Las dos copias de `equipo.json` son idénticas y coinciden con N y con `neumatica_calculos.py` (2,5 / 1,7 / 1,0 / 0,85 / 2,75 / 75 / 78).
  - Lo que E 10 le pide a la firmware es compatible con M y con el protocolo: `din` bit 0 = !D2; `ALIM_FALLA` filtrado 1 s, dentro de los 60 s; trama E `OTRO`, que es un código válido y de menos de 64 caracteres; D12 y A3 sin señal del banco en modo ingeniería. Las excepciones son R8-05 y R8-06.
- **Componentes del neumático contra la lista de materiales.** Cada componente de N 8 con símbolo está en el esquema. Los que no tienen símbolo son caños, racores, mechas, cinta, tapón y conector, y figuran como líneas o notas. Lo que el esquema tiene y la lista no son Z1/Z2 (fuentes), FUGA y PAC, que no son piezas. Las válvulas, el E/P y los sensores están en E 12.

---

## 4. Comandos y resultado

Las rutas `S/…` son relativas al scratchpad de la sesión, `C:\Users\sacos\AppData\Local\Temp\claude\ab2717f8d53a6088\eaed9acf-8f93-48d3-a593-6f9d1ac3a75c\scratchpad\`. Es temporal: si se quieren conservar los scripts, hay que copiarlos.

| # | Comando | Resultado |
|---|---|---|
| 1 | Copia de la consigna a `S/consigna.pdf` y extracción de las pp. 5–12 con pymupdf | Texto en `S/consigna_p5_12.txt` |
| 2 | `py -3.11 Diseño/kicad_scripts/verificar_esquema.py S/ee` (copia de la carpeta del esquema eléctrico, para no sobrescribir `erc.rpt`, el netlist, el PDF y los SVG de la entrega) | Código 0. "ERC: Encontradas 0 infracciones"; "Netlist: 116 redes; previstas 66; pines sin conexión marcados 40"; "Netlist idéntico a las conexiones previstas"; PDF y SVG ok (en la copia) |
| 3 | `diff` del netlist generado contra `esquema_electrico.net` de la entrega | Solo cambia la ruta de la biblioteca |
| 4 | `py -3.11 S/scripts/dump_net.py esquema_electrico.net` | Componentes y redes con nombre de pin (`S/net_dump.txt`), base de la revisión de 3.4 |
| 5 | `py -3.11 Diseño/neumatica_calculos.py` | Código 0. Secciones A–H iguales a las tablas de N: 2,419 bar; 106 / 44 / 16 / 4 mbar/m; 47,5 L/min; ventana de 0,818–0,914 bar; 44–65 mL/min; −0,1 %; OR3 2,85: −1,4 / +3,9 % y 78,985 / 78,993; banco 78,933 (`S/out/neumatica.txt`). Imprime oído equivalente de 1,699 mm (N usa 1,698, redondeado hacia abajo) |
| 6 | `py -3.11 Diseño/dimensionado.py` | 10 + 6 OK; pausa de 58 ms; pico de 97,1; ocluida de 78,93 |
| 7 | `dimensionado.py --oido 1.698 --orificio 2.75` / `--oido 1.698 --orificio 2.731` / `--oido 1.699 --orificio 2.731` | Pausa de 57 / 53 / 53 ms; todos OK |
| 8 | `dimensionado.py --orificio 2.803` / `--orificio 2.731` / `--orificio 2.692` | Pico de 100,7 (OK) / pausa de 53 (OK) / **pausa de 42 ms, FALLA, código 1** (como dice N) |
| 9 | `dimensionado.py --orificio 2.70` / `2.72` / `2.725` / `2.80` / `2.85` | Pausa de **45 (FALLA)** / **50 (FALLA)** / 51 / 70 / 82 ms; pico de 93,7 / 95,0 / 95,4 / 100,4 / 103,9 (R8-02) |
| 10 | `py -3.11 S/scripts/proc53.py` | d_eq medido en 5.3 contra el d_eq mínimo y máximo en la banda para OR3 de 2,75 a 2,90 mm; relación de 0,984–0,988 (R8-02) |
| 11 | `kicad-cli sch export netlist` y `sch erc --severity-all` sobre una copia del esquema neumático | **CV1:1, CV2:1 sin conexión**; ERC con 12 errores y 79 avisos (`pin_not_connected` en CV1/CV2, líneas a trazos de sensores y piloto, cable de la leyenda, anotación de FUGA/PAC y puntos fuera de grilla) |
| 12 | `py -3.11 S/scripts/split.py` y netlist del esquema modificado en la copia | Con el cable partido en dos tramos, CV1:1 queda con PR1:2 y PR4:1, y CV2:1 con PR2:2 y PR3:1 (R8-01) |
| 13 | Script en línea con `dimensionado.paw_ocluido` y `neumatica_calculos.serie` | Alivio de 47,5 / 50,5 L/min con 0,8 bar (2,75 / 2,803 mm); 56,0 / 59,3 con 0,975 bar; conjunto 2,85 + VX214: 49,0 / 59,1 (R8-04) |
| 14 | Script en línea: autonomía (interpolación log-log de la RT1290) y presupuesto | 28,6 W → 2,74 h y 104 min; 53,2 → 43 min; 59,4 → 36 min; cargas actuales: 38,8 / 44,8 W; divisor: 0,83 % por mes (R8-10, R8-11) |
| 15 | `py -3.11 S/scripts/extract_ds.py` (texto de las 40 hojas) y páginas renderizadas como imagen (PSC-100, SD-25, RT1290, IRLZ44N, UF4007, SMC págs. 3, 10 y 11) | Fuente de la sección 3.4 y de R8-08, R8-12, R8-13 y R8-16 |
| 16 | `grep` de sano / sdra / epoc / lote01 en los archivos de la fase 8; `diff` de las dos copias de `equipo.json` | Sin coincidencias; copias idénticas |
| 17 | Lectura de `Diseño/simulaciones_esquema/*.log` | Coinciden con E 5.3 y 7.3 |

---

## 5. Lo que no se pudo verificar

- **El PDF y el dibujo de los esquemas**, por estar fuera de alcance. En particular, no se miró si el PDF neumático muestra continua la línea del regulador al antirretorno (R8-01): el defecto está en la conectividad del archivo.
- **LTspice.** No se volvieron a correr las simulaciones (ni los `.asc` de la entrega ni los `.cir` del esquema): solo se leyeron los `.log`. La celda y los MPX se verificaron por cálculo a mano (3.4).
- **Fuentes web.** No se consultaron en esta revisión: precios, stock y plazos de electronica.uy, Fable y Bertoni, Digi-Key, Mercado Libre, Seler, Temac y Tameson; la página del KY-012 y la del parlante (los datos de 3,5–5,5 V, < 25 mA y 2300 Hz salen de esa página y no hay copia en `datasheets/`); la ficha GUDID del circuito Intersurgical; la hoja de la SMC VR1210F (material contradictorio, ya declarado); los reductores SMC IR/ARJ.
- **Hojas que faltan en `Diseño/datasheets/`:** Parker 0300-2 / PF501 (ya declarado), 2N7000 y 1N4007 (equivalentes de plaza), SMC VR1210F, IR/ARJ e ITV0010, OPA333, MCP6V01, SGX-AOX, IRLB8721 y Si2302 (alternativas).
- **Normas que no están en la carpeta:** IEC 60601-1-8 (150–1000 Hz y ≥ 4 armónicos: correcto según lo que conozco de la norma, pero sin texto a mano), ISO 15001, ASTM G93, ISO 1219-1 e ISO 6358. Las fórmulas de ISO 6358 sí se verificaron en el catálogo SMC.
- **El comportamiento de SoftwareSerial y del cargador de arranque** (R8-05 y R8-06) sale de las bibliotecas y del cargador de Arduino, no de un documento de la carpeta. Hay que confirmarlo en la placa.
- **El error adiabático de R8-03** es un argumento físico; su tamaño real depende del termo y solo se mide construyendo.
- **El orificio inspiratorio real.** Que C y b de SMC escalados para el O2 reproduzcan el conjunto real es un supuesto del diseño; la revisión usa los mismos modelos.

---

## 6. Pendientes que ya figuran en los documentos

| Pendiente | Dónde figura | ¿Sigue abierto? |
|---|---|---|
| Alivio del circuito RV2 sin modelo comercial verificado | D-057 (Reg:1119), N 2.3 y 8.2, D8:305 | **Resuelto el 20/11** (D-064): Circle Seal serie 500 en 76 cmH2O ±5 %; el requisito de caudal se retira porque RMVS no lo pide, y la falla de V_INSP la cubre D-065 |
| Tolerancia de apertura del alivio del reservorio (Circle Seal L500) | D-052 (Reg:1024), N 2.2 y 6 | **Resuelto el 20/11** (D-063): Generant VRV de ±5 % en 0,865 bar (0,822–0,908, dentro de la ventana). La L500 queda como alternativa |
| Hoja Parker 0300-2 (filtros de inoxidable de la línea de O2) | N 6, IA-016, IA-017, D8:305 | **Abierto:** no está en `Diseño/datasheets/` |
| Numeración de pines de los símbolos SD-25A-5 / SD-25A-24 | IA-018 | **Abierto:** el símbolo sigue con 1 +Vin, 2 −Vin, 3 +Vo, 4 −Vo (netlist). Además: FG, CN2 de la PSC-100 y KY-012 (R8-13) |
| PS103 como punto único de falla de las tres válvulas | E:519 | **Abierto** (declarado): D12 lo detecta en ~100 ms, sin redundancia |
| PSC-100A como punto único de falla | E:213, E:518 | **Abierto** (declarado) |
| Sin alarma con pérdida total de energía | E:520 | **Limitación conocida** (aceptada por Santiago el 20/11; E 11); relacionado con R8-07 |
| Confirmaciones del MD3100: ±0,5 % del rango, respuesta ≤ 30 ms, 13,8 V con la opción de 12 V, código de falla hacia abajo, versión limpia para O2, precio y plazo | E 12.4, E 9 | **Abierto.** Además, la ficha lista rangos estándar desde 1 psig: 0–40 inH2O no figura, y Marsh tiene que confirmarlo |
| Batería Kaise: que admita 2,5 A de carga | E 12.1 | **Abierto** |
| Regulador de 5 V del Uno clon | E 12.1 | **Abierto** |
| Polaridad de activación del KY-012 | E 7.5, E 9 | **Abierto** |
| Material de la selectora VR1210F; modelo y material de PR3/PR4 | N 8.3 | **Abierto** |
| Caída de presión de los antirretornos de soldadura | N 6, procedimiento 5.1 | **Abierto** (se mide) |
| Falla de un reductor del piloto: el MD3100 recibiría 2,5 bar | N 2.4, N 7 | **Abierto** (declarado; el alivio de ~1,3 bar no está incluido) |
| Unir las tres listas de materiales en el anexo | D8:306, `00_indice.md` | **Abierto.** Además faltan plazos, precios y alternativas (R8-09) |
| D-050 a D-059 en Propuesta; "Revisada por" vacío en D-040 a D-059 | Reg | **Abierto:** D-040 a D-049 están Vigentes, pero ninguna tiene revisor |
| Confirmación de la calibración de O2 por el carril de firmware | D8:284 | **Abierto** (no se ve confirmación en los documentos) |
| Decidir si se borran DS8713 / DS8746 de `datasheets/` | IA-017 | **Abierto:** siguen en la carpeta |
| Modelo de la pantalla de la RPi | E 11 | **Fuera de este carril** (20/11): lo define el carril de procesamiento |

---

## 7. Estado de las correcciones (20/11/2026)

El mismo 20/11, a pedido de Santiago ("soluciona todos los hallazgos"), se aplicaron las correcciones (IA-019). Para R8-07, Santiago eligió el apagado suave. Las decisiones nuevas o revisadas quedan en **Propuesta**; a las Vigentes que tocan se les agregó una nota, sin cambiar su texto.

**Verificación final:**
- `verificar_esquema.py`: ERC 0 errores y 0 avisos; netlist idéntico a las conexiones previstas (120 redes, 72 previstas, 38 pines sin conexión).
- `verificar_neumatico.py`: 24 redes de gas idénticas a las previstas, y el ERC solo con los errores esperables.
- `neumatica_calculos.py`: código 0; secciones C e I con los valores de abajo.
- `dimensionado.py --oido 1.698 --orificio`: 2,725 → pausa +1 ms; 2,72 → −0 ms; 2,85 → pico +0,0 L/min; 2,86 → −0,7 L/min.

| ID | Estado | Qué se hizo y dónde |
|---|---|---|
| R8-01 | Corregido | Los dos cables se partieron en la toma del piloto (x = 76 y 79), con edición a mano y sin regenerar: CV1:1 y CV2:1 ya están en el netlist. Generador corregido (`tap_x`). Nuevos `conexiones_previstas.json` y `verificar_neumatico.py`. N 1 |
| R8-02 | Corregido | Ventana de d_eq medido de 2,77 a 2,82 mm (`neumatica_calculos.py` I; banda de 0,984 a 1,008 veces el medido). N 5.3; D-053 revisada |
| R8-03 | Corregido el método | Corrección por el exponente politrópico k medido en el mismo registro. N 5.3, nota 06; D-053. Sigue abierto el valor real de k, que solo se conoce midiendo |
| R8-04 | Corregido | Peor caso con el reservorio en 0,975 bar: 56,0 / 59,3 / 59,1 / 59,6 L/min; requisito de RV2 ≥ 60 L/min. `neumatica_calculos.py` C, N 2.3, 5.4, 7 y 8; D-057 revisada. Sigue abierto el modelo de RV2 |
| R8-05 | Corregido en la documentación | AltSoftSerial obligatorio. E 2, 3.4 y 10; nota 06; D-061. Lo confirma el carril de firmware |
| R8-06 | Corregido en la documentación | El buzzer queda sonando después de un watchdog. Como el cargador puede borrar MCUSR, se propone una marca `.noinit`. E 7.5 y 10; nota 06; D-062. Se verifica en la placa |
| R8-07 | Corregido | Apagado suave: SW101 DPST de señal a D11, Q101 IRF4905 en el bus, retención por D13 con Q102 y RC (`agregar_apagado_suave.py`). E 3.1, 7.7, 10, 11 y 12; D-060; nota 07 (Mon. 1b: Cumple por diseño). La pérdida total de energía sigue sin alarma (E 11). Después, simulado en LTspice: se agregó C105 de 2,2 µF para el arranque suave (E 7.7, IA-020) |
| R8-08 | Corregido | Se quitó "apta para O2"; el uso con O2 queda como **supuesto**. E 9, 11 y 12.3; N 2.1, 3.3, 7 y 8; nota en D-059; nota 07 (Gas 4: Parcial). La consulta a Seler no se hace porque el respirador no se construye (Santiago, 20/11); queda indicada como paso previo a construirlo |
| R8-09 | Corregido | Columna de plazo (**supuesto** por tipo de proveedor), "A cotizar" y alternativa para cada crítico (incluido Q101). E 12; alternativas del tapón, el conector, el HMEF y RV2 en N 8. Sigue abierto unir las listas |
| R8-10 | Corregido | 0,8 % por mes. E 7.2; D-045 |
| R8-11 | Corregido | Picos de 38,8 y 44,8 W: 71 y 59 min con la batería degradada; 5,3 A con red. E 4.3 y 4.4; nota en D-042 |
| R8-12 | Corregido | Páginas impresas 35, 36 y 43 en N, E, el registro y `neumatica_calculos.py` |
| R8-13 | Corregido | Símbolos SD-25 (1 −Vo, 2 +Vo, 3 FG, 4 +Vin, 5 −Vin) con FG a PE; CN2 de la PSC-100A en pares; KY-012 de tres pines (`corregir_simbolos_y_masas.py`). E 1, 3.2 y 8; IA-018 resuelta |
| R8-14 | Corregido | Red GND_RPI unida a GND solo por NT401. E 3.1; nota en D-046 |
| R8-15 | Corregido | F104 "4 A lento" en el esquema y en E 3.1 |
| R8-16 | Corregido | Bobina de 8 W de la alternativa Bürkert, evaluada contra PS103 y la autonomía. E 4.3 y 12.3; N 2.1 |
| R8-17 | Corregido | Contraflujo de V_INSP cerrada. N 2.5 y 7 |
| R8-18 | **Retirado** | La nota "Maximum current per port = ±30 mA" de la hoja es la del límite de la corriente de **inyección** (nota 1 de *Injection current*), no la de la corriente de salida. Los límites de salida son los que citaba E (suma de IOL ≤ 100 mA y de IOH ≤ 150 mA por grupo, notas 3 y 4; 200 mA por VCC/GND). La cita de E 6 se precisó |
| R8-19 | Corregido | Notas en D-040 (convertidor CC/CC aislado) y D-046 (~0,2 A) |
| R8-20 | Corregido | F5 como filtro bacteriano/viral sin intercambio de calor y humedad; gas seco declarado como limitación. N 2.3 y 7 |
| R8-21 | Corregido | `00_indice.md`: esquema eléctrico con su origen [R] y lista de la fase 1 marcada; nota 04 con el orden de D-054 |
| R8-22 | Corregido | El texto de la sección C sale calculado. `neumatica_calculos.py` |

**Decisiones (20/11):** Santiago confirmó D-060 (con C105), D-061 y D-062, que pasan a Vigente, y aceptó las revisiones de D-053 y D-057. D-053 y D-057 siguen en Propuesta como el resto de D-050 a D-059.

**Alivios (20/11, a pedido de Santiago; IA-021):** se buscaron modelos en EE. UU. y se acomodó el diseño. RV1 pasa a 0,865 bar ±5 % con la Generant VRV (D-063) y RV2 a 76 cmH2O ±5 % con la Circle Seal serie 500, sin requisito de caudal (D-064, que reemplaza a D-057). D-065 agrega la reacción del firmware ante V_INSP trabada. `equipo.json` de la entrega, `dimensionado.py`, `verificacion_banco.py` y `neumatica_calculos.py` actualizados; el banco pasa la grilla y los eventos. La prueba del termo pasa a 1,6 bar (D-066).

**Copias de respaldo** de los archivos antes de editarlos: en el scratchpad de la sesión (`S/*.ANTES*`, `S/antes_apagado_suave_*`, `S/antes_simbolos_masas_*`, `S/notas_antes/`). Son temporales.
