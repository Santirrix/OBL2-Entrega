# Fase 8 — Acondicionamiento de señales y simulación en LTspice

*Borrador del 17/11/2026, carril de diseño y documentación. Cubre la parte (a) de la fase 8: acondicionamiento de señales y LTspice. El esquema eléctrico general está en `Diseño/fase8_esquema_electrico.md` (19/11), y el esquema neumático, con su lista de materiales y la limpieza para O2, en `Diseño/fase8_esquema_neumatico.md` (19/11). Lo pendiente, en la sección 7.*

**Alcance.** Igual que en la fase 1, el equipo se diseña y se verifica en simulación; no se construye. Los circuitos se simulan en LTspice. Los componentes se especifican para la lista de materiales, pero no se compran ni se ensayan.

Cada decisión remite a su entrada D-xxx de `Diseño/registro_decisiones_ia.md`, donde están las alternativas descartadas. Lo marcado como **supuesto** no surge de la consigna, del manual del banco, del código del banco, de RMVS001 ni de las hojas de datos.

---

## 1. Señales y qué etapa lleva cada una

ADC de 10 bits con referencia de 5 V: 1 cuenta = 4,888 mV.

| Señal | Sensor | Rango físico de uso | Salida del sensor | Rango en el ADC | Resolución por cuenta | Ruido del banco (σ) | Etapa del grupo | Decisión |
|---|---|---|---|---|---|---|---|---|
| Presión en la vía aérea | MPX5010DP | 0–76 cmH2O (alivio del circuito, D-064; hasta el 20/11, 78); el sensor llega a 106 | 0,20–3,64 V (V = Vs·(0,09·P[kPa] + 0,04)), ya amplificada y compensada en temperatura | 41–745 cuentas | 0,11 cmH2O | 3 mV (< 1 cuenta) | Solo desacople y RC de 1,6 kHz | D-038 |
| Presión del reservorio | MPX5100DP | 0–0,865 bar (alivio, D-063; hasta el 20/11, 0,85); el sensor llega a 1,04 bar | 0,20–4,03 V (V = Vs·(0,009·P[kPa] + 0,04)) | 41–823 cuentas | 1,1 mbar | 3 mV (< 1 cuenta) | Solo desacople y RC de 16 Hz | D-038 |
| Flujo | Orificio tipo Hamilton + SDP810-500Pa | ±500 Pa | Digital, I2C: 60 cuentas/Pa | No pasa por el ADC | 1/60 Pa | 0,2 Pa | Ninguna analógica: interfaz I2C | D-039 |
| O2 | Celda galvánica SGX-VOX | 8,5–70,1 mV (sección 2.2) | Tensión propia, sin alimentación | 0,54–4,47 V = 111–915 cuentas | 0,12–0,19 % de O2 | 20 µV en la celda = 1,3 mV en el ADC (0,26 cuentas) | **Amplificador no inversor de G = 64,4 y RC de 3,2 Hz** | D-033 a D-037 |
| Red presente (`din` bit 0) | — | Presente / ausente | — | Entrada digital (D2, en bajo = red presente) | — | — | Contacto seco AC OK de la fuente, con pull-up de 1 kΩ, 10 kΩ en serie y 100 nF (`fase8_esquema_electrico.md` 7.1) | D-045 |

**Por qué solo la celda lleva una etapa propia.** Los dos MPX ya traen amplificación, offset y compensación de temperatura en el chip, y su salida ocupa casi todo el rango del ADC. Con 0,11 cmH2O y 1,1 mbar por cuenta, una ganancia extra no mejora nada que importe. El SDP810 es digital. La celda, en cambio, sin ganancia daría unas 2 cuentas en todo el rango de aire: es inutilizable. La consigna pide simular en LTspice "solo las etapas que agrega el grupo, como la amplificación de la celda de oxígeno" [C p. 8]. Igual se simulan los RC de los MPX (sección 3.4), porque el retardo de Paw condiciona el corte predictivo de la fase 1.

---

## 2. Celda de O2

### 2.1 Elección de la celda (D-033)

De las celdas galvánicas que vende DigiKey, la mayoría son de seguridad industrial (0–25 % de O2). Solo dos están pensadas para ventiladores y miden 0–100 %: la **SGX-VOX** (elegida) y la SGX-AOX (alternativa).

| Dato de la hoja de la SGX-VOX | Valor | Consecuencia para el diseño |
|---|---|---|
| Salida en aire (20 °C, 1 atm) | 9–13 mV | Coincide con el rango del banco (9000–13000 µV, `sensores.py`). Es la dispersión **entre unidades**: cada celda tiene una sensibilidad fija que se calibra |
| Linealidad / offset | Lineal en 0–100 %, offset < 0,1 % de O2 | Alcanza con una calibración en dos puntos (21 % y 100 %) |
| t90 | < 5 s | Más rápida que la del banco (12 s): lo que funcione en el banco también funciona con la real |
| Carga | ≥ 10 kΩ | Etapa no inversora, de entrada de alta impedancia |
| Presión de trabajo | 500–2000 mbar absolutos | Va en la rama inspiratoria (≤ ~1,09 bar absolutos) |
| Compensación de temperatura | < 2 % de O2 entre 0 y 40 °C | Incorporada: no hace falta termistor |
| Deriva / vida útil | < 5 % por año / 375 000 %O2·h | Hay que recalibrar periódicamente y prever una celda de repuesto (≈ 156 días a 100 % de O2) |
| Mecánica / conector | Rosca M16×1; conector de 3 contactos **sin asignación de pines publicada** | No es un plug de audio: hace falta un cable adaptador a un plug de 3,5 mm para cumplir la consigna [C p. 8] |
| Sensibilidad cruzada | CO2 +0,3 % de la señal por 1 % de CO2; no apta con anestésicos | En la rama inspiratoria casi no hay CO2. Va a limitaciones |

