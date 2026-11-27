# Fase 8 (a) — Acondicionamiento de señales, LTspice y esquema eléctrico (18 al 26 nov)

**Objetivo de la fase [R]:** los entregables de diseño físico. No dependen del firmware salvo por la ganancia de la celda de O2.

**Listo cuando [R]:** existen el esquema neumático, las simulaciones de LTspice con sus gráficas y la lista de materiales completa, y **la ganancia final de la celda ya está en el firmware**.

## Lo que pide la consigna [C p.7-8]

- **Módulo 1, acondicionamiento de señales**: adaptar las señales de los transductores y de la celda de O2 al rango del ADC del Arduino.
- Se pueden usar transductores con acondicionamiento integrado, módulos comerciales o circuitos de referencia ya desarrollados.
- **Hay que justificar la elección por rango, resolución y ruido requeridos.**
- **Se simulan en LTspice solo las etapas que agrega el grupo**, "como la amplificación de la celda de oxígeno".
- Sensor de flujo: proximal, de orificio variable tipo Hamilton, disponible en plaza. El grupo desarrolla toda la electrónica asociada: el transductor de presión diferencial, el acondicionamiento y el procesamiento a flujo, que es no lineal.
- La presión en la vía aérea se mide con un transductor en la toma proximal.
- Celda de O2: electroquímica galvánica, **con conector tipo plug de audio**. El grupo desarrolla su acondicionamiento.
  - Si la celda no estuviera disponible, se puede reemplazar por **un divisor de tensión con potenciómetro que entregue el mismo rango**.
- Niveles: Arduino a 5 V y Raspberry Pi a 3,3 V. **Hay que implementar una solución** [C p.9]. Cae en el esquema eléctrico de esta fase y en la capa física del protocolo de la fase 6 [R].

## Sensores de referencia del banco [M §3.3; B sensores.py]

| Señal | Sensor | Ubicación | Valor en la trama S | Transferencia | Error por juego | Ruido (σ) |
|---|---|---|---|---|---|---|
| `dp` | Orificio variable tipo Hamilton + **Sensirion SDP810-500Pa** (digital) | Proximal, pieza en Y | Cuentas con signo. Pa = dp / `escala_dp` (60 en la trama K) | ΔP = a·Q + b·(ρ/ρ_aire)·Q·\|Q\|, con Q en L/min. **Satura en ±500 Pa** | a y b ±5 %, cero ±0,3 Pa | 0,2 Pa |
| `paw_mv` | **MPX5010DP** (0–10 kPa) | Toma proximal | mV | V = 5,0·(0,09·P[kPa] + 0,04) | ±30 mV | 3 mV |
| `pres_mv` | **MPX5100DP** (0–100 kPa) | Reservorio | mV | V = 5,0·(0,009·P[kPa] + 0,04) | ±25 mV | 3 mV |
| `o2_uv` | Celda galvánica | Rama inspiratoria | µV en bornes | Proporcional a la **presión parcial** de O2. **9 a 13 mV en aire** según el juego. **t90 ≈ 12 s** | Sensibilidad en aire de 9000 a 13000 µV | 20 µV |
| `din` bit 0 | Entrada digital | — | 1 = red presente, 0 = falla | — | — | — |

- El banco recorta las salidas de los MPX entre 0 y 4900 mV [B].
- La lectura de la celda sube con la presión absoluta en el punto de medición, es decir con Paw [M §3.3].
- La relación de flujo depende de la densidad del gas, que cambia con la FiO2. **Sus coeficientes no se publican**: se obtienen con la jeringa virtual [M §3.3].

### Regla de la capa de sensores [M §3.3; R fase 2 y fase 8]

> En modo ingeniería, la capa de sensores del firmware convierte estos valores al mismo formato que leería del hardware real: las cuentas del SDP se usan tal cual; para las señales analógicas aplica la transferencia de la etapa de acondicionamiento diseñada por el grupo, si la hay, y la cuantización del conversor de 10 bits del Arduino (referencia de 5 V), para obtener las cuentas que devolvería analogRead().

Lo que tenés que **entregar al carril de firmware** es la transferencia de cada etapa que agregues, sobre todo la ganancia y el offset de la celda. Esa transferencia reemplaza la ganancia provisional de la fase 2, y después se recalibra la celda [R].

Si el grupo elige otros sensores para el prototipo real, tiene que justificarlo y adaptar esa capa [M §3.3].

## Tabla por señal que pide el roadmap [R]

Columnas: rango físico, salida del sensor, rango en el conversor, resolución por cuenta y ruido admisible.

**(derivado)** Valores de partida, con un ADC de 10 bits y referencia de 5 V, donde 1 cuenta = 4,88 mV:

