# Clase 06 (Ventilación mecánica): fórmulas y guías de diseño

Resumen de la **Clase 06: Ventilación mecánica** (Fundamentos de Ingeniería Biomédica, ORT 2026, `Diseño/Clase 06 - Ventilación mecánica.pdf`, 146 diapositivas), ordenado según lo que sirve para el Obligatorio 2, Opción A (respirador de emergencia controlado por volumen).

Convenciones:

- **(diap. N)** es el número de página del PDF de la clase. Cada dato se puede cotejar ahí.
- Los bloques **→ Aplicación al obligatorio** no están en la clase. Son cálculos o relaciones propias, marcados como *(derivado)*, y hay que verificarlos antes de usarlos en el informe, igual que los ítems derivados de `notas_diseno_documentacion/`.
- Unidades de la clase: presión en cmH₂O, flujo en L/s (salvo que se indique L/min), volumen en L o mL, R en cmH₂O·s/L, C en L/cmH₂O o mL/cmH₂O.

---

## 1. El respirador como sistema de ingeniería

### 1.1 Qué hace y qué no hace (diap. 8)
- Sustituye o complementa la función **mecánica** de los músculos respiratorios (ventilación pulmonar).
- **No** realiza el intercambio gaseoso. La oxigenación depende además de la relación V/Q, la difusión y la circulación pulmonar.

### 1.2 Sistema de control (diap. 9–10)
Cadena: **Energía → Generación de presión y flujo → Control → Paciente**. El control recibe una consigna, mide las variables respiratorias y ajusta los actuadores para reducir el error. La realimentación compensa perturbaciones y cambios en la mecánica del paciente.

Cuatro subsistemas funcionales:
1. **Fuentes de energía**: red eléctrica, baterías, gases comprimidos.
2. **Generación y regulación**: turbinas, válvulas proporcionales, mezcladores.
3. **Control y monitoreo**: sensores, procesadores, algoritmos de realimentación.
4. **Interfaz con el paciente**: circuito respiratorio y sistema pulmonar.

### 1.3 Diagrama en bloques de referencia (diap. 11)
- **Energía**: red eléctrica, batería, fuente de alimentación.
- **Control y supervisión**: interfaz de usuario (pantalla táctil, perillas, curvas, botón); **controlador** (modos ventilatorios, lazos de presión y flujo, disparo y ciclado); **alarmas** (sonoras y visuales, registro de eventos); **supervisor** (procesador independiente, límites, redundancia, modo seguro).
- **Sistema neumático**: aire y O₂ (red o turbina) → filtros y reguladores → **mezclador** (válvulas proporcionales) → **válvula de seguridad** (alivio de sobrepresión y entrada antiasfixia) → sensores inspiratorios (flujo, presión, O₂) → humidificador → pieza en Y → sensor de flujo espiratorio → **válvula espiratoria** (regula la PEEP) → atmósfera.
- **Circuito y paciente**: sensor proximal opcional (flujo y presión en la vía aérea), paciente (tubo endotraqueal o máscara), pieza en Y.

**→ Aplicación al obligatorio** *(derivado)*: la separación controlador / supervisor independiente / alarmas / interfaz de la diapositiva corresponde a Arduino (control en tiempo real y alarmas críticas) + Raspberry Pi (interfaz, alarmas sonoras clínicas, registro). El esquema neumático del informe puede seguir este mismo orden de bloques.

### 1.4 Fuentes de energía (diap. 13)
- Red hospitalaria de aire medicinal y O₂ con presión de suministro **≈ 3,5 bar (50 psi)**.
- Las baterías mantienen la ventilación durante cortes y traslados.
- La continuidad del soporte depende de la energía disponible y de la integridad del respaldo.

### 1.5 Arquitecturas de generación de flujo (diap. 14–24)

| Característica | Neumático | Turbina |
|---|---|---|
| Fuente de energía | Gas comprimido | Electricidad |
| Actuador principal | Válvula proporcional | Soplador centrífugo |
| Respuesta | Regulación rápida desde alta presión | Depende de la dinámica del rotor |
| Ventaja | Disponibilidad inmediata de presión | Independencia del aire comprimido |
| Desafío | Dependencia del suministro neumático | Inercia, ruido y calor |

(diap. 24)

**Flujo por un orificio, aproximación incompresible** (diap. 15):

$$Q = C_d\,A\,\sqrt{\frac{2\,\Delta P}{\rho}}$$

Q: caudal (m³/s) · C_d: coeficiente de descarga · A: área efectiva de apertura (m²) · ΔP: diferencia de presión (Pa) · ρ: densidad del gas (kg/m³).

> Para gases comprimidos pueden requerirse **modelos de flujo compresible** (diap. 15). El banco usa justamente un modelo compresible, con flujo sónico o subsónico (`banco_lib/simulacion.py`), así que esta fórmula sirve solo como estimación de orden de magnitud.

**Turbina** (diap. 21, 23), solo como contexto, porque el obligatorio usa gas comprimido:

$$\Delta P \propto \rho\,\omega^2 r^2 \qquad\qquad J\frac{d\omega}{dt} = T_m - T_c$$

La presión crece con el cuadrado de la velocidad angular. La inercia del rotor limita la respuesta a cambios rápidos de demanda.

### 1.6 No linealidades de los actuadores (diap. 19)
- **Zona muerta**: intervalo de corriente sin apertura significativa.
- **Histéresis**: respuesta distinta en apertura y en cierre.
- **Saturación**: límite máximo de apertura y de caudal.
- **Retardo dinámico**: tiempo para desplazar el elemento móvil.

Estas características **justifican el control en lazo cerrado y los procedimientos de caracterización y calibración**.

**→ Aplicación al obligatorio** *(derivado)*: el banco modela válvulas on/off ideales e instantáneas, pero el actuador solo cambia en los bordes de tick (10 ms). Esa es la "no linealidad" que hay que evaluar en el informe (resolución de volumen ≈ flujo × 10 ms), y la razón de la corrección ciclo a ciclo con el sensor de flujo. En la sección de limitaciones hay que declarar que con hardware real aparecerían retardo y zona muerta.

### 1.7 Ejemplo industrial: mezclador por válvulas alternadas y tanque (diap. 16–18)
Las figuras de un respirador comercial muestran una arquitectura **muy parecida a la del obligatorio**:

- **Entrada de gases** (diap. 16): conectores de aire y O₂ con geometría distinta para impedir la conexión cruzada, microfiltros y vasos de purga de agua.
- **Bloque mezclador** (diap. 17):
  - Válvulas antirretorno, para que el gas no vuelva a la red.
  - *"The Mixer Valves alternate switching ON and OFF to control the air or oxygen flowing into the Tank. **The Mixer Valves are never ON at the same time.**"*
  - Restrictores de flujo (disco sinterizado) y salidas hacia un sensor de presión diferencial.
- **Tanque** (diap. 18): aire y O₂ se mezclan dentro del tanque. **Volumen máximo 5,5 L, presión de 200 a 340 mbar.** El tanque amortigua el flujo de gas mezclado antes de entregarlo al circuito del paciente. Tiene **válvula de alivio por sobrepresión** con silenciador, sensor de O₂ con entradas para su calibración, y un regulador que baja el O₂ a 2 bar para el nebulizador y la calibración.
- **Válvula inspiratoria** (diap. 20): orificio variable accionado por bobina, con sensor de posición y sensor de presión diferencial (PServo). Es un actuador proporcional, no on/off.

**→ Aplicación al obligatorio** *(derivado)*: el esquema reservorio + válvulas on/off por línea + proporción de tiempo aire/O₂ + alivio del reservorio + celda de O₂ es la misma estrategia de un equipo comercial. Sirve de antecedente para justificarla en el informe. El rango 200–340 mbar y los 5,5 L son una referencia para discutir el dimensionado del reservorio (`equipo.json`), no un valor que haya que copiar.

### 1.8 Mezclador de gases (diap. 25–26)

$$FiO_2 = \frac{0{,}21\,Q_{aire} + Q_{O_2}}{Q_{aire} + Q_{O_2}}$$

Ejemplo de la clase: 60 L/min con FiO₂ = 0,40 → **45,6 L/min de aire y 14,4 L/min de O₂**.

> **Guía:** la concentración final **debe verificarse con un sensor de O₂ independiente del cálculo de mezcla** (diap. 25).

**→ Aplicación al obligatorio** *(derivado)*: despejando, la fracción del volumen que debe ser O₂ es

$$x_{O_2} = \frac{V_{O_2}}{V_{total}} = \frac{FiO_2 - 0{,}21}{0{,}79}$$

Con válvulas que nunca abren a la vez, el tiempo de apertura de cada línea es t_i = V_i / Q_i. Si los caudales por línea son distintos (orificios o presiones distintos), la proporción de **tiempo** no coincide con la de **volumen**; por eso hay que calibrar el caudal de cada línea (procedimiento pedido en la consigna). La celda de O₂ cierra el lazo y corrige el error que quede.

---

## 2. Circuito respiratorio y elementos pasivos

### 2.1 Circuito de doble rama (diap. 27–28)
- Rama inspiratoria → pieza en Y → interfaz del paciente; rama espiratoria → válvula espiratoria.
- Ejemplo comercial: ramas de DI 22 mm y 135 cm, pieza en Y DE22/DI15/DE22.
- **El circuito no es ideal: tiene resistencia al flujo, compliancia y posibles pérdidas.**

### 2.2 Resistencia del tubo endotraqueal: Poiseuille (diap. 29)

$$R = \frac{8\,\mu\,L}{\pi\,r^4}$$

μ: viscosidad dinámica · L: longitud · r: radio interno. Por la dependencia con r⁴, al pasar de un diámetro de 8 mm a 7 mm la resistencia laminar **sube ≈ 71 %**, porque (8/7)⁴ ≈ 1,71.

### 2.3 Flujo no lineal: ecuación de Rohrer (diap. 31)

$$\Delta P = K_1\,\dot V + K_2\,\dot V\,|\dot V|$$

K₁: pérdidas lineales · K₂: pérdidas no lineales (turbulentas). En inspiración (flujo positivo) el segundo término es K₂·V̇². Algunos respiradores usan este modelo para estimar y compensar la resistencia del tubo.

**→ Aplicación al obligatorio** *(derivado)*: el sensor de flujo del banco tiene **la misma forma** que Rohrer: `ΔP = a·Q + b·(ρ/ρ_aire)·Q·|Q|`. Para obtener Q a partir de ΔP hay que invertir una cuadrática con signo:

$$Q = \operatorname{sgn}(\Delta P)\,\frac{-a + \sqrt{a^2 + 4\,b'\,|\Delta P|}}{2\,b'},\qquad b' = b\,\frac{\rho}{\rho_{aire}}$$

donde b' depende de la FiO₂ a través de la densidad de la mezcla. Los coeficientes a y b se obtienen con la jeringa virtual (`--modo jeringa`).

### 2.4 Compliancia del circuito (diap. 32)

$$C_{circ} = \frac{\Delta V_{circ}}{\Delta P} \qquad\qquad V_{almacenado} \approx C_{circ}\,\Delta P$$

Las tubuladuras se expanden con la presión y almacenan parte del volumen suministrado. **Los autotests permiten caracterizar y compensar parte de este efecto.**

**→ Aplicación al obligatorio** *(derivado)*: el nodo de circuito del banco tiene **1,5 mL/cmH₂O**. Con P_pico = 30 y PEEP = 5 quedan ≈ 1,5 × 25 ≈ 37 mL en el circuito que no llegan al pulmón. Hay que tenerlo en cuenta en la corrección de volumen: el informe compara el volumen real del pulmón con `vt_ml`. Falta verificar en `simulacion.py`/`informe.py` qué volumen exacto usa como "real".

### 2.5 Espacio muerto instrumental (diap. 33)

$$\dot V_A = f\,(V_T - V_D)$$

V̇_A: ventilación alveolar (L/min) · f: frecuencia (resp/min) · V_T: volumen corriente (L) · V_D: espacio muerto por respiración (L). Los conectores, sensores, filtros y HME entre la pieza en Y y el paciente suman espacio muerto. **Si V_T y f no cambian, más espacio muerto implica menos ventilación alveolar.**

**→ Aplicación al obligatorio** *(derivado)*: esto justifica ubicar el sensor de flujo y los accesorios de forma que no agreguen volumen entre la Y y el paciente, o declararlo en el esquema neumático.

### 2.6 Válvula espiratoria y PEEP (diap. 34–36)
Funciones de la válvula espiratoria (diap. 34):
- Controlar la apertura durante la espiración.
- Regular la presión basal del circuito (PEEP).
- Responder a variaciones de presión y flujo.
- Según el diseño, participar en la protección frente a sobrepresión.

En equipos comerciales: actuador electromagnético (bobina de voz) que varía continuamente la fuerza sobre una membrana de silicona (diap. 35).

Ley de Laplace, interfaz esférica idealizada (diap. 36):

$$\Delta P = \frac{2\gamma}{r}$$

Ilustra por qué los alvéolos pequeños tienden a colapsar. La PEEP busca **limitar el colapso de unidades pulmonares y mantener el volumen al final de la espiración**.

**→ Aplicación al obligatorio** *(derivado)*: en el banco la válvula espiratoria pasa flujo solo mientras paw supera la presión del piloto (`piloto/255 ×` presión máxima de piloto, τ = 30 ms). Es el mismo principio de "fuerza sobre membrana" de la diap. 35, con la línea piloto en lugar de la bobina.

---

## 3. Instrumentación

### 3.1 Sensores de presión (diap. 37)
Tecnología frecuente: **piezorresistiva** (membrana que se deforma), acondicionada con **puente de Wheatstone, amplificación y ADC**. Características que hay que especificar:
- Rango de medición y **sobrepresión admisible**.
- Exactitud, resolución y deriva.
- Respuesta dinámica.
- Compensación de temperatura.
- **Redundancia y diagnóstico de fallas.**

**→ Aplicación al obligatorio** *(derivado)*: esta lista sirve de plantilla para justificar en el informe el MPX5010DP (paw) y el MPX5100DP (reservorio), y para la etapa de acondicionamiento que se simula en LTspice.

### 3.2 Sensores de flujo (diap. 38)

| Tecnología | Principio |
|---|---|
| Neumotacógrafo | Diferencia de presión en una resistencia conocida |
| Orificio variable | Diferencia de presión en una restricción deformable |
| Hilo caliente | Transferencia de calor hacia el gas |
| Ultrasónico | Diferencia de tiempos de tránsito |

Criterios de selección: **sensibilidad, resistencia agregada, respuesta temporal, contaminación, esterilización o descarte**.

### 3.3 Volumen por integración (diap. 39)

$$V(t) = V(t_0) + \int_{t_0}^{t} \dot V(\xi)\,d\xi \qquad\Longrightarrow\qquad V[n] = V[n-1] + \dot V[n]\,\Delta t$$

La forma discreta (rectángulo) **supone flujo constante durante cada intervalo de muestreo**.

> **Guía:** los errores de offset del sensor producen **deriva** en el volumen integrado. Hacen falta procedimientos de corrección y una referencia (diap. 39).

**→ Aplicación al obligatorio** *(derivado)*:
- Δt = 1 tick = 10 ms, medido en ticks y no con `millis()`.
- Un offset de 0,1 L/min (≈ 1,67 mL/s) integra ≈ 100 mL por minuto. De ahí la importancia de calibrar el cero del SDP810.
- En `--modo jeringa` el volumen tiene que integrar de forma continua, sin reinicio por ciclo, porque el informe mide la variación de `vol_ml` en cada carrera.
- En modo clínico conviene reiniciar el volumen al comienzo de cada inspiración (referencia del ciclo), lo que acota la deriva.
- Si la aproximación rectangular no alcanza, el trapecio (V̇[n] + V̇[n−1])/2 · Δt mejora la exactitud con el mismo costo.

### 3.4 Corrección de condiciones del gas, BTPS (diap. 40)

$$V_2 = V_1\,\frac{T_2}{T_1}\,\frac{P_1 - P_{H_2O,1}}{P_2 - P_{H_2O,2}}$$

BTPS = temperatura corporal, presión ambiente, gas saturado de vapor de agua. Evita errores sistemáticos al comparar volúmenes medidos en condiciones distintas.

**→ Aplicación al obligatorio** *(derivado)*: el banco simula gas ideal **seco a temperatura constante**, así que la corrección BTPS no aplica en simulación. Hay que mencionarla en la sección de alcance y limitaciones como corrección necesaria en un equipo real.

### 3.5 Acondicionamiento del gas inspirado (diap. 41–43)
- El gas saturado a 37 °C contiene **≈ 44 mg de H₂O por litro**.
- La intubación evita el calentamiento y la humidificación naturales. La humidificación insuficiente espesa las secreciones y aumenta la resistencia.
- **Activa**: cámara calefaccionada, sensor de temperatura a la salida y cerca del paciente, hilo calefactor en la rama inspiratoria (reduce la condensación) y control electrónico.
- **Pasiva (HME)**: simple y sin energía, pero **aumenta el espacio muerto y la resistencia**, pierde desempeño con secreciones y humidifica menos.

**→ Aplicación al obligatorio** *(derivado)*: para un respirador de emergencia lo razonable es un HME/filtro en la Y. Hay que justificarlo y sumar su espacio muerto y su resistencia. RMVS001 también trata la humidificación (ver `07_rmvs001.md`).

---

## 4. Control

### 4.1 Arquitectura jerárquica (diap. 44)

| Nivel | Función |
|---|---|
| Actuación | Regula motores y válvulas |
| Variables respiratorias | Controla presión o flujo con sensores |
| Ciclo ventilatorio | Disparo, inspiración, ciclado, espiración |
| Supervisor | Modos, parámetros, alarmas, estrategias de respaldo |

**Esta separación permite usar escalas temporales distintas y aislar las funciones críticas.**

**→ Aplicación al obligatorio** *(derivado)*: es la justificación de diseño de las capas del firmware. Capa de sensores/actuadores (simulada o real según el flag) → lazos de mezcla y PEEP → máquina de estados del ciclo (I/P/E, en ticks) → supervisor (alarmas críticas, parámetros, watchdog). La Raspberry Pi queda fuera del lazo crítico; el Arduino sigue ventilando si ella se cae.

### 4.2 PID (diap. 45)

$$u(t) = K_p\,e(t) + K_i\int_0^t e(\xi)\,d\xi + K_d\,\frac{de(t)}{dt}$$

- P responde al error actual, I corrige errores persistentes, D anticipa cambios.
- En equipos reales se usan PI, PID, **prealimentación** y estrategias adaptativas.

### 4.3 El paciente como planta variable (diap. 46)
- R cambia por secreciones, broncoespasmo, obstrucción o cambios del tubo.
- C cambia por reclutamiento, edema, posición o evolución de la enfermedad.
- Los algoritmos pueden incorporar:
  - **Estimación de parámetros en línea.**
  - **Prealimentación basada en modelos.**
  - **Ajuste de ganancias.**
  - **Límites de saturación y anti-windup.**

**→ Aplicación al obligatorio** *(derivado)*: la estrategia "volumen por tiempo de apertura + corrección ciclo a ciclo con el sensor de flujo" es prealimentación (tiempo estimado a partir del caudal esperado) más un lazo integral entre ciclos. Necesita saturación (tiempo inspiratorio máximo según la I:E y P_lim) y anti-windup, por ejemplo congelando la corrección mientras hay fuga, desconexión o límite de presión activo. Si no, el integrador "persigue" el volumen perdido y sobredosifica cuando el evento termina (los eventos del banco `fuga`, `desconexion` y `aumento_r` ponen a prueba exactamente esto).

### 4.4 Seguridad por capas (diap. 47)
- **Protecciones mecánicas**: alivio de sobrepresión, entrada para respiración alternativa (antiasfixia).
- **Supervisión electrónica**: detección de fallas de sensores y actuadores.
- **Supervisión del software**: watchdog y comprobaciones de funcionamiento.
- **Ventilación de respaldo**: ante apnea o pérdida de la ventilación espontánea.
- **Autotest**: verificación previa del circuito y de las funciones críticas.

Objetivo: **que una falla aislada no produzca una situación peligrosa**.

**→ Aplicación al obligatorio** *(derivado)*: hay correspondencia directa con `alivio_circuito_cmh2o`, la válvula de alivio del reservorio, el código `E SENSOR_FALLA`, `E WATCHDOG`, el buzzer propio del control y la alarma `COM_FALLA`.

---

## 5. Mecánica respiratoria (modelo RC)

### 5.1 Analogía eléctrica (diap. 49)

| Sistema respiratorio | Circuito eléctrico |
|---|---|
| Presión | Tensión |
| Flujo | Corriente |
| Volumen | Carga |
| Resistencia respiratoria | Resistencia |
| Compliancia | Capacitancia |

### 5.2 Resistencia, compliancia y elastancia (diap. 50–52)

$$\Delta P_R = R\,\dot V \qquad\quad C = \frac{\Delta V}{\Delta P} \qquad\quad E = \frac{1}{C} \qquad\quad \Delta P_E = E\,\Delta V = \frac{\Delta V}{C}$$

- La presión resistiva desaparece cuando el flujo se anula. Por eso **la pausa inspiratoria separa las componentes resistiva y elástica** (diap. 50).
- C alta: poca presión para un cambio de volumen dado. C baja: sistema rígido, por el pulmón, la pared torácica o ambos (diap. 51).

### 5.3 Ecuación del movimiento (diap. 53–54)

$$P_{vent} + P_{mus} = R\,\dot V + \frac{V}{C} + PEEP_{total}$$

Para un paciente pasivo (P_mus = 0):

$$P_{vent} - PEEP_{total} = R\,\dot V + \frac{V}{C}$$

V se mide desde el volumen de referencia al final de la espiración. PEEP_total incluye la componente intrínseca. Durante una pausa inspiratoria (V̇ = 0) desaparece el término resistivo.

> El banco simula exactamente este modelo: `Q = (Paw − Palv)/R`, `Palv = V/C`, paciente pasivo sin esfuerzo.

### 5.4 Trabajo compartido respirador-músculos (diap. 55)
Una presión de vía aérea baja **no** implica necesariamente estrés pulmonar bajo, porque los músculos pueden estar aportando presión. Por eso dos pacientes en el mismo modo responden distinto.

### 5.5 Limitaciones del modelo de un compartimento (diap. 56)
- C varía con el volumen y el reclutamiento.
- R puede crecer de forma no lineal con el flujo.
- Distintas regiones tienen constantes de tiempo distintas.
- La actividad muscular modifica las presiones internas.
- Pulmón y pared torácica contribuyen de forma distinta.

**→ Aplicación al obligatorio**: esta lista va casi tal cual a "alcance y limitaciones" del informe, junto con las simplificaciones del banco (manual del banco, CLAUDE.md).

### 5.6 Presión pico y presión meseta (diap. 57–58)

$$P_{pico} - P_{meseta} \approx R\,\dot V$$

- P_meseta refleja la presión estática del sistema, **siempre que haya equilibrio y no haya esfuerzo muscular**.
- Ejemplo (diap. 58): V_T = 0,5 L, V̇ = 1 L/s constante, R = 10 cmH₂O·s/L, C ≈ 33 mL/cmH₂O, PEEP = 5 cmH₂O.
  - Escalón inicial = R·V̇ = 10 cmH₂O.
  - V_T/C = 15 cmH₂O.
  - **P_pico = 30, P_meseta = 20, PEEP = 5.**
  - Estimadores: R = (P_pico − P_meseta)/V̇ y C = V_T/(P_meseta − PEEP).

**→ Aplicación al obligatorio** *(derivado)*: con una pausa inspiratoria (fase `P` del frame `T`) el firmware puede medir `pmeseta_x10` para el frame `R` y estimar R y C del paciente desconocido del banco de evaluación. Eso permite adaptar el flujo o el tiempo inspiratorio sin hardcodear R ni C.

### 5.7 Constante de tiempo (diap. 59–61)

$$\tau = R\,C \qquad\qquad V(t) = V_0\,e^{-t/\tau}$$

Tras 1τ queda ≈ 37 % del volumen, tras 3τ ≈ 5 % y tras 5τ < 1 %.

Gráfico de la clase (diap. 60), con T_e disponible = 2 s (f = 20/min, I:E = 1:2):

| Paciente | τ | Queda al final de T_e |
|---|---|---|
| SDRA | 0,3 s | ≈ 0 % |
| Sano intubado | 0,6 s | ≈ 4 % |
| EPOC | 1,5 s | **≈ 26 % → volumen atrapado y PEEP intrínseca** |

- **Patrón obstructivo**: R alta → τ larga → espiración lenta.
- **Patrón restrictivo**: C baja → τ corta (depende también de R).

**→ Aplicación al obligatorio** *(derivado)*: τ de los pacientes publicados del banco (R en cmH₂O·s/L, C en L/cmH₂O):

| Escenario | R | C | τ = RC | 3τ (95 % vaciado) |
|---|---|---|---|---|
| `sano` | 5 | 0,050 | 0,25 s | 0,75 s |
| `sdra` | 10 | 0,020 | 0,20 s | 0,60 s |
| `epoc` | 25 | 0,060 | **1,5 s** | **4,5 s** |

El EPOC del banco tiene **la misma τ que el ejemplo de la clase**. Guía de diseño: elegir f e I:E de modo que T_e ≥ 3τ. Por ejemplo, con τ = 1,5 s y I:E 1:2 hace falta T ≥ 6,75 s, o sea f ≤ ~9/min. Si no se cumple, aparece auto-PEEP, que el informe del banco reporta. Además, el informe exige que `vinsp` esté cerrada ≥ 30 ticks (300 ms) entre respiraciones. Estos son los pacientes publicados: la evaluación usa otros R y C, así que la regla tiene que valer en general.

### 5.8 PEEP intrínseca e hiperinsuflación dinámica (diap. 62–63)

$$PEEP_{total} = PEEP_{externa} + PEEP_{intrínseca}$$

- Aparece cuando la espiración termina antes del equilibrio: queda gas atrapado y la presión alveolar supera la PEEP programada.
- Aumenta el trabajo para disparar y puede afectar el retorno venoso.
- **Se sospecha cuando el flujo espiratorio no vuelve a cero antes del siguiente ciclo**; en pacientes pasivos se mide con una **pausa espiratoria**.
- Ejemplo (diap. 63): V_T = 0,5 L, flujo 0,5 L/s, f = 20/min, EPOC τ = 1,5 s. La inspiración siguiente empieza con flujo espiratorio ≈ 0,12 L/s. En equilibrio quedan **177 mL atrapados → PEEP intrínseca ≈ 3 cmH₂O** (con C = 60 mL/cmH₂O).

**→ Aplicación al obligatorio** *(derivado)*: detector simple en firmware: |flujo| al final de la espiración > umbral → posible atrapamiento (aviso o registro). Mide la componente intrínseca con una pausa espiratoria breve con ambas válvulas cerradas.

---

## 6. Modos ventilatorios

### 6.1 Variables de control (diap. 64)
- **Control por volumen**: se fija el volumen o el patrón de flujo; **la presión depende de la mecánica del paciente**.
- **Control por presión**: se fija la presión; el flujo y el volumen dependen de R, C y el esfuerzo.

### 6.2 Fases del ciclo (diap. 65–71)
1. **Disparo**: inicio de la inspiración.
2. **Inspiración**.
3. **Ciclado**: fin de la inspiración.
4. **Espiración**.

Las transiciones pueden gobernarse por tiempo, presión, flujo, volumen o señales fisiológicas.

**Disparo por tiempo** (diap. 66):

$$T = \frac{60}{f}$$

**→ Aplicación al obligatorio** *(derivado)*, con T en ticks de 10 ms:

$$T_{ticks} = \frac{6000}{f} = \frac{60000}{fr_{x10}},\qquad T_I = T\,\frac{1}{1 + E/I},\qquad T_E = T - T_I$$

Ejemplo: f = 20 y 1:2 → T = 300 ticks, T_I = 100, T_E = 200. Si hay pausa, T_I incluye la entrega más la pausa.

- **Disparo por presión o flujo** (diap. 67): detecta una caída de presión o un cambio del flujo de base por esfuerzo del paciente. La sensibilidad tiene que reconocer esfuerzos verdaderos sin responder a perturbaciones.
- **Disparo neural** (diap. 68): actividad eléctrica del diafragma con una sonda esofágica.
- **Detección** (diap. 69): compromiso entre falsos positivos (autodisparo por fugas, condensación, oscilación cardíaca) y falsos negativos (esfuerzo inefectivo). Depende del umbral, el filtrado, el retardo y el sensor.
- **Ciclado** (diap. 70): por **tiempo**, por **volumen**, por **flujo** o por **presión** (este último como criterio de límite o de seguridad, según el modo).
- **Ciclado por flujo** (diap. 71): V̇_ciclado = k·V̇_pico, con k ≈ 0,25 típico (presión de soporte).

**→ Aplicación al obligatorio** *(derivado)*: el banco no simula esfuerzo del paciente, así que basta con disparo por tiempo (CMV). El ciclado es por volumen o tiempo, con **presión como límite de seguridad** (P_lim): si paw ≥ P_lim, se corta la inspiración y se activa la alarma `PAW_ALTA`.

### 6.3 Respiraciones mandatorias y espontáneas, taxonomía (diap. 72–75)
- **CMV**: todas las respiraciones mandatorias (las inicia el equipo o las dispara el paciente, pero el equipo controla entrega y fin).
- **IMV/SIMV**: alterna mandatorias con espontáneas.
- **CSV**: todas espontáneas (por ejemplo PSV).

Esquemas de control (diap. 74):

| Esquema | Principio |
|---|---|
| Punto fijo | Reproduce una consigna programada |
| Dual | Cambia entre dos formas de control |
| Biovariable | Introduce variabilidad controlada |
| Servo | Sigue una señal relacionada con el esfuerzo |
| Adaptativo | Ajusta parámetros para alcanzar un objetivo |
| Óptimo | Minimiza una función de costo |
| Inteligente | Utiliza reglas o algoritmos de decisión |

Un modo se describe con tres preguntas (diap. 75): **¿qué variable controla? ¿cómo organiza las respiraciones? ¿qué estrategia usa?**

**→ Aplicación al obligatorio** *(derivado)*: el modo del obligatorio se clasifica como **control por volumen, CMV, estrategia adaptativa**. Es adaptativa y no de punto fijo porque el tiempo de apertura se ajusta ciclo a ciclo para alcanzar el V_T objetivo. Esta clasificación sirve para el informe y la defensa.

### 6.4 Ventilación controlada por volumen (diap. 76–80)
Paciente pasivo, flujo constante, modelo lineal (diap. 76):

$$P_{pico} = PEEP + \frac{V_T}{C} + R\,\dot V$$

Forma de las curvas en VCV con flujo constante (diap. 77):
- Flujo inspiratorio aproximadamente rectangular.
- Volumen que crece linealmente.
- Presión que crece progresivamente, con un **salto inicial = R·V̇**.
- **C baja → mayor pendiente de presión. R alta → mayor diferencia pico − meseta.**

Casos de la clase (diap. 78–80; referencia: V_T 500 mL, flujo 0,5 L/s, pausa, PEEP 5, R 10, C 50 mL/cmH₂O):

| Situación | Presión | Flujo | Volumen |
|---|---|---|---|
| Normal | pico 20, meseta 15; pico − meseta = R·V̇ = 5; meseta − PEEP = V_T/C = 10 | pulso cuadrado de 0,5 L/s; espiración pasiva que llega a cero | 500 mL |
| ↑ Resistencia (broncoespasmo, secreciones, tubo acodado o mordido) | **sube el pico (25), la meseta no cambia (15)** | pico espiratorio más bajo, vaciado más lento | — |
| ↓ Compliancia (distrés, edema, atelectasia, neumotórax) | **suben pico (30) y meseta (25) juntos**; pico − meseta sigue en 5 | pico espiratorio mayor, vaciado más rápido | — |
| Demanda de flujo insuficiente | la presión "se hunde" (muesca cóncava) | no cambia: lo fija el equipo | solución: subir el flujo o pasar a un modo de presión |
| Atrapamiento / PEEPi | PEEPi ≈ 3 cmH₂O, solo visible con pausa espiratoria | la inspiración empieza antes de que el flujo llegue a cero | volumen atrapado ≈ 189 mL sobre la CRF |
| **Fuga** | casi normal; si la fuga es grande, cae también la meseta | pico espiratorio menor (el gas sale por la fuga) | **no vuelve a cero: faltan 112 mL; el monitor salta a cero** |
| Esfuerzo inefectivo | pequeña caída de presión sin respiración entregada | el flujo espiratorio se acerca a cero pero no alcanza el umbral | frecuente con atrapamiento |
| Doble disparo | T_I neural (1,8 s) > T_I programado (0,7 s) | el paciente sigue inspirando al ciclar | apilamiento ≈ 976 mL |
| Autodisparo | f ≈ 17/min con 12 programadas, sin caída de presión previa | la oscilación cardíaca cruza el umbral | causas: fuga, agua, latido, umbral demasiado sensible |

### 6.5 Ventilación controlada por presión (diap. 81–82)

$$V_T = C\,\Delta P\,\left(1 - e^{-T_I/\tau}\right)$$

El volumen depende de la mecánica y del tiempo disponible para llenar el sistema.

**→ Aplicación al obligatorio** *(derivado)*: aunque el modo es por volumen, el banco entrega el gas desde un **reservorio presurizado a través de un orificio**, así que la entrega real se parece a "presión de reservorio → circuito → pulmón" y el flujo no es perfectamente rectangular: cae a medida que sube Palv. Esto explica por qué el volumen por tiempo de apertura depende del paciente y necesita la corrección por sensor de flujo.

### 6.6 Otros modos, solo como contexto (diap. 83–86)
- **Presión de soporte**: el paciente dispara y cicla (por flujo). Parámetros: presión de soporte, sensibilidad, tiempo de subida, criterio de ciclado, PEEP.
- **Volumen objetivo con control de presión**: lazo interno de presión más lazo externo que ajusta el objetivo de presión entre respiraciones según el volumen obtenido. **Es la misma idea de dos lazos** que la corrección ciclo a ciclo del obligatorio.
- **Servoasistencia proporcional**: P_asistencia = k·(V/C + R·V̇).

---

## 7. Ventilación protectora (rangos clínicos para justificar parámetros y alarmas)

### 7.1 VILI (diap. 88–89)
A 14 resp/min: N = 14 × 60 × 24 = **20 160 ciclos por día**.

| Mecanismo | Característica |
|---|---|
| Barotrauma | Escape de aire por lesión de estructuras pulmonares |
| Volutrauma | Sobredistensión de unidades pulmonares |
| Atelectrauma | Apertura y cierre repetidos de regiones inestables |
| Biotrauma | Respuesta inflamatoria asociada a la agresión mecánica |

### 7.2 Estrés y deformación (diap. 90–92)

$$\varepsilon = \frac{\Delta V}{V_0}$$

El mismo V_T produce más deformación cuando el volumen pulmonar disponible es chico (**baby lung** en el SDRA).

### 7.3 Ventilación protectora (diap. 93)
- **V_T ≈ 6 mL/kg de peso corporal predicho**, ajustado a cada caso.
- **P_meseta ≤ 30 cmH₂O.**
- Evaluación de PEEP y oxigenación.
- Hipercapnia permisiva cuando es clínicamente apropiada.
- Se usa el peso **predicho**, que se relaciona mejor con el tamaño pulmonar que el peso real.

### 7.4 Presión de distensión, driving pressure (diap. 94)

$$\Delta P = P_{meseta} - PEEP_{total} \qquad\text{y, en condiciones pasivas,}\qquad \Delta P = \frac{V_T}{C_{RS}}$$

Referencia orientativa: **≤ ~15 cmH₂O**, que no es un límite universal.

**→ Aplicación al obligatorio** *(derivado)*: con V_T = 500 mL, el `sdra` del banco (C = 20 mL/cmH₂O) da ΔP = 25 cmH₂O, por encima de la referencia; un V_T protector (~6 mL/kg PBW, ≈ 400 mL para 70 kg) da 20. Esto sirve para discutir en el informe la elección de V_T por escenario y la utilidad de mostrar P_meseta y ΔP en la interfaz.

### 7.5 Trabajo y potencia mecánica (diap. 95–97)

$$W = \int_{V_i}^{V_f} P\,dV \qquad\qquad MP = f\,W_{ciclo}$$

$$MP \approx 0{,}098\,f\,V_T\left(P_{pico} - \frac{\Delta P}{2}\right)\quad[\text{J/min};\ V_T\ \text{en L},\ P\ \text{en cmH}_2\text{O}]$$

Conversión: **1 L·cmH₂O = 10⁻³ m³ × 98,07 Pa ≈ 0,098 J**.

Ejemplo (diap. 96): V_T = 0,5 L, PEEP 5, meseta 20, pico 25, f = 20.

| Componente | Cálculo | Energía |
|---|---|---|
| PEEP | PEEP·V_T = 2,50 L·cmH₂O | 0,25 J |
| Elástica | ½·ΔP·V_T = 3,75 L·cmH₂O | 0,37 J |
| Resistiva | (P_pico − P_meseta)·V_T = 2,50 L·cmH₂O | 0,25 J |
| **Total** | 8,75 L·cmH₂O | **0,86 J por ciclo → 17,2 J/min** |

### 7.6 PEEP: beneficios, riesgos y evaluación (diap. 98–106)
- **Beneficios**: más volumen al final de la espiración, mejor oxigenación, menos apertura y cierre cíclicos.
- **Riesgos**: sobredistensión de regiones ya aireadas; compromiso hemodinámico (más presión intratorácica → menos retorno venoso, más carga del VD).
- **Curva P-V estática sigmoidea** (diap. 100): V(P) = a + b / (1 + e^{−(P−c)/d}).
- **Histéresis** (diap. 102): para una misma presión, más volumen en la deflación que en la inflación. Abrir una región cuesta más presión que mantenerla abierta.
- **Reclutamiento** (diap. 104): puede mejorar la oxigenación, pero las maniobras agresivas no son rutina universal.
- **Evaluación mecánica de la PEEP** (diap. 105), con V_T = 400 mL constante:

| PEEP | Meseta | Distensión | Compliancia (mL/cmH₂O) |
|---|---|---|---|
| 18 | 31,0 | 13,0 | 30,8 |
| 16 | 28,0 | 12,0 | 33,3 |
| **14** | **25,5** | **11,5** | **34,8 (máxima)** |
| 12 | 24,0 | 12,0 | 33,3 |
| 10 | 23,0 | 13,0 | 30,8 |

Esta evaluación aislada **no determina** por sí sola la PEEP clínicamente adecuada.

### 7.7 Presión transpulmonar (diap. 108, 139)

$$P_L = P_{alv} - P_{pl}$$

En condiciones estáticas, la presión de vía aérea aproxima la alveolar; la presión esofágica estima la pleural. Partición de la elastancia: E_rs = E_L + E_cw, con E_cw = ΔP_es / V_T y E_L = (ΔP_aw − ΔP_es) / V_T.

---

## 8. Monitoreo: curvas, bucles y alarmas

### 8.1 Interpretación de curvas (diap. 109)

| Hallazgo | Posible interpretación |
|---|---|
| Aumento del pico sin cambio de meseta | Aumento de resistencia |
| Aumento del pico y de la meseta | Disminución de compliancia |
| Flujo espiratorio que no llega a cero | Posible atrapamiento aéreo |
| **Diferencia entre volumen inspirado y espirado** | **Posible fuga** |
| Oscilaciones en dientes de sierra | Secreciones o condensación |

**→ Aplicación al obligatorio** *(derivado)*: esta tabla es la base de la lógica de alarmas frente a los eventos del banco:

| Evento del banco | Firma en las señales | Códigos aceptados por el banco (`escenarios.ALARMAS_ESPERADAS`) |
|---|---|---|
| `aumento_r` | ↑ P_pico, meseta igual, espiración lenta | `PAW_ALTA` |
| `fuga` | V_ti − V_te grande, PEEP que no se sostiene | `PAW_BAJA` o `VT_BAJO` |
| `desconexion` | P_pico ≈ PEEP o ≈ 0, V_te ≈ 0 | `PAW_BAJA` |

Los otros eventos son `caida_o2` → `GAS_FALLA` o `FIO2_BAJA`, `caida_aire` → `GAS_FALLA` y `falla_alimentacion` → `ALIM_FALLA`. Ojo *(derivado)*: una desconexión también puede disparar `VT_BAJO`, `PEEP_BAJA` o `APNEA` en el firmware. Hay que revisar en `informe.py` cómo se reportan esas activaciones extra durante la ventana de un evento antes de decidir si se emiten.

### 8.2 Bucles (diap. 110–113)
- **P-V** (diap. 110–111): su forma depende de C, R, el patrón inspiratorio, el esfuerzo y la histéresis. **El área encerrada se relaciona con la energía disipada.** Un aplanamiento superior sugiere menor compliancia a volúmenes altos, pero no prueba sobredistensión por sí solo.
- **Flujo-volumen** (diap. 112): en una espiración pasiva ideal, V̇ = −V/(RC) = −V/τ, lineal en el modelo de un compartimento. **La pendiente da τ.** Las concavidades indican alteraciones del vaciado.

**→ Aplicación al obligatorio** *(derivado)*: con V̇ = −V/τ el firmware o la Raspberry Pi pueden estimar τ, y con ella R = τ/C, ajustando la pendiente de la rama espiratoria. Es otra forma de estimar la mecánica del paciente desconocido.

### 8.3 Asincronías (diap. 114–115)
Esfuerzo inefectivo, autodisparo, doble disparo, ciclado prematuro o tardío. No aplican al banco (paciente pasivo), pero sirven para la discusión del informe.

### 8.4 Fugas, modelo de VNI (diap. 125–128)

$$\dot V_{fuga}(t) = K\sqrt{P(t)} \qquad K = \frac{\int_{ciclo}\dot V_{medido}\,dt}{\int_{ciclo}\sqrt{P(t)}\,dt} \qquad \dot V_{pac}(t) = \dot V_{medido}(t) - K\sqrt{P(t)}$$

K se estima en cada ciclo imponiendo que el volumen que entra al paciente sea igual al que sale. Con fuga, el flujo puede no caer nunca hasta el umbral de ciclado, por lo que se programa un **T_I máximo de respaldo** (diap. 128).

**→ Aplicación al obligatorio** *(derivado)*: el evento `fuga[:R]` del banco es un orificio en el circuito. Con este estimador se puede cuantificar la fuga (Vti − Vte por ciclo) para la alarma y para congelar la corrección de volumen (anti-windup, §4.3).

### 8.5 Sistema de alarmas (diap. 145)
- Tres prioridades: **alta** (respuesta inmediata), **media** (respuesta rápida), **baja** (advertencia), con señales sonoras y visuales diferenciadas.
- Alarmas típicas:
  - Presión alta, presión baja, desconexión.
  - Volumen minuto alto o bajo, apnea.
  - FiO₂ fuera de rango.
  - Falla de suministro de gas o de energía, batería baja.
  - Falla técnica.
- **La desconexión es la alarma más crítica.** Se detecta por **caída de presión** o por la **diferencia entre volumen entregado y retornado**.

**→ Aplicación al obligatorio**: se corresponde con los códigos del protocolo (`PAW_ALTA`, `PAW_BAJA`, `PEEP_BAJA`, `APNEA`, `VT_ALTO`, `VT_BAJO`, `FIO2_ALTA`, `FIO2_BAJA`, `GAS_FALLA`, `ALIM_FALLA`, `COM_FALLA`) y con las prioridades A/M/B del frame `L`. La desconexión, por ser la más crítica, debería detectarse por **los dos criterios** (presión y volumen) y con prioridad alta.

### 8.6 Marco normativo (diap. 146)

| Norma | Alcance |
|---|---|
| IEC 60601-1 | Seguridad básica y desempeño esencial de equipos electromédicos |
| **IEC 60601-1-8** | **Sistemas de alarma** (sonidos de la Raspberry Pi) |
| ISO 80601-2-12 | Respiradores de cuidados intensivos |
| **ISO 80601-2-84** | **Respiradores de emergencia y transporte** (la categoría del obligatorio) |
| ISO 80601-2-72 | Respiradores domiciliarios para pacientes dependientes |
| ISO 14971 | Gestión de riesgos |
| IEC 62304 | Ciclo de vida del software |
| IEC 62366-1 | Ingeniería de usabilidad |

> **Concepto central, el desempeño esencial:** el equipo debe ventilar dentro de las tolerancias especificadas **o, si no puede, generar una alarma**.

---

## 9. Otros temas de la clase (poca relevancia directa para el diseño)

Se dejan las fórmulas por completitud y para el parcial.

- **HFOV** (diap. 116–122):
  - Ecuación ampliada: P = R·V̇ + V/C + I·dV̇/dt, con I la inertancia.
  - Impedancia: Z(jω) = R + j(ωI − 1/(ωC)).
  - Resonancia: f_r = 1/(2π√(IC)), ≈ 7 Hz con C = 0,05 L/cmH₂O e I = 0,01 cmH₂O·s²/L.
  - Eliminación de CO₂: V̇_CO₂ ∝ f·V_T².
  - Frecuencia de 3 a 15 Hz, T_I ≈ 33 %.
- **VNI** (diap. 123–124): CPAP y binivel (IPAP/EPAP; la diferencia equivale a una presión de soporte).
- **Alto flujo nasal** (diap. 129–134):
  - Hasta 60 L/min, gas a 37 °C y 44 mg/L, ≈ 1 cmH₂O por cada 10 L/min con la boca cerrada.
  - FiO₂ efectiva = [Q_AF·FiO₂ + (Q_pico − Q_AF)·0,21] / Q_pico. Con 40 L/min a FiO₂ 1,0 y demanda de 60 L/min da ≈ 0,74.
- **Capnografía** (diap. 135–138):
  - Beer–Lambert: I = I₀·e^(−εcl) a 4,26 µm. Mainstream o sidestream.
  - V_CO₂ = ∫ F_CO₂·V̇ dt.
  - Bohr–Enghoff: V_D/V_T = (PaCO₂ − PĒCO₂)/PaCO₂; un valor > 0,6 en el SDRA indica peor pronóstico.
- **P0.1** (diap. 140): caída de presión a los 100 ms de una oclusión. Valores > 3,5–4 cmH₂O indican impulso alto.
- **EIT** (diap. 141–144): 16 a 32 electrodos, reconstrucción regularizada Δσ = (JᵀJ + λ²RᵀR)⁻¹JᵀΔV, PEEP en el cruce de las curvas de colapso y de sobredistensión.

---

## 10. Resumen de guías de diseño (checklist)

1. **Lazo cerrado en todo lo que tenga actuador no ideal**: volumen (sensor de flujo), FiO₂ (celda de O₂ independiente del cálculo de mezcla). (diap. 19, 25)
2. **Calibrar** el sensor de flujo (cero y coeficientes de la curva tipo Rohrer), la celda de O₂ (dos puntos) y el caudal por línea del mezclador. (diap. 19, 31, 39)
3. **Integración de volumen** con una referencia que acote la deriva por offset. (diap. 39)
4. **Considerar la compliancia del circuito y el espacio muerto** al corregir el volumen entregado. (diap. 32–33)
5. **Control jerárquico** con funciones críticas aisladas y escalas de tiempo separadas. (diap. 44)
6. **Saturación y anti-windup** en las correcciones, porque el paciente es una planta variable. (diap. 46)
7. **Seguridad por capas**: alivio mecánico, supervisión de sensores y actuadores, watchdog, autotest. (diap. 47)
8. **Límite de presión como criterio de ciclado de seguridad** en VCV. (diap. 70, 76)
9. **T_E ≥ 3τ** para evitar auto-PEEP; vigilar el flujo al final de la espiración. (diap. 59–63)
10. **Pausa inspiratoria** para medir P_meseta, estimar R y C y calcular la driving pressure. (diap. 57, 94)
11. **Rangos protectores** para justificar límites y alarmas: V_T ≈ 6 mL/kg PBW, P_meseta ≤ 30, ΔP ≤ ~15 cmH₂O. (diap. 93–94)
12. **Desconexión = alarma de máxima prioridad**, detectada por presión y por Vti − Vte. (diap. 145)
13. **Desempeño esencial**: ventilar dentro de tolerancia o alarmar. (diap. 146)
14. **Declarar en el informe** las limitaciones del modelo RC (diap. 56), la falta de corrección BTPS (diap. 40) y la ausencia de humidificación en la simulación (diap. 41–43).