**Asignación de pines del conector.** Los tres contactos son el ánodo, el cátodo y uno sin conexión o puenteado a alguno de los otros dos. La hoja no da el orden. **El respirador no se construye, así que no se mide:** el procedimiento queda documentado para una construcción real. Se determina midiendo la celda en aire con un multímetro en la escala de mV. La entrada de 10 MΩ del multímetro respeta la carga mínima de 10 kΩ.

1. Medir la tensión entre cada par de contactos (3 pares). El par que da **9–13 mV** es el de la señal.
2. Con lectura positiva, la punta roja está en el **cátodo (+)** y la negra en el **ánodo (−)**. En una celda galvánica de O2 el cátodo, donde se reduce el O2, es el terminal positivo.
3. El tercer contacto se identifica así:
   - Si da 0 mV contra uno de los dos y la misma tensión que él contra el otro, está puenteado a ese.
   - Si no da una lectura estable, no tiene conexión.
   - En los dos casos queda sin conectar en el cable.
4. Cable: **punta = cátodo, manga = ánodo** (GND de la placa) y anillo libre. Es lo que espera el amplificador: la celda entre la entrada no inversora y GND, con Rpd en paralelo.

Conviene medir con resistencia solo después de identificar la tensión: el óhmetro inyecta corriente en una celda que genera la suya, y la lectura no es confiable.

### 2.2 Qué mide y peor caso

La celda responde a la **presión parcial** de O2, no al porcentaje: el banco la modela como `sens × fracción/0,2095 × (Patm + Paw)/Patm` (`sensores.py:76-77`, M §3.3). Los 70,1 mV del peor caso no figuran en la hoja: se calculan desde los 9–13 mV en aire para fijar una ganancia que nunca sature.

| Paso (celda de 13 mV) | Factor | Tensión | Origen |
|---|---|---|---|
| Aire (20,95 % de O2, 1 atm) | — | 13,0 mV | Hoja de datos |
| 100 % de O2 | × 100/20,95 | 62,1 mV | Linealidad (hoja) |
| Paw = 82 cmH2O | × (1013 + 80,4)/1013 = 1,079 | 67,0 mV | Presión máxima sin alivio, con el piloto en 255 (fase 1, sección 2.2) |
| Patm de 1040 hPa | × 1,026 | 68,8 mV | **Supuesto**: día de presión alta |
| Error de la compensación de temperatura | × 1,02 | **70,1 mV** | Hoja (< 2 %) |

En el otro extremo, el caso de **resolución** usa una celda gastada de **8,5 mV en aire** (**supuesto**: algo menos que el mínimo de la hoja, que avisa que la deriva puede llevarla por debajo de 9 mV).

### 2.3 Compensaciones: Paw sí; temperatura y Patm no (D-034)

| Efecto | Tamaño | Qué se hace |
|---|---|---|
| Presión en la vía aérea | +1,5 % de la lectura con Paw media de 15 cmH2O; +6,8 % en un pico de 70 | **Se compensa en el firmware** con la Paw del MPX5010DP. Sin compensar, con FiO2 100 % la lectura pasa de 100 % y puede disparar `FIO2_ALTA` |
| Presión atmosférica | ~20 hPa por el clima ≈ 2 % | La absorbe la calibración en aire; queda solo el cambio desde la última calibración |
| Temperatura | < 2 % (hoja) | La compensa la celda. Además, el banco trabaja a temperatura constante, así que un termómetro no se podría probar |

**Compensación:** `FiO2 = lectura × Patm_nom / (Patm_nom + Paw)`, con Patm_nom = 1013,25 hPa fija (el error de segundo orden por usar la nominal es ≈ 0,1 %). En el banco el término de presión es instantáneo y el retardo de la celda se aplica solo a la fracción. Como la señal llega al ADC ya filtrada por el RC analógico (2.4), **el firmware tiene que aplicarle a Paw la misma réplica digital del RC antes de dividir**. Si no, queda un error que oscila con cada respiración (sección 5).

**Presupuesto de error con Paw compensada** (caso desfavorable: Patm cambió 20 hPa desde la calibración, temperatura en todo el rango y un mes de deriva):

| Fuente | FiO2 100 % | FiO2 60 % |
|---|---|---|
| Temperatura (≤ 2 % de la lectura) | ±2,0 | ±1,2 |
| Patm: ±20 hPa desde la calibración | ±2,0 | ±1,2 |
| Deriva de un mes (< 5 % por año) | ±0,4 | ±0,25 |
| Error residual de la compensación de Paw (±1,5 cmH2O) | ±0,15 | ±0,1 |
| ADC (no linealidad de 1,5 LSB, celda gastada) y ruido | ±0,3 | ±0,3 |
| **Suma lineal (peor caso)** | **±4,9 % de O2** | **±3,1 % de O2** |
| Suma cuadrática | ±2,9 % | ±1,7 % |