| Señal | Rango que ve el banco | Resolución directa | Comentario |
|---|---|---|---|
| Paw (MPX5010DP) | 200 mV en 0 cmH2O. Recorte en 4900 mV ≈ 106 cmH2O. Por debajo llega a unos −4,5 cmH2O, donde la salida cae a 0 mV | **≈ 0,11 cmH2O por cuenta** | El ruido del banco (3 mV) es menor que una cuenta. Hay que justificar si alcanza sin ganancia o si conviene un filtro |
| Reservorio (MPX5100DP) | 200 mV en 0 kPa. Recorte ≈ **104 kPa (1,04 bar)** | **≈ 1,1 mbar por cuenta** | Condiciona la banda de presión del reservorio (ver la fase 1). Su pendiente se usa para medir el flujo de cada línea |
| Flujo (SDP810) | ±500 Pa = ±30000 cuentas | 1/60 Pa por cuenta | Digital (I2C en el real). No pasa por el ADC ni lleva etapa analógica |
| O2 (celda) | 9–13 mV con 21 %, unas 4,8 veces más con 100 % (≈ 43–62 mV), y más con Paw: unos 66 mV con 100 % y +60 cmH2O | Sin ganancia, **≈ 2 cuentas en todo el rango de aire**, inutilizable | **Necesita amplificación** |

### Amplificador de la celda de O2 [R]

Requisitos del roadmap:

- La ganancia no puede saturar en el peor caso: celda más sensible, 100 % y presión.
- Alimentación simple, bajo offset y filtro pasabajos.
- La celda es lenta (t90 ≈ 12 s), así que el filtro puede ser muy bajo sin perder información.

**(derivado)** Orden de magnitud: con unos 66 mV en el peor caso, una ganancia de ~65 a 70 lleva la salida a ~4,3–4,6 V con margen. Hay que verificarlo con el offset y la excursión de salida del amplificador elegido (rail-to-rail o no).

### Qué simular en LTspice [C p.8; R]

Solo las etapas agregadas:

- ganancia
- respuesta en frecuencia
- comportamiento en los extremos del rango
- efecto de las tolerancias (Monte Carlo o peor caso)

Se guardan los esquemáticos (`.asc`) y las gráficas en `ltspice/`. El `.gitignore` de la entrega excluye los `.raw`, `.log` y `.net` generados.

## Esquema eléctrico general [R]

Lo que tiene que incluir:

- Etapas de potencia de las válvulas on-off: V_O2, V_AIRE y V_INSP.
- Salida **PWM** de la válvula piloto, de 0 a 255 [M §3.4].
- Buzzer de falla del sistema del módulo de control.
- Entrada de **red presente**, el bit 0 de `din`.
- Alimentación de respaldo. La falla de alimentación es un evento y una alarma, y **el control sigue ventilando** [R fase 5].
- Enlace con la Raspberry Pi: UART por software en pines GPIO del Uno, con adaptación de 5 V a 3,3 V (divisor resistivo o conversor de nivel, con su esquema) [C p.9; R fase 6].
- Buzzer de alarmas clínicas del lado de la Raspberry Pi, con los patrones de IEC 60601-1-8 [C p.8].

## Decisiones tomadas (17/11, confirmadas por Santiago)

El detalle, las alternativas descartadas y la evidencia están en `Diseño/registro_decisiones_ia.md` (D-033 a D-039, IA-010) y en `Diseño/fase8_diseno.md`.

| Decisión | Resumen | Estado |
|---|---|---|
| D-033 | Celda **SGX-VOX** (alternativa SGX-AOX), con cable adaptador de su conector de 3 contactos a un plug de 3,5 mm | Vigente |
| D-034 | Sin termómetro ni barómetro. El firmware compensa la celda por Paw, con la réplica del RC aplicada a Paw. Error de FiO2: ±4,9 % (100 %) y ±3,1 % (60 %) en el peor caso lineal | Vigente |
| D-035 | Amplificar junto a la celda (G = 64,4; ganancia total 63,76), cable apantallado, RC de 3,2 Hz junto a A0 (τ = 49,2 ms). Arduino alimentado por Vin | Vigente |
| D-036 | Operacional **AD8628ARZ** (alternativas OPA333AID y MCP6V01-E/SN). El proveedor local no tiene MCP6002 ni LMC6482. TL081CP descartado | Vigente |
| D-037 | Ganancia fija sin preset. `SENSOR_FALLA` si la celda da en aire menos de ~8 mV o más de ~14 mV | Vigente |
| D-038 | MPX sin ganancia, alimentación ratiométrica sin resistencia en serie, RC de 1 kΩ / 100 nF (Paw) y 10 kΩ / 1 µF (reservorio). Paw se lee al final del tick, sin promediar el tick entero | Vigente |
| D-039 | SDP810 a 5 V por I2C, pull-ups de 4,7 kΩ, modo "average till read". SDP810 y MPX5010DP en la placa, con tubos a la pieza en Y | Vigente |

**El respirador no se construye** (Santiago, 17/11): no se compra ni se mide nada. La lista de materiales sigue siendo un entregable [C], así que se hace igual, como documento. La asignación de pines de la celda queda como procedimiento.

**(derivado)** Con esto, la tabla por señal y el amplificador de arriba quedan resueltos así: la celda lleva G = 64,4 (no 65–70, que eran el orden de magnitud inicial). El peor caso real es de 70,1 mV, no ~66, porque suma Paw sin alivio (82 cmH2O), una Patm de 1040 hPa y el error de temperatura.