- **RMVS001 pide ±5 %** del valor ajustado: se cumple con la suma lineal, con poco margen (0,1 %).
- **El banco exige ±3 %** para considerar estable la FiO2 (`informe.py`), pero en el banco no varían la temperatura ni la Patm. Ahí solo pesan el error residual de Paw, el ADC y la calibración: menos de ±0,5 %.
- La fila del ADC sale de la tabla 28-8 de la hoja del ATmega328P (sección 3.5): 1,5 LSB = 7,3 mV, que con la celda gastada (25,9 mV por punto de O2) son 0,28 % de O2. El offset y la ganancia del ADC los absorbe la calibración en dos puntos.

### 2.4 Cadena y circuito (D-035)

```
 [Celda VOX]─adaptador─[plug 3,5 mm]→[jack │ PLACA DEL AMPLIFICADOR]══ cable apantallado ══[PLACA ARDUINO]
   8,5–70 mV                            protección + G = 64,4 + driver      0,5–4,5 V          RC → A0
                                        filtro de alimentación   ←──── +5 V, GND ────          GND en estrella
```

La celda **no se alimenta**: es galvánica y genera su propia señal. Solo el operacional usa los 5 V. Se amplifica junto a la celda para que la señal de pocos mV recorra unos centímetros, y por el cable viaje una señal de volts y baja impedancia, poco sensible a la interferencia de las válvulas y del PWM del piloto.

| Bloque | Componentes | Función |
|---|---|---|
| Entrada | Rpd 1 MΩ a GND | Si la celda se desconecta, la salida cae a ~0 V y el firmware lo detecta. Respeta la carga mínima de 10 kΩ |
| | Rin 10 kΩ + Cin 100 nF (polo 159 Hz) | Protección contra descargas en el jack (la celda se cambia cada pocos meses) y filtro de RF |
| Amplificador | AD8628 no inversor, Rf 63,4 kΩ / Rg 1,00 kΩ (E96, 1 %): **G = 64,4** | Lleva los 70,1 mV del peor caso a ~4,5 V |
| | Cf 22 nF en paralelo con Rf (polo 114 Hz) | Limita el ancho de banda y atenúa el rizado de conmutación interna del chip |
| Salida | Ro 470 Ω en serie | Aísla al operacional de la capacidad del cable (~100 pF/m) |
| Alimentación | 100 Ω + 10 µF + 100 nF junto al chip (polo 159 Hz) | Filtra el ruido digital de los 5 V del Arduino; con ~1 mA cae 0,1 V |
| Cable | Apantallado de 3 conductores, ~1,5 m (**supuesto**), malla a GND solo del lado del Arduino | Evita lazos de masa |
| Placa Arduino | Rlp 10 kΩ + Clp 4,7 µF junto a A0 | Pasabajos principal; Clp es además la reserva de carga del ADC |
| Masas | Estrella en el GND del Arduino; las válvulas vuelven por su propio cable | Las corrientes de las solenoides no circulan por la masa de la señal |

**Frecuencia de corte: 3,2 Hz.** Tiene que quedar bastante por encima de la respiración (0,2–0,5 Hz), para que la réplica digital del RC aplicada a Paw no tenga que ser exacta, y bastante por debajo de 50 Hz. Muestreando a 100 Hz, los 50 Hz de la red se pliegan a casi 0 Hz, y ningún filtro digital los puede sacar después. El polo dominante es (Ro + Rlp)·Clp = 10,47 kΩ × 4,7 µF = **49,2 ms**.

**La celda no es ratiométrica.** Los MPX se alimentan de los mismos 5 V que usa de referencia el ADC, y las variaciones se cancelan. La celda entrega una tensión propia: si los 5 V cambian después de calibrar, la lectura de O2 cambia en la misma proporción. Por USB (4,75 a 5,25 V) eso es hasta ±5 %, más que todo el presupuesto. Por eso **el Arduino se alimenta por Vin** (fuente o batería de respaldo, por encima de ~6,6 V, cuando la Uno desconecta el USB), con su propio regulador. La corrección opcional con la referencia interna de 1,1 V solo sirve en forma relativa: su valor varía de 1,0 a 1,2 V entre chips, así que se toma como base el valor leído al calibrar. En modo ingeniería no aparece, porque la capa simulada usa una referencia ideal de 5 V.

### 2.5 Operacional: AD8628ARZ (D-036)

Con G = 64,4, una cuenta del ADC equivale a 76 µV en la entrada. Todos los candidatos de deriva cero tienen un offset máximo de 15 µV o menos (< 0,2 cuentas), y además la calibración lo absorbe. Lo que decide es otra cosa:

1. **Modelo en LTspice:** la AD8628 trae modelo incluido (la simulación es un entregable).
2. **Encapsulado SOIC-8:** se suelda a mano y entra en un adaptador a DIP.
3. **Alimentación de 2,7 a 5,5 V**, entrada que incluye la tierra (la celda da 0–70 mV) y salida rail-to-rail (llega a ~4,65 V con 4,75 V de alimentación).

**Alternativas para la lista de materiales:** OPA333AID (TI) y MCP6V01-E/SN (Microchip), con la misma distribución de pines en SOIC-8 (entradas en 2 y 3, salida en 6, alimentación en 4 y 7): cualquiera reemplaza a otra sin cambiar la placa. Se consultó al proveedor local por **MCP6002** y **LMC6482** (DIP-8, CMOS rail-to-rail), que habrían servido sin cambiar el diseño: **no los tiene** (17/11). Por eso los tres operacionales de la lista son importados.

**Descartado: TL081CP** (disponible en plaza). Con 5 V simples la entrada no llega a la tierra (hay que quedarse 3–4 V por encima de V−, y si se baja la salida se invierte), la salida queda entre ~1,5 y ~3,5 V y el offset llega a 15 mV (~1 V a la salida). Funcionaría con fuente doble, un preset de offset y protección del ADC, pero son tres bloques más para justificar.

### 2.6 Ganancia fija, sin preset (D-037)

- La calibración en dos puntos absorbe la diferencia entre celdas (9 a 13 mV): cada celda queda como una constante distinta en el firmware.
- La ganancia fija ya cubre los dos extremos: la celda de 13 mV no satura (sección 2.7) y la gastada de 8,5 mV resuelve 0,19 % de O2 por cuenta.
- Un preset podría moverse con la vibración después de calibrar, y nada lo detectaría. Deriva de 100 a 250 ppm/°C, contra 25 a 50 de una resistencia de película metálica, y suma un ajuste manual al procedimiento.
- **Con ganancia conocida, el firmware sabe cuántos mV da la celda en aire**, y puede rechazar la calibración (`SENSOR_FALLA`) si da menos de ~8 mV o más de ~14 mV: celda gastada, desconectada o defectuosa. Con un preset esa detección no funciona.
- El potenciómetro que menciona la consigna es otra cosa: un divisor que **reemplaza a la celda** si no se consigue [C p. 8]. Sirve como accesorio para probar la placa sin gastar una celda.

### 2.7 Verificación en LTspice

Cuatro archivos con el mismo circuito, en `OBL2 - Entrega/ltspice/`. La celda es una fuente de Thevenin con Rcel = 10 kΩ (**supuesto**: la hoja no da la impedancia de salida; solo cambia la ganancia en ~1 %, que la calibración absorbe).

| Archivo | Análisis | Resultado | Criterio |
|---|---|---|---|
| `o2_acond_dc.asc` | Barrido de 0 a 80 mV con alimentación de 4,75 / 5 / 5,25 V | Ganancia total **63,76** (64,4 × 0,990 del divisor Rcel–Rpd). 8,5 mV → 0,542 V; 13 mV → 0,829 V; **70,1 mV → 4,470 V**. Con 80 mV y 4,75 V satura en 4,656 V | El peor caso no satura ✓ |
| `o2_acond_ac.asc` | Respuesta en frecuencia | 36,09 dB en DC; **fc = 3,23 Hz**; −0,05 dB a 0,33 Hz (20 rpm); −26 dB a 50 Hz, −90,6 dB a 1 kHz y −154 dB a 15 kHz, respecto de DC | Pasa la respiración, atenúa la red y el rizado de conmutación ✓ |
| `o2_acond_mc.asc` | Monte Carlo, 200 corridas: R 1 %, cerámicos 10 %, 4,7 y 10 µF 20 % | Ganancia 62,7 a 64,9; fc 2,67 a 4,04 Hz; peor caso **4,40 a 4,55 V**; celda gastada 0,533 a 0,552 V | No satura en ninguna corrida ✓ |
| `o2_acond_tran.asc` | 70 s: FiO2 21 → 100 → 21 %, 20 rpm con Paw de 10 a 30 cmH2O, 10 mV de 50 Hz en el cable (**supuesto** pesimista) | 21 %: 0,842 V; 100 %: 4,008 V (a mano: 0,8415 / 4,0074); t90 = 5,14 s; rizado a 100 % de 73,9 mV pp, de los cuales 72,6 mV son el efecto de Paw y **1,3 mV la interferencia de 50 Hz** (0,27 cuentas) | Coincide con el cálculo a mano ✓ |

Figuras (en `OBL2 - Entrega/ltspice/graficas/`, PNG y SVG): `o2_dc_transferencia`, `o2_ac_bode`, `o2_mc_tolerancias` y `o2_tran`.

El Monte Carlo no varía el offset del operacional, porque el modelo de la AD8628 está encriptado. Como máximo son 5 µV, ~0,3 mV a la salida: despreciable.

---

## 3. Transductores de presión MPX5010DP y MPX5100DP (D-038)

### 3.1 Sin etapa de ganancia

La salida ya cubre casi todo el rango del ADC y los alivios quedan por debajo de la saturación de cada sensor: 76 cmH2O contra ≈ 106, y 0,865 bar contra 1,04 bar (valores del 20/11; antes 78 y 0,85). Una etapa de ganancia no aporta nada (sección 1).

### 3.2 Alimentación ratiométrica

Los dos MPX son ratiométricos dentro de 4,75–5,25 V (nota 2 de la tabla de características de operación: tabla 2 del MPX5010, tabla 4 del MPX5100). Alimentados del mismo 5 V que es la referencia del ADC, la lectura queda `cuentas = 1023·(0,09·P + 0,04)`, sin Vs. Por eso:

- Desacople de las hojas de datos (Fig. 3 del MPX5010 y Fig. 7 del MPX5100): 1 µF y 10 nF en Vs, 470 pF en la salida.
- **Sin resistencia en serie en la alimentación**, a diferencia del operacional de la celda. Con 10 Ω y ~7 mA de consumo caerían 70 mV, que son un 1,4 % de error de escala. Se usa una ferrita.

### 3.3 Filtro y retardo de Paw

El corte predictivo de la fase 1 (D-026) usa una subida de hasta **11,1 cmH2O por tick**. Cualquier retardo en la lectura de Paw se traduce en presión: a esa pendiente, 1 ms de retardo son 1,1 cmH2O.

- **Paw: RC de 1 kΩ y 100 nF (polo de 1,6 kHz).** El sensor ya tiene una respuesta de 1 ms (10–90 %), equivalente a τ = 0,46 ms. Con 4,7 kΩ el error en la rampa sube de 0,6 a 1 cmH2O sin ganar nada a cambio. A 100 Hz de muestreo ningún RC compatible con el corte predictivo es un verdadero antialiasing. El capacitor hace de reserva de carga del ADC y filtra el ruido de alta frecuencia. La interferencia de 50 Hz es poco probable, porque el sensor va en la placa y la presión llega por tubo.
- **Reservorio: RC de 10 kΩ y 1 µF (polo de 16 Hz).** La señal es lenta, y el retardo de 10 ms no cambia la pendiente que usa la calibración del flujo de cada línea (D-016). Lo que falte de filtrado se hace en el firmware.
- **No promediar las conversiones de Paw durante todo el tick.** El promedio de un tick tiene un retardo de medio tick (5 ms), que a 11,1 cmH2O por tick son 5,5 cmH2O: diez veces todo lo analógico. Si se promedia, que sea una ráfaga corta de 2 a 4 conversiones al final del tick (< 0,5 ms).

### 3.4 Verificación en LTspice

Dos archivos, `mpx_acond_ac.asc` y `mpx_acond_tran.asc`, con los dos canales, la alimentación compartida (ferrita de 0,3 Ω, **supuesto**, y 12 mA de consumo típico) y un modelo del ADC del ATmega328P: el multiplexor alterna entre los dos canales sin pausa, que es el peor caso de carga.

| Medición | Resultado | Criterio |
|---|---|---|
| Ganancia de Paw | 44,1 mV por cmH2O | 5 × 0,09 × 0,0980665 ✓ |
| Corte de Paw | 334 Hz | Lo limita el sensor, no el RC |
| Retardo de Paw en la rampa de 11,1 cmH2O/tick | 0,55 ms (sensor 0,46 + RC 0,10) con 1 kΩ; 0,92 ms con 4,7 kΩ | — |
| Error de Paw al final de la rampa | **0,62 cmH2O** con 1 kΩ; 1,03 con 4,7 kΩ | Chico frente a 11,1 cmH2O por tick ✓ |
| Error de Paw en la bajada (1300 cmH2O/s, más rápida que la subida) | −0,73 cmH2O con 1 kΩ; −1,21 con 4,7 kΩ | La lectura queda por encima de la real: no compromete el corte en Plím |
| Error ratiométrico (caída en la ferrita, Paw de 70 cmH2O) | −0,05 cmH2O | Despreciable ✓ |
| Ondulación que deja el multiplexor en el pin | 18 µV (Paw), 50 µV (reservorio) | ≪ 1 cuenta (4,9 mV) ✓ |
| Corrimiento DC por el multiplexor en el reservorio | 1,7 mV (14 pF × 2,5 V / 208 µs × 10 kΩ) | 1/3 de cuenta en el peor caso ✓ |
| Corte del reservorio / atenuación a 50 Hz | 15,9 Hz / −10,4 dB | — |
| Pendiente del reservorio leída (real: −100 kPa/s) | −100,2 kPa/s | El retardo no cambia la pendiente ✓ |
| Corriente pedida al sensor | 6 µA de máximo | < 0,1 mA que puede entregar (hoja) ✓ |

Figuras: `mpx_ac_bode`, `mpx_tran_paw` y `mpx_tran_reservorio`.

`mpx_acond_tran.asc` compara 1 kΩ y 4,7 kΩ con `.step`, lo que deja la elección justificada. Con la resistencia del multiplexor en 1 kΩ y en 100 kΩ (los extremos de la hoja) los resultados no cambian: el error depende de la carga que transfiere cada conversión, no de esa resistencia.

### 3.5 ADC del ATmega328P

Valores del modelo contrastados con la hoja (Atmel-7810, versión Automotive):

| Parámetro | Hoja | Dónde |
|---|---|---|
| Capacidad de muestreo | 14 pF | Fig. 23-8 |
| Resistencia del multiplexor | 1 a 100 kΩ | Fig. 23-8 |
| Impedancia de fuente recomendada | ~10 kΩ o menos | Sec. 23.6.1 |
| Reloj del ADC | 50 a 200 kHz para 10 bits; el Arduino usa 16 MHz/128 = 125 kHz | Sec. 23.4 |
| Muestreo / conversión | 1,5 / 13 ciclos de reloj (104 µs) | Tabla 23-1 |
| Exactitud | Error total 2,2 típ. / 3,5 máx. LSB; no linealidad 1,5 LSB; offset y ganancia ±3,5 LSB (a 4 V y 200 kHz) | Tabla 28-8 |
| AVCC | Dentro de ±0,3 V de VCC | Tabla 28-8 |
| Referencia interna | 1,0 / 1,1 / 1,2 V | Tabla 28-8 |
| Pull-up interno | 20 a 50 kΩ | Sec. 28.2 |

Lo que la exactitud del ADC significa para cada señal:

- **Paw:** el offset lo elimina la calibración de cero. Quedan el error de ganancia (~0,24 cmH2O a 70 cmH2O) y la no linealidad (0,17 cmH2O).
- **Celda de O2:** la calibración en dos puntos elimina el offset y la ganancia. Queda la no linealidad: 0,18 a 0,28 % de O2, ya incluida en el presupuesto de 2.3.

La hoja es la versión Automotive; el Uno usa el ATmega328P comercial. El núcleo del ADC es el mismo. Usar esta hoja para la exactitud es conservador (**supuesto**: no se contrastó con la hoja comercial).

---

## 4. Sensor de flujo SDP810-500Pa (D-039)

- **Sin etapa analógica:** es digital, por I2C.
- **Alimentado a 5 V.** Acepta 2,7–5,5 V y sus pines toleran VDD + 0,3 V, así que no hace falta adaptar niveles con el Uno.
- **Pull-ups externos de 4,7 kΩ a 5 V** y 100 nF junto al sensor. Los internos del ATmega (20 a 50 kΩ) son demasiado débiles.
- **Medición continua de presión diferencial con "average till read"** (sec. 5.2 de la hoja). El sensor mide cada 0,5 ms y entrega el promedio desde la lectura anterior. Leyéndolo una vez por tick son ~20 muestras promediadas: el antialiasing viene dentro del sensor. Se usa la compensación de presión diferencial, no la de flujo másico.
- **Ubicación: en la placa, no en la pieza en Y.** I2C está pensado para distancias de placa. El SDP810 y el MPX5010DP se conectan con tubos a la pieza en Y, como en los sensores proximales tipo Hamilton. Paw se toma, si la pieza lo permite, del puerto del lado del paciente. Así no viaja señal eléctrica hasta el paciente. El precio es un retardo neumático de pocos ms, que va a limitaciones.
- **Pines:** el I2C del Uno usa A4 y A5. Quedan A0 (O2), A1 (Paw), A2 (reservorio) y A3 libre, por ejemplo para medir la batería.

---

## 5. Lo que la fase 8 le pide al firmware

Reemplaza la ganancia provisional de la fase 2. En modo ingeniería, la capa de sensores convierte cada valor de la trama S en las cuentas que devolvería `analogRead()` [M §3.3]:

| Señal | Transferencia en modo ingeniería | En el firmware, para ambos modos |
|---|---|---|
| O2 | `V_celda = o2_uv · 10⁻⁶`; filtro de primer orden con **τ = 49,2 ms** (por tick, α = 1 − e^(−10/49,2) = 0,184); `cuentas = round(1023 · 63,76 · V_filtrada / 5)`, recortado a 0–1023 | Aplicarle a Paw la misma réplica del RC (τ = 49,2 ms) y después `FiO2 = lectura · 1013,25 / (1013,25 + Paw_filtrada[hPa])`. Calibración en dos puntos por celda. `SENSOR_FALLA` si en aire da menos de ~104 cuentas (8 mV) o más de ~183 (14 mV) |
| Paw | `cuentas = round(1023 · paw_mv / 5000)` (el RC es despreciable a 100 Hz) | Calibración de cero. Conversiones al final del tick, sin promediar el tick entero |
| Reservorio | `cuentas = round(1023 · pres_mv / 5000)` | Calibración de cero; el filtro adicional para la pendiente, en el firmware |
| Flujo | Cuentas del SDP tal cual | Una lectura por tick en modo "average till read" |

**Corrección respecto de lo dicho antes en el carril:** el τ de la celda es 49,2 ms, no ~47 ms. Hay que incluir Ro (470 Ω) en serie con Rlp. El valor coincide con la fc de 3,23 Hz medida en LTspice.

**Números que se agregaron al pasarlo al firmware** (sección 8 del PDF de traspaso, 17/11):

- **Sin la réplica del RC en Paw**, la FiO2 calculada salta hasta +2,2 % de la lectura en cada bajada de Paw. Con la réplica discretizada por tick queda por debajo de 0,2 %. Se estimó con una respiración de PEEP 5 → 35 cmH2O en 1 s y una bajada a 1300 cmH2O/s (script en el scratchpad de la sesión, no conservado). Sumado a los ±4,9 % del presupuesto daría ±7,1 %, fuera de los ±5 % de RMVS.
- **Cuentas esperadas en la calibración de O2** (Paw = 0, celdas de 9 a 13 mV): de 117 a 170 en aire y de 560 a 810 con 100 %.
- **Pendiente del reservorio:** una línea sube ~12 cuentas por tick (75 L/min en 1 L, isotérmico). La cuantización de ±1 cuenta da ±8 % en la diferencia de un solo tick, del orden de la distancia entre los umbrales de 70 y 90 % de `GAS_FALLA` (D-028). Se recomienda, sin imponerlo, filtrar la pendiente sobre varios ticks.
- **Modo real:** pines A0–A2 y A4/A5 (sección 4) y `analogReference(DEFAULT)`, porque los MPX son ratiométricos.

---

## 6. Trazabilidad

| Archivo | Qué hace |
|---|---|
| `OBL2 - Entrega/ltspice/o2_acond_{dc,ac,mc,tran}.asc` | Celda de O2 (2.7). `o2_acond_ac.asc` está acomodado a mano; los otros tres se derivan de él |
| `OBL2 - Entrega/ltspice/mpx_acond_{ac,tran}.asc` | MPX y ADC (3.4). `mpx_acond_ac.asc` está acomodado a mano; el `tran` se deriva de él |
| `Diseño/ltspice_scripts/` | Generadores: `gen_o2.py` y `gen_mpx.py` (versiones iniciales), `derivar_o2.py` y `derivar_mpx.py` (copian el dibujo del `ac` acomodado a mano a los demás análisis; cambian solo las fuentes de estímulo y las directivas). **No correr los `gen_*` sobre la carpeta de entrega: sobrescriben los dibujos acomodados a mano** |
| `Diseño/ltspice_scripts/graficas_ltspice.py` | Lee los `.raw` y genera las siete figuras. Uso: `python graficas_ltspice.py <carpeta con los .raw> <carpeta de salida>` (requiere numpy y matplotlib). Los valores que imprime y rotula coinciden con los `.meas` de LTspice |
| `OBL2 - Entrega/ltspice/graficas/` | Las figuras, en PNG (200 dpi, para el informe) y SVG |
| `Diseño/datasheets/` | SGX-VOX, MPX5010, MPX5100, SDP8xx y ATmega328P. Desde el 19/11, también las del esquema eléctrico (`fase8_esquema_electrico.md`, sección 14) |
| `Diseño/gen_pdfs_traspaso.py` | Genera los PDF de traspaso a los carriles. La sección 8 del de firmware es la sección 5 de este documento, con el porqué de cada punto. Uso: `python gen_pdfs_traspaso.py <carpeta de salida> firmware` (requiere reportlab). Copias en `Diseño/` y en `OBL2 - Entrega/` |

**Para reproducir:** abrir el `.asc` en LTspice 26, correrlo y ver las mediciones en *View → SPICE Error Log* (Ctrl+L). En lote: `LTspice.exe -netlist archivo.asc` y después `LTspice.exe -b archivo.net`; las mediciones quedan en el `.log`. El `.gitignore` de la entrega excluye los `.raw`, `.net` y `.log`.

---

## 7. Pendiente de la fase 8

**De esta parte:**
- [x] **Gráficas** de LTspice para el informe (17/11): siete figuras en `OBL2 - Entrega/ltspice/graficas/`.
- [x] Reacomodar a mano `mpx_acond_ac.asc` y copiar el dibujo a `mpx_acond_tran.asc` (17/11).
- [x] Asignación de pines de la celda VOX: queda el procedimiento de medición (2.1). No se mide porque el respirador no se construye (17/11). Cable al plug de 3,5 mm: punta = cátodo (+), manga = ánodo (− / GND), anillo libre.
- [x] Proveedor local: no tiene MCP6002 ni LMC6482 (17/11). Quedan AD8628ARZ, OPA333AID y MCP6V01-E/SN (D-036).
- [x] Pasar la sección 5 al carril de firmware: sección 8 de `Fase1_para_carril_firmware.pdf` (17/11), con el porqué de cada punto. Falta que el carril confirme y repita la calibración de O2.

**De la fase 8 en general:**
- [x] **Esquema eléctrico general** (17–19/11): `OBL2 - Entrega/informe/esquema_electrico/` (KiCad 9, 4 hojas jerárquicas y PDF). Cálculos, pines, supuestos y lista de componentes en `Diseño/fase8_esquema_electrico.md`. Decisiones D-040 a D-049, **vigentes** (confirmadas por Santiago el 19/11). Cubre:
  - drivers de V_O2, V_AIRE y V_INSP: IRLZ44N y UF4007;
  - piloto: regulador E/P, PWM de timer2 a 31,37 kHz en D3, filtro de 2 polos y LM358B;
  - buzzer de falla activo, que suena con el Uno en reset;
  - red presente por el contacto AC OK de la fuente, en D2;
  - PSC-100A-C con UPS y batería VRLA de 12 V 9 Ah: 1,7 h degradada con la carga media (≥ 20 min, RMVS Elec. 2c). Uno por VIN con +9 V de un L7809; batería medida en A3;
  - enlace por D8/D9 con conversor BSS138;
  - alarma clínica con PWM de la RPi y parlante;
  - desde el 20/11 (revisión de la fase 8, `Diseño/revision_fase8.md`): apagado suave con SW101 como señal y Q101 en el bus (D-060, RMVS Mon. 1b), AltSoftSerial (D-061), buzzer continuo después de un watchdog (D-062), red GND_RPI y símbolos con los pines de sus hojas. D-060 a D-062 **Vigentes** (confirmadas por Santiago el 20/11).

  ERC sin errores ni avisos, y netlist idéntico a las conexiones previstas (120 redes el 20/11). Simulados en LTspice: la línea piloto y el conversor de nivel. **Desde el 18/11 los `.kicad_sch` editados a mano son la fuente: no correr `gen_esquema.py` sobre la entrega.**
- [x] **Esquema neumático** con simbología ISO 1219-1 (19/11): `OBL2 - Entrega/informe/esquema_neumatico/` (KiCad 9, biblioteca propia, PDF y SVG). Lleva las presiones, diámetros y flujos de la fase 1, los tubos del sensor Hamilton al SDP810 y al MPX5010DP (sección 4), y lo que el banco modela y lo que no. Componentes, materiales, limpieza para O2 (PL-O2-01), procedimientos de medición y supuestos en `Diseño/fase8_esquema_neumatico.md`; cálculos en `Diseño/neumatica_calculos.py`. Decisiones D-050 a D-059 (Vigentes: confirmadas por Santiago el 23/11). Cambios respecto de lo anterior:
  - el piloto se alimenta por una selectora aire/O2 (D-050);
  - los filtros van trampa → coalescente (D-054);
  - la presión se ajusta en la entrada del oído (D-051);
  - las válvulas Y201–Y203 son SMC VX214 de plaza (Seler): latón, FKM, sin aceite de fábrica, 24 V CC con el convertidor PS103 (D-040, revisada el 20/11), 4,5 W (20/11, a pedido de Santiago; la Bürkert 6013 queda como alternativa);
  - el orificio inspiratorio equivalente se fija por medición, con OR3 inicial de 2,85 mm según C y b del catálogo SMC (D-053);
  - las válvulas de mezcla (VX214 de 3 mm) en serie con los oídos quitan como mucho 0,1 % de caudal (D-059);
  - desde el 20/11 (revisión de la fase 8): CV1 y CV2 conectados en el archivo KiCad y verificador `verificar_neumatico.py`; ventana de OR3 de 2,77–2,82 mm con corrección de temperatura (D-053); alivio del circuito ≥ 60 L/min (D-057, reemplazada el mismo día por D-064); uso de las VX214 con O2 como **supuesto**.
- [x] **Lista de materiales neumáticos** (19/11): sección 8 de `fase8_esquema_neumatico.md`, con las mismas columnas que la eléctrica más plazo, compatibilidad con O2 y origen. Las válvulas, el MD3100 y los sensores remiten a 12.2 y 12.3 de `fase8_esquema_electrico.md`.
  - **Resueltos el 20/11** (a pedido de Santiago): el alivio del circuito pasa a la Circle Seal serie 500 en 76 cmH2O ±5 %, sin requisito de caudal (D-064, reemplaza a D-057), con la reacción del firmware ante V_INSP trabada (D-065); el alivio del reservorio pasa a 0,865 bar ±5 % con la Generant VRV limpia para O2 (D-063, dentro de la ventana de D-052). La prueba del termo pasa a 1,6 bar (D-066).
  - **Abiertos:** la hoja Parker 0300-2, que bloquea la descarga automática. La tolerancia de ±10 % de las bobinas frente al bus de 13,8 V quedó resuelta el 20/11: Santiago eligió bobinas de 24 V CC con un convertidor PS103 (Mean Well SD-25A-24, 24 V ± 1 %; D-040 revisada).
- [ ] Lista de materiales con proveedor, precio, plazo, alternativa de los componentes críticos y compatibilidad con O2. **Electrónica:** hecha en la sección 12 de `fase8_esquema_electrico.md`; el 20/11 se agregaron la columna de plazo (**supuesto** por tipo de proveedor), "A cotizar" donde no hay precio y alternativas para los críticos que no tenían (R8-09). Falta unir las tres listas (electrónica, neumática y procesamiento) en el anexo del informe. De esta parte: celda VOX (importada, 5 a 8 semanas; alternativa AOX) y una de repuesto; AD8628 (alternativas OPA333AID, MCP6V01-E/SN o la local); SDP810, MPX5010DP, MPX5100DP; plug y jack de 3,5 mm; cable apantallado; pasivos al 1 %.

---

## 8. Limitaciones de esta parte

- **No se construye.** El circuito se verifica solo en LTspice y, a través de la capa simulada del firmware, en el banco. No hay mediciones en hardware: ni de la celda (pines, sensibilidad, impedancia) ni de la placa.

- **Impedancia de la celda desconocida.** Rcel = 10 kΩ es un supuesto; solo cambia la ganancia en ~1 %, que la calibración absorbe.
- **El término de presión de la celda es instantáneo en el banco.** En una celda real la presión también pasa por la difusión de la membrana.
- **Celda del banco más lenta que la real** (t90 de 12 s contra < 5 s). El filtro digital del firmware se ajusta en el banco; con la celda real la respuesta sería igual o más rápida.
- **Temperatura y Patm.** No se miden: el error residual entra en el presupuesto de 2.3 (±4,9 % en el peor caso lineal, con poco margen respecto del ±5 % de RMVS). Para una construcción real, un BMP280/BME280 en el mismo bus I2C daría Patm y temperatura. No se incluye porque el banco no tiene Patm variable: sería código que no se puede probar.
- **Referencia del ADC.** En modo ingeniería es ideal (5 V exactos); en el hardware real depende de la alimentación por Vin (2.4).
- **Retardo neumático de los tubos** al SDP810 y al MPX5010DP: no está modelado.
- **El offset del operacional no se varía en el Monte Carlo** (modelo encriptado); como máximo son 5 µV.
- **Exactitud del ADC** tomada de la hoja Automotive (3.5).

## 9. Referencias

1. Amphenol SGX Sensortech. *SGX-VOX Oxygen Sensor*, DS-0340.
2. NXP/Freescale. *MPX5010 / MPXV5010G*, hoja de datos.
3. NXP/Freescale. *MPX5100 / MPXV5100*, hoja de datos.
4. Sensirion. *Datasheet SDP8xx – Digital*, v1.1, abril de 2019.
5. Atmel. *ATmega328P Automotive*, Atmel-7810D-AVR-01/15.
6. Analog Devices. *AD8628/AD8629/AD8630* (modelo incluido en LTspice).
7. Manual de diseño del banco de pruebas, RE-MDB-001 v1.1, y código del banco (`banco_lib/sensores.py`, `informe.py`).
8. MHRA. *Rapidly Manufactured Ventilator System (RMVS001)*, v4.0, 10/04/2020.
9. Consigna del Obligatorio 2, Opción A, noviembre de 2026.
