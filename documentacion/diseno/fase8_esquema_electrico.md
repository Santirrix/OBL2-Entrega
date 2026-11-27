# Fase 8 — Esquema eléctrico general

*Borrador del 19/11/2026, carril de diseño y documentación. El esquema se generó el 17/11, Santiago lo editó a mano el 18/11 (legibilidad, sin referencias al registro) y se revisó el 19/11 con valores, ERC, netlist y simulación. El mismo 19/11, a pedido de Santiago, el buzzer de falla pasó a un módulo de 5 V y el parlante a uno de 0,5 W (secciones 7.4 y 7.5). También el 19/11 se completó la lista de materiales con proveedores y enlaces, y se eligieron las válvulas y el regulador E/P (sección 12). El E/P final es el Marsh Bellofram MD3100, y Santiago confirmó D-040 a D-049 (19/11). El 20/11, a pedido de Santiago, las válvulas pasaron a las SMC VX214 de plaza y sus bobinas a 24 V CC, con un convertidor PS103 (Mean Well SD-25A-24) entre F103 y +V_VALV (4.1; D-040 revisada). La hoja de potencia y la de control se editaron a mano, sin regenerar. También el 20/11 se aplicaron las correcciones de la revisión crítica `Diseño/revision_fase8.md`: apagado suave con SW101 como señal (R8-07, sección 7.7, D-060); símbolos de las fuentes y del KY-012 con los pines de sus hojas (R8-13); red GND_RPI, con el hilo del enlace como única unión (R8-14); F104 lento (R8-15); AltSoftSerial obligatorio y buzzer continuo después de un watchdog (R8-05 y R8-06, D-061 y D-062); picos de carga, consumo del divisor de A3, plazos y precios de la lista de materiales (R8-09 a R8-11, R8-16). Las hojas se editaron con scripts que insertan solo lo nuevo, sin regenerar. El 25/11, por una revisión de coherencia entre esquemas y documentos, se tomó 9,5 V como tensión mínima del bus (corte de la batería de 10 ± 0,5 V) en las secciones 4.1, 4.5, 5.2, 5.3 y 12.4, con la simulación del piloto repetida en 9,5 V; se corrigieron la nota de autonomía y la tensión mínima del bus en la hoja de potencia, la del LM358B en la hoja de control y la descripción del símbolo del E/P, y se aclararon los nombres de red de 7.7. El 26/11, a pedido de Santiago, el E/P pasó a la versión estándar del MD3100 (15–24 V CC), alimentada desde +V_VALV en lugar de +13V8, y PS103 se ajusta a 23,5 V (4.1). Se rehicieron el presupuesto de carga, la autonomía, la carga de la fuente y la disipación de Q101 (4.2–4.4, 7.7), y se repitieron las simulaciones del apagado suave con la nueva cota alta de 48,8 W. En el símbolo del E/P, "0-5 V cmd" pasó a "0-10 V cmd".*

**Alcance.** El respirador no se construye. El esquema se verifica con el ERC de KiCad, comparando el netlist contra las conexiones previstas, con cálculos y con LTspice donde hace falta. Nada se compra ni se mide. Los componentes quedan especificados para la lista de materiales.

Lo marcado como **supuesto** no surge de una hoja de datos, de la consigna, del manual del banco ni de RMVS001. Las decisiones nuevas van de D-040 a D-049 en `Diseño/registro_decisiones_ia.md`, en estado **Vigente** (confirmadas por Santiago el 19/11/2026); D-060 a D-062, del 20/11, también están **Vigentes** (confirmadas por Santiago el 20/11/2026). El esquema no cambia ninguna decisión vigente (D-001 a D-039): solo conecta lo que ya estaba decidido (sensores, amplificador, Vin > 6,6 V).

---

## 1. Archivos y cómo se verifica

| Archivo | Qué es |
|---|---|
| `OBL2 - Entrega/informe/esquema_electrico/esquema_electrico.kicad_pro` y `.kicad_sch` | Proyecto de KiCad 9 y hoja raíz (bloques, tabla de pines, notas) |
| `potencia.kicad_sch`, `control.kicad_sch`, `sensores.kicad_sch`, `enlace.kicad_sch` | Las cuatro hojas jerárquicas |
| `respirador.kicad_sym`, `sym-lib-table` | Biblioteca propia: AD8628, MPX5010DP, MPX5100DP, SDP810-500Pa, PSC-100A, SD-25A-5, SD-25A-24, módulo KY-012, solenoide 2/2 NC, regulador E/P y los símbolos de alimentación +13V8, +V_VALV, +5V_RPI y GND_RPI. Pines numerados como en las hojas de datos; desde el 20/11 también los de las SD-25, el CN2 de la PSC-100 y el KY-012 (R8-13) |
| `esquema_electrico.pdf`, `svg/` | Exportación de las 5 hojas (A3) |
| `erc.rpt`, `esquema_electrico.net`, `conexiones_previstas.json` | Informe del ERC, netlist de kicad-cli y la lista de redes que el diseño pretende |
| `Diseño/kicad_scripts/verificar_esquema.py` | Corre el ERC con todas las severidades, exporta el netlist y lo compara red por red con `conexiones_previstas.json`, controla los pines del Arduino y exporta PDF y SVG. Uso: `python verificar_esquema.py [carpeta]` |
| `Diseño/kicad_scripts/agregar_apagado_suave.py`, `corregir_simbolos_y_masas.py`, `agregar_c105.py` | Ediciones del 20/11 (R8-07, R8-13 a R8-15 y C105, el arranque suave de Q101). Insertan los elementos nuevos en los `.kicad_sch` editados a mano y quitan solo lo que reemplazan. Se corrieron una vez y se niegan a correr otra vez: quedan como registro de la edición |
| `Diseño/kicad_scripts/gen_esquema.py`, `lib_respirador.py`, `kicad_lib.py`, `sexpr.py` | Generador de la versión inicial. **Desde el 18/11 la fuente son los `.kicad_sch` editados a mano.** El generador se niega a escribir sobre una carpeta que ya tiene esquema, salvo con `--forzar` |
| `Diseño/simulaciones_esquema/piloto_pwm.cir`, `conversor_nivel.cir`, `apagado_suave_*.cir` y `apagado_suave_comun.lib` (y sus `.log`) | Simulaciones de LTspice de la línea piloto, del conversor de nivel y del encendido y el corte de Q101 (secciones 5.3, 7.3 y 7.7). En lote: `LTspice.exe -b archivo.cir`. Copiadas a `OBL2 - Entrega/ltspice/esquema/` el 23/11 (RF-26), sin los `.raw` |
| `Diseño/datasheets/` | Hojas de datos citadas (sección 14) |

kicad-cli está en `D:\Kicad\bin\kicad-cli.exe` (9.0.7).

---

## 2. Asignación de pines del Arduino Uno

No hay pines repetidos: lo controla `verificar_esquema.py`, que revisa que cada pin esté en una sola red y que ninguna red junte dos pines de E/S.

| Pin | Uso | Tipo | Timer / periférico | Hoja |
|---|---|---|---|---|
| D0 / D1 | UART por hardware → USB → banco | — | USART0 | interno de la placa |
| D2 | Red presente (`din` bit 0, `ALIM_FALLA`) | Entrada digital | INT0 (no hace falta usarla) | control |
| D3 | Válvula piloto, PWM 0–255 | Salida PWM | **Timer2, OC2B, 31,37 kHz** | control |
| D4 | V_O2 (compuerta de Q201) | Salida digital | — | control |
| D5 | V_AIRE (compuerta de Q202) | Salida digital | Timer0 OC0B, **no se usa como PWM** | control |
| D6 | V_INSP (compuerta de Q203) | Salida digital | Timer0 OC0A, **no se usa como PWM** | control |
| D7 | Buzzer de falla del sistema (Q204) | Salida digital | — | control |
| D8 | RX del puerto serie por software (desde la RPi) | Entrada | PCINT0 / ICP1 (AltSoftSerial) | enlace |
| D9 | TX del puerto serie por software (hacia la RPi) | Salida | Timer1 OC1A (AltSoftSerial) | enlace |
| D10 | Libre, reservado | — | Timer1 OC1B: AltSoftSerial lo inhabilita | — |
| D11 | SW101 encendido (red APAG_SENS): bajo = encendido, alto = pedido de apagado (7.7) | Entrada digital | Timer2 OC2A, **no se usa como PWM** | control |
| D12 | +V_VALV presente (divisor 100k/22k, red VALV_OK); alto = 24 V presentes | Entrada digital | — | control |
| D13 | Retención de la alimentación (red APAG_RET → Q102): alto = mantener encendido (7.7). También maneja el LED de la placa | Salida digital | — | control |
| A0 | Celda de O2 amplificada (RC 10 kΩ / 4,7 µF) | Analógica | ADC0 | sensores |
| A1 | Paw, MPX5010DP (RC 1 kΩ / 100 nF) | Analógica | ADC1 | sensores |
| A2 | Reservorio, MPX5100DP (RC 10 kΩ / 1 µF) | Analógica | ADC2 | sensores |
| A3 | Tensión de batería (divisor 100k/33k) | Analógica | ADC3 | control |
| A4 / A5 | SDA / SCL del SDP810 | I2C | TWI | sensores |
| VIN | +9 V del L7809 | Alimentación | — | potencia |
| 5V | +5 V para sensores, amplificador y pull-ups | Salida del regulador del Uno | — | todas |

**Timers.**
- **Timer0** queda con su configuración de fábrica, porque lo usa `millis()`.
- **Timer1** queda libre para AltSoftSerial, que usa D8 y D9 fijos e inhabilita D10. **Se usa AltSoftSerial** (D-061, R8-05). *Revisado el 27/11: el firmware usa una UART temporizada propia con los mismos pines y el Timer1 (bit de arranque por PCINT0), a 19200 baudios; ver D-061.* SoftwareSerial también funcionaría en esos pines, pero no es equivalente. Deshabilita las interrupciones mientras transmite cada byte, y al recibir ocupa la interrupción durante el byte entero: ~1 ms a 9600 baudios. En ese lapso llegan del banco, a 250 000 baudios, hasta 25 bytes, y la USART guarda solo 2 más el registro de desplazamiento: se perderían bytes de las tramas `S`. Solo se podría usar si se demuestra en el banco, con tráfico continuo hacia la RPi, que no se pierden. Esto sale de la implementación de las bibliotecas, no de una hoja de datos: lo confirma el carril de firmware.
- **Timer2** se dedica al PWM del piloto. Por eso el buzzer del control es activo: con `tone()` se perdería el timer2.

El Uno R3 repite SDA/SCL en el conector de 10 pines (pines 31/32 del símbolo). En el esquema esos pines quedan marcados sin conexión.

**Estado seguro con el Uno en reset, o con el watchdog disparado.** Durante el reset los pines quedan en alta impedancia y cada salida tiene una resistencia que define su estado:

| Salida | Resistencia | Estado durante el reset |
|---|---|---|
| D4–D6 | 100 kΩ a GNDPWR | Válvulas cerradas |
| D3 | 100 kΩ a GND | Orden del piloto en 0: espiración libre, sin PEEP |
| D7 | 10 kΩ a +5 V | El buzzer de falla suena |
| D13 | 1 MΩ y 1 µF a GND (R104, C104) | La retención de la alimentación se sostiene entre 1,2 y 1,8 s y después se suelta. Con SW101 cerrado, el equipo sigue encendido igual (7.7) |

---

## 3. Bloques del esquema

### 3.1 Potencia y respaldo (hoja 2)

```
230 V CA ─ J101 (IEC C14) ─ F101 T2A ─┐
                                      PS101 PSC-100A-C (13,8 V, UPS) ─ CN2 +V ─ Q101 ── bus +13V8 ─┬─ C101 2200 µF
                                        │  CN2 Bat+ ─ F102 7,5 A ─ BT101 12 V 9 Ah (Bat− solo a BT101)  ├─ F103 3,15 A T ─ PS103 SD-25A-24 → +V_VALV 23,5 V (válvulas y regulador E/P)
                                        │  CN3-1/2 AC OK (contacto seco) → D2                            ├─ F104 4 A T ─ PS102 SD-25A-5 → 5,1 V aislados → USB-C de la RPi
                                        └─ CN2 −V ─ GNDPWR ─ NT101 (punto estrella) ─ GND               ├─ U101 L7809 → +9 V → VIN del Uno
                                                                                                         └─ LM358B
Q101 (IRF4905) conduce con SW101 cerrado o con la retención de D13 (Q102): apagado suave, 7.7. C105 (2,2 µF) entre su compuerta y su drenador: arranque suave
```

- **Conmutación red/batería sin corte.** La PSC-100A tiene función UPS. La batería queda conectada al cargador interno (CH2) y, cuando falla la red, alimenta la salida sin intervención externa (hoja PSC-100, "UPS function"). No hay relé ni diodos externos en el camino.
- **Corte por batería baja:** lo hace la fuente, a 10 ± 0,5 V, y protege la batería de la descarga profunda.
- **Bat− y −V no se unen.** La hoja lo prohíbe (nota 3 de CN2): Bat− va solo a la batería.
- **SW101 no corta el bus: es una señal** (apagado suave, 7.7; D-060). El bus lo corta Q101 (IRF4905, MOSFET P del lado alto), que conduce mientras SW101 está cerrado o mientras el Arduino lo retiene por D13. Si se abre SW101 en plena ventilación, el equipo no se apaga: el control sigue ventilando, hace sonar el buzzer de falla y avisa a la RPi (RMVS Mon. 1b). Q101 está después de la fuente: con el equipo apagado, la batería se sigue cargando.
- **Masas.** GND (señal) y GNDPWR (potencia) se unen en un solo punto, NT101, en el borne −V. Cada válvula vuelve por su propio cable a su MOSFET. La RPi se alimenta con un convertidor aislado (SD-25A-5, 1500 V CA): la única unión de masa entre la RPi y el Arduino es el hilo GND del cable del enlace. En el esquema, el lado de la RPi tiene su propia red, **GND_RPI** (−Vo de PS102 y J102:2 del USB-C, los GND de J402, R406 y la fuente de Q403), que se une a GND solo por **NT401**, el símbolo de ese hilo (R8-14). Así no hay lazo de masa, y el netlist lo muestra. Los bornes FG de PS102 y PS103 van a PE, la tierra del gabinete, como el de PS101. PS103 (SD-25A-24) también es aislado, pero su −Vo va a GNDPWR: las bobinas vuelven por sus MOSFET, como antes.

### 3.2 Control y actuadores (hoja 3)

- **Válvulas on/off V_O2, V_AIRE y V_INSP** (Q201–Q203):
  - IRLZ44N con 330 Ω de compuerta y 100 kΩ a GNDPWR;
  - diodo de rueda libre UF4007 en paralelo con cada bobina;
  - las bobinas, de 24 V CC, se alimentan de +V_VALV: 23,5 V regulados por PS103 (SD-25A-24), detrás de F103 (4.1).
- **Válvula piloto.** D3 entra a un filtro RC de 2 polos (10 kΩ/100 nF y 100 kΩ/10 nF), sigue un no inversor LM358B de G = 1,50 y 100 Ω en serie hasta la entrada 0–10 V del regulador electrónico de presión (E/P). Un pull-down de 100 kΩ en el pin lleva la orden a 0 en el reset. La unidad B del LM358B queda como seguidor con la entrada a GND. El E/P se alimenta de +V_VALV desde el 26/11 (4.1), y el LM358B sigue en +13V8.
- **Buzzer de falla del sistema:**
  - módulo buzzer activo KY-012 de 5 V, con símbolo propio de tres pines (S, + y −; R8-13): S y + del módulo a +5V, − del módulo al drenador de un BSS138 cuya fuente va a GND;
  - 330 Ω de compuerta y 10 kΩ de pull-up a +5 V, para que suene mientras el pin esté en alta impedancia;
  - 1N4148 en paralelo con el módulo.
- **Red presente:**
  - contacto seco AC OK de la fuente (CN3-1/2), con 1 kΩ de pull-up a +5 V;
  - 10 kΩ en serie y 100 nF a GND, en D2.
  - Contacto cerrado (D2 en bajo) = red presente. Contacto abierto o cable cortado = falla, que es el estado seguro.
- **SW101 en D11 y retención en D13** (7.7): el polo B de SW101 (hoja 2) llega por la red APAG_SENS con el mismo acondicionamiento que AC OK: R2191 de 1 kΩ a +5 V, R2192 de 10 kΩ en serie y C207 de 100 nF. D13 sale por la red APAG_RET hacia Q102 (hoja 2).
- **Batería en A3:** divisor 100 kΩ / 33 kΩ al 1 %, con 100 nF.
- **Riel de 24 V presente en D12:** divisor 100 kΩ / 22 kΩ desde +V_VALV, con 100 nF (7.6).

### 3.3 Sensores y acondicionamiento (hoja 4)

El esquema solo conecta lo decidido en `fase8_diseno.md` (secciones 2 a 4); no lo rediseña.
- **Celda de O2:**
  - jack de 3,5 mm (punta = cátodo, manga = ánodo/GND) y Rpd de 1 MΩ;
  - 10 kΩ + 100 nF de entrada, AD8628 no inversor con 63,4 kΩ / 1 kΩ (G = 64,4) y Cf de 22 nF. Pines del símbolo verificados con la hoja de ADI (figura 2, SOIC-8: 2 −IN, 3 +IN, 4 V−, 6 OUT, 7 V+; 1, 5 y 8 NC);
  - 470 Ω de salida y alimentación con 100 Ω + 10 µF + 100 nF.
  - Cable apantallado de 3 conductores (J302 → J303), con la malla a GND solo del lado del Arduino. En A0, 10 kΩ / 4,7 µF.
- **MPX5010DP (A1) y MPX5100DP (A2):**
  - ferrita y 1 µF + 10 nF en Vs, alimentación ratiométrica desde el +5 V del Uno;
  - 470 pF en la salida;
  - RC de 1 kΩ / 100 nF (A1) y de 10 kΩ / 1 µF (A2).
  - Pines 4–6: conexiones internas del sensor, sin conectar.
- **SDP810-500Pa** por I2C (A4/A5) a 5 V, con pull-ups de 4,7 kΩ y 100 nF de desacople junto al sensor.

### 3.4 Enlace y Raspberry Pi (hoja 5)

- **Puerto serie por software en D8 (RX) y D9 (TX)**, los pines fijos de AltSoftSerial, que es la biblioteca prevista (D-061; desde el 27/11, una UART temporizada propia del firmware en los mismos pines, a 19200 baudios; por qué no SoftwareSerial, en la sección 2). La velocidad la define el protocolo (fase 6, carril de procesamiento), no el esquema.
- **Conversor de nivel bidireccional** con dos BSS138: compuerta a 3V3 de la RPi, fuente del lado de 3,3 V, drenador del lado de 5 V, y pull-ups de 4,7 kΩ en cada lado. El cable de 4 hilos lleva 3V3, TXD, RXD y GND.
- **Alarma clínica:** GPIO18 (PWM0) → 470 Ω → AO3400A, con 100 kΩ a GND. Parlante de 40 mm, 8 Ω 0,5 W, con 27 Ω 1 W en serie y 1N5819 en paralelo, alimentado del 5 V de la RPi y con la masa en GND_RPI.

---

## 4. Alimentación: fuente, batería y autonomía

### 4.1 Tensión del sistema (D-040)

El sistema es de 12 V nominales:

| Condición | Tensión del bus |
|---|---|
| Con red | 13,8 V |
| Con batería | 9,5 a 13 V (corte de la fuente a 10 ± 0,5 V: 9,5 V en el peor caso) |

**Las solenoides son de 24 V CC** (cambio del 20/11, a pedido de Santiago). Con bobinas de 12 V, el bus de 13,8 V las ponía en +15 %, por encima del ±10 % que dan SMC (catálogo VX21/22/23, pág. 3) y Bürkert (DS6013). Ahora un convertidor aislado, **PS103 (Mean Well SD-25A-24)**, toma el bus detrás de F103 y entrega +V_VALV regulado. Datos de la hoja SD-25:

| Parámetro | SD-25A-24 | Lo que pide el diseño |
|---|---|---|
| Entrada | 9,2–18 V CC | Bus de 9,5 a 13,8 V (corte de la batería en 10 ± 0,5 V) |
| Salida | 24 V ± 1 % (ajuste 23–30 V), 1,1 A, 26,4 W | Ajustada a 23,5 V. Tres bobinas de 24 V y 4,5 W (0,18 A cada una con 23,5 V) y el E/P (0,25 A como máximo): 0,80 A, el 73 % |
| Eficiencia | 75 % típica | — |
| Arranque | 2,5 s a plena carga | Mientras arranca, las válvulas quedan cerradas y el E/P sin energía, con el piloto venteado: es el estado seguro |
| Protecciones | Cortocircuito y sobrecarga (105–150 %) en modo hipo; sobretensión en 31,5–37,5 V | — |
| Temperatura | −10 a +60 °C. La SD-25A da el 100 % hasta 40 °C y baja al 70 % a 60 °C montada vertical; horizontal, 5 °C menos (curva de reducción de la hoja). Solo convección natural: la serie no tiene versión con ventilador | 73 % de carga: alcanza hasta ~58 °C vertical y ~53 °C horizontal, por encima de los 40 °C de ambiente que toma el diseño |
| Aislación | 1500 V CA entrada–salida | No se usa: −Vo va a GNDPWR, y las bobinas vuelven por sus MOSFET |

La tensión de las bobinas ya no depende de la batería: 23,5 V ± 1 %, dentro del ±10 % de la bobina. Desaparece el supuesto de que la bobina admita 13,8 V. El resto del sistema sigue en 12 V (D-040).

**El E/P también va en +V_VALV** (26/11, a pedido de Santiago). El MD3100 estándar se alimenta con 15–24 V CC (hoja MD3100). Hasta el 25/11 se pedía con la opción de 12 V CC (código 14) y se alimentaba de +13V8. Así quedaba un **supuesto** sin cubrir: que esa opción admitiera 13,8 V continuos y siguiera andando con 9,5 V al final de la batería. En +V_VALV recibe la misma tensión con red y con batería, y se pide la versión estándar.
- **Por qué 23,5 V.** Con el ajuste de fábrica, PS103 puede dar hasta 24,24 V (24 V + 1 %), un 1 % por encima de los 24 V del MD3100. Con el preset en 23,5 V queda entre 23,27 y 23,74 V: dentro de los 15–24 V del E/P y del ±10 % de las bobinas (21,6–26,4 V). El ajuste va dentro del rango de la hoja (23–30 V) y se hace con el preset de PS103 antes de conectar las cargas.
- **Lo que cuesta.** El consumo del E/P pasa por PS103: hasta 0,25 A × 23,5 V / 0,75 = 7,8 W del bus, contra 3,45 W directos (4.2). La autonomía media baja de 104 a 88 min con la batería degradada (4.3). PS103 pasa del 51 al 73 % de carga: alcanza con 40 °C de ambiente, pero ya no tiene margen hasta 60 °C. Si hiciera falta, la SD-50A-24 de la misma serie (50 W) lo recupera; hay que confirmarlo con su hoja.
- **Modo de falla.** El E/P pasa a depender de PS103 y de F103, que ya eran un punto único de falla de las tres válvulas (sección 11). Si PS103 falla, las válvulas cierran y el E/P, en la versión de falla hacia abajo, ventea el piloto: es el mismo estado que con el Uno en reset. D12 lo detecta (7.6).

### 4.2 Presupuesto de carga

| Carga | Potencia del bus | De dónde sale |
|---|---|---|
| RPi 4 + pantalla táctil | 10 W a 5 V / 0,71 = **14,1 W** (pico 15 W / 0,71 = 21,1 W) | Consumo: **supuesto**. Eficiencia del SD-25A-5: hoja Mean Well |
| Válvulas on/off | **8,8 W** (cota; estimación 5,1 W) | Bobinas de 24 V y 4,5 W (catálogo SMC, pág. 3) detrás de PS103 con 75 % de eficiencia (hoja SD-25): (0,5 + 0,35) × 4,5 / 0,75 = 5,1 W. Se mantiene la cota anterior de 8,8 W (bobinas de 12 V y 10 W supuestas), que cubre la eficiencia a carga parcial y el consumo en vacío del convertidor, que la hoja no da (**supuesto**). Ciclo de trabajo: mezclador 0,5 (O2 + aire; **supuesto**) y V_INSP 0,35 (I:E 1:2 más margen) |
| Regulador E/P | **≤ 8 W** | MD3100 en +V_VALV desde el 26/11: 250 mA como máximo (hoja) × 23,5 V / 0,75 (PS103) = 7,8 W; 80 mA en reposo (2,5 W). Antes, directo del bus: 3,45 W |
| Arduino, sensores y amplificador (por el L7809) | 0,1 A × 12,2 V = **1,2 W** | Sección 4.5 |
| Buzzer de falla y parlante | **0,5 W** | Intermitentes. Buzzer: 25 mA de +5 V, unos 0,35 W del bus por la cadena lineal. Parlante: 82 mW medios |
| **Total medio** | **32,6 W** (28,6 W hasta el 25/11) | |

Q101, el MOSFET del apagado suave (7.7), agrega 0,18 W con la carga media (2,4 A, con 20 mΩ × 1,6 en caliente), y su divisor de compuerta, 2 mW. Es el 0,6 % del total: no se suma.

### 4.3 Batería y autonomía (D-042)

**Elección de la batería.**
- Química: plomo-ácido sellada VRLA-AGM de 12 V, 9 Ah: Ritar RT1290 o equivalente.
- Es la química que carga la PSC-100A. No necesita gestión de celdas y tolera la carga a flote permanente.
- Corriente máxima de carga de la RT1290: 2,7 A, mayor o igual que los 2,5 A de CH2 de la fuente (hoja RT1290).
- Se descartó una de 7 Ah (Yuasa NP7-12): admite como máximo 1,75 A de carga, menos de lo que entrega el cargador.

**Cálculo.** Se usa la tabla de descarga a potencia constante de la RT1290, a 25 °C, hasta 11,1 V por bloque. Es conservador: la fuente corta recién en 10 ± 0,5 V.

| Tiempo | 30 min | 1 h | 2 h | 3 h | 4 h |
|---|---|---|---|---|---|
| Potencia (W) | 96,4 | 65,13 | 37,51 | 26,43 | 21,09 |

La tabla se interpola en log-log. La batería degradada se modela como una nueva que entrega P / (0,8 × 0,85):
- 0,8 por el fin de vida, cuando queda el 80 % de la capacidad;
- 0,85 por temperatura baja (**supuesto**).

| Carga | Batería nueva | Degradada (× 0,8 × 0,85) | RMVS Elec. 2c |
|---|---|---|---|
| Media: 32,6 W | 2,4 h | **1,5 h (88 min)** | ≥ 20 min ✔ |
| Pico: 42,8 W (RPi en pico 21,1 W, 2 válvulas abiertas 12 W, E/P 8 W, resto 1,7 W) | 1,7 h | 63 min | ✔ |
| Cota alta: 48,8 W (las 3 válvulas abiertas siempre, RPi en pico) | 1,4 h | **51 min** | ✔ |

Aun con todo encendido de forma continua y la batería al final de su vida, la autonomía supera los 20 min exigidos.

Los picos se rehicieron el 20/11 con las cargas de 4.2 (R8-11). Con las bobinas de 24 V detrás de PS103, dos válvulas abiertas toman 2 × 4,5 / 0,75 = 12 W del bus, y las tres, 18 W. Antes la tabla decía 53,2 y 59,4 W (43 y 36 min degradada), cifras que no salían de las cargas de 4.2. El 26/11 se rehízo otra vez, con el E/P en +V_VALV (4 W → 8 W). Hasta entonces daba 28,6 / 38,8 / 44,8 W y 104 / 71 / 59 min con la batería degradada. Con la alternativa Bürkert (bobinas de 8 W, 12.3), las tres darían 32 W del bus y la cota alta, 62,8 W: unos 32 min con la batería degradada, todavía más de 20.

### 4.4 Fuente (D-042)

Se eligió la **Mean Well PSC-100A-C**, 13,8 V con función UPS. Sus valores, de la hoja PSC-100:

| Parámetro | Valor |
|---|---|
| CH1 | 4,75 A nominales (rango 0–7 A) |
| CH2 (cargador) | 2,5 A |
| Potencia total | 100 W |
| Corte por batería | 10 ± 0,5 V |
| AC OK y Battery Low | Contactos de relé de 30 V / 1 A |

**Carga.** El pico con red es de 42,8 W, unos 3,1 A (48,8 W y 3,5 A con las tres válvulas abiertas). Sumado a los 2,5 A del cargador da 5,6 A (6,0 A), menos que los 7,25 A de los 100 W.

**Descartadas:**
- PSC-60A: 2,8 A + 1,5 A = 4,3 A en total, que no alcanzan para el pico (3,1 A con dos válvulas y 3,5 A con tres, más el cargador);
- ADD-55: necesita ventilación forzada.

**La fuente es un punto único de falla** (sección 11).

### 4.5 Regulador previo del Arduino (D-043)

El Uno se alimenta por **VIN con +9 V de un L7809CV**. Hay dos razones:
- con VIN por encima de 6,6 V, el comparador LMV358 del Uno desconecta el USB (D-035);
- se baja la disipación del regulador del Uno.

**Disipación.** Con ~90 mA de consumo (Uno ~50 mA + sensores ~25 mA + pull-ups ~10 mA):
- el SPX1117 del Uno disiparía (13,8 − 5) × 0,09 = 0,79 W con 13,8 V directos, y (9 − 5) × 0,09 = 0,36 W detrás del L7809;
- el L7809 disipa (13,8 − 9) × 0,09 = 0,43 W. En TO-220 al aire son unos 20 °C de aumento, sin disipador.
- mientras suena el buzzer de falla se suman 25 mA: 0,46 W en el SPX1117 y 0,55 W en el L7809, todavía sin disipador.

**Con batería.** El 78xx tiene ~2 V de caída: con el bus en 9,5 V, el corte más bajo de la batería, da ~7,5 V. Eso sigue por encima de 6,6 V y del mínimo del SPX1117 (5 V + 1,1 V).

**Datos del L7809C** (hoja ST L78, tabla 14):
- salida de 8,64 a 9,36 V a 25 °C, y de 8,55 a 9,45 V en todo el rango de carga y temperatura;
- caída de 2 V típica a 1 A;
- corriente de reposo de hasta 8 mA.

El MC7809C de onsemi (hoja MC7800: 8,65–9,35 V, caída de 2 V) es un reemplazo directo, con el mismo TO-220 y orden de patas IN-GND-OUT.

Capacitores: 330 nF a la entrada y 100 nF a la salida.

---

## 5. Etapas de potencia y línea piloto

### 5.1 Válvulas on/off: MOSFET (D-041)

La bobina de 24 V CC y 4,5 W (catálogo SMC VX21/22/23, pág. 3) equivale a 128 Ω y toma 0,18 A con los 23,5 V de PS103 (0,19 A con 24 V). Valores del IRLZ44N, de la hoja de Infineon:

| Parámetro | Valor |
|---|---|
| Rds(on) | ≤ 0,025 Ω con Vgs = 5 V; ≤ 0,035 Ω con Vgs = 4,0 V (especificado a 21–25 A, muy por encima de 0,18 A) |
| Vgs(th) | 1–2 V |
| Qg | 48 nC |
| Vds máx. | 55 V |
| RθJA | 62 °C/W |

- **Tensión de compuerta.** El pin entrega VOH ≥ 4,1 V aun con 20 mA (hoja ATmega328P Automotive). En régimen, la compuerta solo toma los 50 µA del pull-down, así que Vgs ≈ 4,9 V. Rds(on) está especificado con 4,0 V, por debajo de lo que llega a la compuerta.
- **Disipación.** 0,18² × 0,035 × 1,6 (Rds en caliente, figura 4 de la hoja) = **2 mW**. No lleva disipador.
- **Conmutación.** Con 330 Ω la corriente de pico es 4,95 / 330 = 15 mA, menos de 20 mA. La compuerta se carga en unos 48 nC × 330 Ω / 2 V ≈ 8 µs, despreciable frente al tick de 10 ms.
- **Rueda libre.** UF4007, con VF ≤ 1,7 V a 1 A y trr de 75 ns. Vds máx. = 23,7 + 1,7 = 25,4 V (23,5 V + 1 % de PS103), contra 55 V del MOSFET.
- **Pull-down de 100 kΩ a GNDPWR:** la válvula queda cerrada mientras el pin está en alta impedancia (reset, cargador de arranque).

### 5.2 Válvula piloto: por qué un regulador E/P y 31,37 kHz (D-044)

**El actuador.** El piloto es un **regulador electrónico de presión proporcional con lazo interno**. Es un **Marsh Bellofram MD3100** (12.3), con entrada de 0–10 V sobre 10 kΩ, pedido con un rango de 0–40 inH2O (0–101,6 cmH2O). La orden 0–255 corresponde a 0–75 cmH2O.

Se descartó un solenoide proporcional pelado. Necesita un control de corriente propio, y su salida cambia con la tensión de batería y con la temperatura de la bobina. El E/P cierra el lazo de presión internamente.

**Frecuencia del PWM.** Con el timer2 en fase correcta y prescaler 1, la frecuencia es 16 MHz / 510 = 31,37 kHz. Con los 490 Hz de fábrica, el mismo filtro deja 548 mV pp de rizado (simulado), unos 5,5 cmH2O. Para bajar ese rizado a 1 cuenta harían falta polos de ~9 ms, con un asentamiento de ~74 ms: más que varios ticks.

**El amplificador.** Se eligió el LM358B, no el LM358 clásico:

| | LM358B | LM358 clásico |
|---|---|---|
| Salida desde el riel positivo | ≤ 1,61 V (aun con 5 mA) | hasta 3 V (RL ≥ 10 kΩ) |
| Ib | ≤ 35 nA | ≤ 250 nA (500 nA de 0 a 70 °C) |
| Vos | ≤ 4 mV | ≤ 7 mV |

Fuente: hoja TI LM358/LM358B.

- **Margen alto.** Con el bus en 9,5 V (el corte más bajo de la batería), el LM358B da hasta 7,9 V y alcanza los 7,5 V que piden 75 cmH2O. El clásico garantiza solo 6,5 V, unos 66 cmH2O.
- **Offset.** Peor caso del LM358B: (35 nA × 110 kΩ + 4 mV) × 1,5 ≈ 12 mV → 0,12 cmH2O. Con el clásico serían ~52 mV → 0,5 cmH2O.
- **Ganancia.** 1 + 4,99 kΩ / 10 kΩ = 1,499 → 255 da 5 V × 1,499 = 7,5 V, que son 76 cmH2O con 0–10 V = 0–101,6 cmH2O. Los 7,35 V reales (5.3) dan 74,7 cmH2O.
- **Alimentación** desde +13V8. La entrada (≤ 5 V) queda dentro del rango de modo común (V+ − 1,5 V).

**Errores de ganancia** (los absorbe una calibración de 2 puntos del piloto; sección 10):
- VOH del pin y +5 V del Uno, del orden del 1 %;
- divisor de 100 Ω con la entrada del E/P, −1 % con 10 kΩ (hoja del MD3100);
- resistencias al 1 %.

### 5.3 Simulación de la línea piloto

Archivo: `Diseño/simulaciones_esquema/piloto_pwm.cir`, en LTspice 26.0.1.

**Montaje:**
- PWM de fase correcta exacto: un comparador contra un triángulo;
- pin de 0 / 4,95 V con 25 Ω de salida;
- los valores del esquema;
- entrada del E/P de 10 kΩ;
- LT1013 en lugar del LM358B (no hay modelo del LM358B), con la misma topología.

Orden: 0 → 51 → 255 → 17. Se barren las dos frecuencias y la alimentación: 13,8 V, 10 V y 9,5 V (el corte de la batería, nominal y con su tolerancia; 9,5 V se agregó el 25/11).

| Medición | 31,37 kHz | 490 Hz |
|---|---|---|
| Rizado pp con la orden en 51 (15 cmH2O) | **0,16 mV** | 548 mV |
| Rizado pp con 17 (5 cmH2O) | 0,10 mV | 207 mV |
| Asentamiento a ±1 cuenta (29 mV) | **6,4 / 8,3 / 8,6 ms** (subidas 0→51 y 51→255; bajada 255→17) | — |
| Salida con 255 (bus 13,8 V / 10 V / 9,5 V) | 7,347 V en los tres | igual |
| Salida con 0 | 39 mV (modelo LT1013) | igual |

El asentamiento es menor que un tick y medio, y la orden llega al máximo también con la batería al final. La salida con 255 es 7,35 V y no 7,50 V por el VOH de 4,95 V y el divisor de 100 Ω con 10 kΩ. Es un error de ganancia que corrige la calibración.

---

## 6. Corrientes de los GPIO

El límite es 20 mA por pin, tomado como régimen seguro (el máximo absoluto del ATmega328P es 40 mA).

| Pin | Corriente | Cuenta |
|---|---|---|
| D2 | ~0 en régimen. Falla con el cable tocando 13,8 V: 0,83 mA al diodo del pin | (13,8 − 5,5) / 10 kΩ |
| D3 | 0,5 mA de pico; 50 µA en régimen | 5 V / 10 kΩ y 5 V / 100 kΩ |
| D4, D5, D6 | **15 mA de pico** (carga de la compuerta del IRLZ44N, ~µs); 50 µA en régimen | 4,95 V / 330 Ω y 5 V / 100 kΩ |
| D7 | 15 mA de pico (compuerta del BSS138, ns); 0,5 mA en bajo, al hundir el pull-up | 4,95 V / 330 Ω y 5 V / 10 kΩ |
| D8 | Entrada (~1 µA) | — |
| D9 | 1,77 mA en bajo | 5 V / 4,7 kΩ + 3,3 V / 4,7 kΩ por el canal del BSS138 |
| D11 | Entrada (~1 µA). Por el contacto de SW101 pasan ~5 mA del pull-up de 1 kΩ, que lo limpian; no pasan por el pin | 5 V / 1 kΩ |
| D13 | 5 mA de pico al cargar C104 por R103; 5 µA en régimen (R104) | 5 V / 1 kΩ y 5 V / 1 MΩ |
| A0–A2 | Entradas analógicas | — |
| A3 | Entrada. Con R2172 abierta: 0,09 mA al diodo del pin | (14,4 − 5,5) / 100 kΩ |
| A4, A5 | 1,06 mA en bajo | 5 V / 4,7 kΩ (I2C admite 3 mA) |

**Raspberry Pi** (límite: VOL 0,4 V con 2 mA en la hoja de la Pi 4, tabla 3; fuerza de 8 mA por defecto):

| Pin | Corriente |
|---|---|
| GPIO14 (TXD) | 1,74 mA en bajo (simulado, sección 7.3) |
| GPIO15 (RXD) | Entrada |
| GPIO18 | 3,3 V / 470 Ω = 7 mA de pico al cargar los 630 pF de la AO3400A (τ = 0,3 µs); 33 µA en régimen |

Todas las corrientes están por debajo de 20 mA por pin y lejos de los límites totales de la hoja ATmega328P Automotive (notas 3 y 4 de las características de CC): la suma de IOL por grupo de pines no debe superar 100 mA, la de IOH, 150 mA, y por los pines VCC y GND pueden circular como mucho 200 mA. La nota de "±30 mA por puerto" de los máximos absolutos es el límite de la corriente de **inyección** (la que entra por los diodos de protección), no el de salida. La revisión la había leído como límite de salida (R8-18, retirado el 20/11). La inyección de peor caso de este esquema es la de D2: 0,83 mA (7.1).

---

## 7. Entradas, divisores y enlace

### 7.1 Red presente en D2 (D-045)

**Señal.** Se usa el **contacto seco AC OK de la PSC-100A**. Según la hoja, "ON: AC OK; OFF: AC Fail".
- **Aislación.** El relé ya aísla de la red: no hace falta optoacoplador.
- **Pull-up de 1 kΩ a +5 V:** con el contacto cerrado pasan ~5 mA. Esa corriente limpia el contacto. La carga mínima del relé es un **supuesto**: la hoja no la da.
- **10 kΩ en serie y 100 nF:** filtro de 1 ms. Además, si el cable tocara 13,8 V, la corriente al diodo de protección del pin quedaría en 0,83 mA.
- **Lógica.** Contacto cerrado = D2 en bajo = red presente. Abierto o cable cortado = D2 en alto = falla, que es el estado seguro. El firmware invierte el nivel: `din` bit 0 = !digitalRead(2).
- **Rebote por sobrecarga.** La hoja dice que el relé AC OK "entra en modo hiccup" cuando actúa la protección de sobrecarga. El firmware tiene que filtrar la entrada antes de dar `ALIM_FALLA` (sección 10).

### 7.2 Batería en A3 (D-045)

Divisor 100 kΩ / 33 kΩ al 1 % con 100 nF:

| Magnitud | Valor |
|---|---|
| Relación | 133 / 33 = 4,03 |
| Resolución | 19,7 mV por cuenta |
| Fondo de escala | 20,1 V |
| 13,8 V (flote) | 701 cuentas |
| 10 V | 508 cuentas |

- **Impedancia de fuente.** 100 kΩ ∥ 33 kΩ = 24,8 kΩ, por encima de los 10 kΩ que pide el ADC. El capacitor de 100 nF (τ = 2,5 ms) carga el capacitor de muestreo sin error.
- **Error.** Peor caso ±3 % (resistencias y la referencia de 5 V): ±0,4 V a 12 V. Alcanza para distinguir 13,8 V (flote, con red) de la descarga, y para avisar cerca de los 11 V del "Battery Low" de la fuente.
- **Consumo.** El divisor está conectado directo a la batería, también con el equipo apagado, y toma 13,8 V / 133 kΩ = 0,10 mA: 75 mAh por mes, el **0,8 % de 9 Ah**, menos que la autodescarga (< 3 % por mes, hoja RT1290). Hasta el 20/11 decía 0,1 % (R8-10).

### 7.3 Conversor de nivel con la RPi (D-048)

**Por qué hace falta.** El ATmega pide VIH ≥ 0,6 VCC = 3,0 V. La RPi garantiza VOH ≥ 2,9 V con 2 mA (hoja de la Pi 4, tabla 3). Sin conversor, el 1 lógico no está garantizado. En el otro sentido, los 5 V del Uno superan el máximo de los pines de la RPi.

**Revisión de la propuesta BSS138:**
- Vgs(th) de 0,8 a 1,5 V: conduce bien con la compuerta a 3,3 V;
- Rds(on) ≤ 6 Ω con 4,5 V;
- Ciss de 27 pF (hoja onsemi);
- es bidireccional y sirve igual para los dos canales;
- con la RPi apagada, el lado del Uno queda en 1 por su pull-up (reposo de la UART) y nada alimenta a la RPi por sus pines.

**Simulación.** Archivo `Diseño/simulaciones_esquema/conversor_nivel.cir`. Modelo VDMOS armado con la hoja, en el peor caso Vgs(th) = 1,5 V, más 100 pF de cable por hilo (**supuesto**, ~1 m) del lado de 3,3 V:

| Medición | Canal 1: D9 → GPIO15 | Canal 2: GPIO14 → D8 |
|---|---|---|
| Nivel bajo en el receptor | 46 mV | 74 mV |
| Retardo hasta el umbral del receptor (RPi 2,0 V / Uno 3,0 V) | 0,13 µs | 0,04 µs |
| Subida 10–90 % | 0,98 µs | 0,19 µs |
| Bajada 90–10 % | 11 ns | 9 ns |
| Corriente que hunde el GPIO14 | — | 1,74 mA (< 2 mA) |

**Lectura.** El canal 1 es el lento, porque el cable del lado de 3,3 V solo lo sube R401. Aun así, el receptor pasa su umbral en 0,13 µs. A la velocidad de cualquier puerto serie por software del Uno (≥ 17 µs por bit), 1 µs de subida es despreciable.

### 7.4 Alarma clínica (D-049)

**Por qué parlante y no buzzer.** IEC 60601-1-8 pide pulsos con frecuencia fundamental entre 150 y 1000 Hz y al menos 4 armónicos (**supuesto**: la norma no está en la carpeta; se confirma con IEC 60601-1-8 antes de fijar los patrones). Un buzzer activo tiene una frecuencia fija de 2–4 kHz y no puede dar esos patrones. Por eso: PWM por hardware de la RPi (GPIO18), llave AO3400A y parlante.

**AO3400A** (hoja AOS):

| Parámetro | Valor |
|---|---|
| Vgs(th) | 0,65 / 1,05 / 1,45 V |
| Rds(on) con Vgs = 2,5 V | < 48 mΩ |
| Vgs máx. | ±12 V |
| Ciss | 630 pF |

Con 3,3 V en la compuerta conduce plenamente.

**Parlante:** 40 mm, 8 Ω 0,5 W (electronica.uy, código A3246). La página solo da el diámetro, la impedancia y la potencia; la sensibilidad no figura.

**Corriente y potencia.**
- Corriente de pico: 5 V / (8 + 27) Ω = 143 mA.
- Con onda cuadrada al 50 %: 82 mW en el parlante y 0,28 W en R407.
- **R407 es de 1 W:** si GPIO18 quedara en alto, disiparía 0,143² × 27 = 0,55 W. Una de 0,5 W no alcanza.
- Con GPIO18 trabado en alto, el parlante recibe 0,143² × 8 = 0,16 W en continua: un tercio de sus 0,5 W.
- **Si hiciera falta más volumen:** con R407 = 12 Ω, el pico sube a 250 mA y el caso trabado deja justo 0,5 W en el parlante (y 0,75 W en R407). No se aplica: sin la sensibilidad del parlante no hay con qué decidirlo.

**Rueda libre:** 1N5819, VF = 0,34 V a 0,1 A.

**El volumen** depende del parlante y de la caja. No se verifica (sección 11).

### 7.5 Buzzer de falla del sistema (D-047)

- **Módulo:** buzzer activo KY-012 (electronica.uy, código MK0077): 3,5–5,5 V, < 25 mA y 2300 ± 500 Hz. Según la página, suena con la señal S en alto. No da el esquema del módulo ni el nivel sonoro.
- **Conexión:** S y + del módulo a +5V; − del módulo al drenador de Q204 (BSS138), con la fuente a GND. Desde el 20/11 el símbolo tiene los tres pines del módulo (R8-13). Así funciona tanto si el módulo es un buzzer entre S y − como si trae un transistor que se activa con S en alto. Una variante que se active con S en bajo (transistor PNP) no serviría: hay que confirmarlo con el módulo en la mano (**supuesto**).
- **Por qué no se conecta directo al pin:** 25 mA superan los 20 mA del pin, y con el pin en alta impedancia (reset) el módulo quedaría mudo.
- **Q204:** Rds(on) ≤ 6 Ω con Vgs = 4,5 V e Id ≤ 0,22 A. Con 25 mA caen 0,15 V: al módulo le llegan ≥ 4,8 V, dentro de 3,5–5,5 V. 1N4148 en paralelo con el módulo.
- **Masa:** el buzzer se alimenta del +5 V del Uno y vuelve a GND por Q204. Su corriente no pasa por el punto estrella.
- **Consumo:** 25 mA más del regulador del Uno mientras suena (sección 4.5).
- El pull-up de 10 kΩ a +5 V lo hace sonar con el Uno en reset o colgado con los pines en alta impedancia. El firmware lo apaga poniendo D7 en bajo. Suena en cada arranque hasta que el firmware toma el pin, y eso sirve de prueba del buzzer.
- **Después de un reset por watchdog no se apaga** (D-062, R8-06). La consigna pide que, ante la activación del watchdog, el buzzer quede activado con un pitido continuo (p. 8). El pull-up lo hace sonar durante el reset, pero el firmware arranca otra vez enseguida: si lo apagara en el `setup()`, el watchdog quedaría como un pitido corto. Por eso el firmware detecta que el reset fue del watchdog y deja D7 en alto (sección 10).
- Si se pierde el +5 V (Uno sin alimentación), el buzzer no suena (sección 11).

### 7.6 Riel de 24 V presente en D12 (D-045)

Agregado el 20/11 a pedido de Santiago. Sin él, una falla de PS103 o de F103 deja las tres válvulas sin alimentación y solo se detecta de forma indirecta, por las alarmas del paciente (sección 11). Desde el 26/11 también deja sin alimentación al E/P.

- **Divisor:** R2181 de 100 kΩ desde +V_VALV y R2182 de 22 kΩ a GND, con C206 de 100 nF; salida VALV_OK a D12.
- **Nivel en el pin:** 23,5 V × 22 / 122 = **4,24 V** (4,28 V con el +1 % de PS103).
- **Umbrales del ATmega328P con Vcc = 5 V** (hoja ATmega328P Automotive: VIH ≥ 0,6 Vcc, VIL ≤ 0,3 Vcc):
  - lee alto seguro desde 3,0 V en el pin, o sea con +V_VALV ≥ 16,6 V;
  - lee bajo seguro por debajo de 1,5 V, o sea con +V_VALV ≤ 8,3 V.
  - Margen en servicio: 4,24 V contra 3,0 V.
- **Filtro:** 18 kΩ (100 k ∥ 22 k) × 100 nF = 1,8 ms. Saca el ruido de conmutación de las bobinas; el resto lo filtra el firmware (sección 10).
- **Protección:** con la sobretensión de PS103 (31,5–37,5 V, hoja SD-25) el divisor da como mucho 6,8 V a través de 18 kΩ: (6,8 − 5,5) / 18 kΩ ≈ 70 µA al diodo de protección del pin. Es el mismo criterio que en D2 (7.1) y A3 (7.2).
- **Masa:** R2182 va a GND, igual que el divisor de batería; +V_VALV está referido a GNDPWR, y las dos masas se unen en NT101. Por el divisor circulan 0,2 mA.
- **Arranque:** PS103 tarda hasta 2,5 s en dar 24 V (hoja SD-25), y el Uno arranca antes. El firmware no tiene que alarmar en ese lapso.

### 7.7 Apagado suave: SW101 como señal (D-060)

Agregado el 20/11 por el hallazgo R8-07 de la revisión. RMVS001 (*Monitoring and Alarms*, p. 8) pide alarma si la máquina se apaga en ventilación obligatoria (Mon. 1b, Must). Hasta entonces SW101 cortaba el bus +13V8, así que el Uno, la RPi y los dos avisadores quedaban sin alimentación y el apagado era silencioso.

**Circuito (hojas 2 y 3).** PSC_+V, Q101_G y APAG_RET_N son los nombres de `conexiones_previstas.json`. En el esquema esas redes no tienen etiqueta, y el netlist las llama Net-(Q101-S), Net-(Q101-G) y Net-(Q102-D).
- **Q101, IRF4905** (MOSFET P, TO-220) del lado alto: fuente en PSC_+V, drenador en +13V8. Con Q101 abierto, su diodo interno queda en inversa, porque el bus queda por debajo de PSC_+V.
- **R101 de 100 kΩ** entre compuerta y fuente lo mantiene abierto. **R102 de 4,7 kΩ** une la compuerta con el nodo APAG_RET_N: cuando ese nodo va a GND, Q101 conduce.
- El nodo va a GND por cualquiera de dos caminos en paralelo:
  - **SW101, polo A** (interruptor DPST de señal; cerrado = encendido);
  - **Q102, BSS138**, con la compuerta en D13 (red APAG_RET) por **R103 de 1 kΩ**, y con **R104 de 1 MΩ** y **C104 de 1 µF** a GND.
- **C105, 2,2 µF de film**, entre la compuerta y el drenador de Q101: arranque suave. Limita la velocidad con que sube el bus a la corriente que R102 puede sacar de la compuerta (agregado el 20/11 después de la simulación de abajo).
- **SW101, polo B:** lleva a GND la red APAG_SENS, que llega a D11 con el mismo acondicionamiento que AC OK en D2 (7.1): R2191 de 1 kΩ a +5 V, R2192 de 10 kΩ en serie y C207 de 100 nF. Cerrado = D11 en bajo = encendido.

**Valores** (hoja Infineon IRF4905PbF, rev. 2.1):

| Parámetro | Hoja | En el circuito |
|---|---|---|
| Vds máx. | −55 V | 13,8 V |
| Vgs máx. | ±20 V | 13,8 × 100 / 104,7 = **−13,2 V** con el bus en 13,8 V; −9,1 V con 9,5 V |
| Vgs(th) | −2 a −4 V | Con −9,1 V como mínimo, conduce de lleno |
| Rds(on) | ≤ 20 mΩ con Vgs = −10 V | Con −9,1 V la hoja no da un máximo: se toman 20 mΩ × 1,6 en caliente (**supuesto**, mismo criterio que 5.1) |
| Ciss | 3400 pF | Sin C105, la compuerta se cargaba por R102 en ~16 µs (τ = 4,7 kΩ × 3,4 nF): por eso el pico de encendido (abajo) |
| RθJA | 62 °C/W | — |
| Idss | ≤ 25 µA | Pérdida de la batería con el equipo apagado |

- **Disipación, sin disipador.** Con la carga media (32,6 W / 13,8 V = 2,4 A): 0,18 W, unos 11 °C de aumento. En el peor caso, la cota alta de 48,8 W con el bus en 9,5 V (5,1 A): 0,85 W y unos 53 °C. Con 40 °C de ambiente la juntura queda en ~93 °C, contra 175 °C. (Hasta el 25/11, con 28,6 y 44,8 W: 0,14 W y 0,71 W.)
- **Consumo de la retención:** 13,8 V / 104,7 kΩ = 0,13 mA por el divisor de compuerta mientras está encendido.
- **Q102:** Vgs = 5 V desde D13; R103 limita a 5 mA el pico al cargar C104. Solo tiene que hundir los 0,13 mA del divisor.
- **Retención con el Uno en reset.** D13 queda en alta impedancia y C104 se descarga por R104 (τ = 1 s). Q102 deja de conducir cuando la compuerta baja de su Vgs(th), de 0,8 a 1,5 V: entre 1,2 y 1,8 s. El firmware tiene que poner D13 en alto antes de ese plazo (sección 10). Con SW101 cerrado la retención no importa.

**Simulación del encendido y del corte** (20/11, repetida el 26/11 con la cota alta de 48,8 W; `Diseño/simulaciones_esquema/apagado_suave_*.cir`, LTspice 26.0.1).
- **Modelo del IRF4905:** VDMOS armado con la hoja (no hay modelo en la biblioteca de LTspice). Reproduce la transferencia de la fig. 3 (11/21/47/104 A con −4,6/−5/−5,8/−7 V; la hoja da ~10/20/50/100 A), Rds(on) de 20 mΩ con −10 V y la carga de compuerta de la fig. 6 (meseta de 17 a 73 nC y −15 V con 170 nC; la hoja da ~20, ~70 y ~155 nC). El control está en `apagado_suave_modelo.cir`. El BSS138 usa el modelo de `conversor_nivel.cir`.
- **Montaje** (`apagado_suave_comun.lib`): valores del esquema. Son **supuestos**: la salida de la PSC-100A como fuente ideal con 20 mΩ; C101 con 30 mΩ de ESR; 220 µF con 0,1 Ω en la entrada de PS102 y de PS103, cuya hoja no da la capacidad; la carga como potencia constante que se apaga por debajo de 8,5 V.

**Encendido** (SW101 se cierra con el bus descargado). El límite es la protección de sobrecarga de la PSC-100A: actúa desde el 105 % de 100 W (hoja PSC-100), unos 7,6 A. Con el cargador tomando sus 2,5 A, quedan 5,1 A para el bus. La hoja no da el tiempo de reacción, así que se toma el peor caso: que actúe con cualquier pico.

| C105 | Pico (13,8 V / batería 10,5 V), carga de arranque de 16 W | Pico con 48,8 W | Subida del bus |
|---|---|---|---|
| Sin C105 | **143 A / 92 A** | 143 A / 92 A | 0,35–0,40 ms |
| 1 µF | 6,6 A / 4,9 A | 9,8 A / 8,1 A | 8–10 ms |
| **2,2 µF (elegido)** | **4,0 A / 3,2 A** | 7,4 A / 6,7 A | 17–22 ms |
| 4,7 µF | 2,8 A / 2,5 A | 6,3 A / 6,0 A | 36–45 ms |

La carga de arranque de 16 W es un **supuesto**: RPi arrancando, Arduino y E/P en reposo. Las válvulas siguen cerradas hasta que arranca el firmware, y PS103 tarda hasta 2,5 s en dar 24 V. Desde el 26/11 el E/P también espera a PS103, así que los 16 W quedan del lado conservador. Sin C105, Q101 aguantaba el pico (970 W durante ~0,35 ms, dentro del área segura de la fig. 8), pero la PSC-100A veía un pico 19 veces más grande que su umbral de sobrecarga. El SW101 mecánico de antes tenía el mismo pico.

**Corte** (carga de 48,8 W, la peor para Q101):

| Caso | Sin C105 | C105 de 2,2 µF |
|---|---|---|
| Corte normal (el firmware pone D13 en bajo): hasta 8,5 V | 5 ms; 0,7 mJ en Q101 | 0,53 s; 3,9 J; 24 W de pico |
| Corte por reset (SW101 abierto, D13 en alta impedancia): retención | 1,19–1,81 s según el Vgs(th) del BSS138 | 1,50–2,12 s |
| Corte por reset: caída hasta 8,5 V y energía en Q101 | 3 ms; 0,41 J; 2,6 W de pico | 0,21 s; 4,3 J; 24 W de pico |

Con 44,8 W (20/11) el corte daba 3,6 J y 22 W, y el reset 3,9 J y 22 W. Las retenciones no cambian con la carga.

- **C105 retarda el corte.** Q101 lo descarga solo por R101, de 100 kΩ, así que el corte con C105 es unas 30 veces más lento que el encendido. Con 2,2 µF, Q101 disipa 3,9–4,3 J en ~0,5 s, con 24 W de pico: el calentamiento de la juntura sobre la cápsula es de unos 17 °C (Zth ≈ 0,7 °C/W, fig. 11), lejos de los 175 °C, y la cápsula se calienta pocos grados. Sigue sin disipador. Para ese momento la RPi ya se apagó y las válvulas están cerradas.
- **La retención con el Uno en reset** coincide con la cuenta a mano (1,2 a 1,8 s). Sin C105, el paso lento de Q102 por su umbral no hace disipar a Q101 más que 2,6 W.
- **Vgs** no pasa de −13,2 V en ningún caso (máximo ±20 V).
- **C105 tiene que ser de film** (poliéster, ≥ 50 V). Un cerámico X7R pierde buena parte de su capacidad con 14 V de continua (**supuesto**: comportamiento típico de los X7R con tensión aplicada; no hay hoja del capacitor en la carpeta), y el pico volvería a subir.

**Funcionamiento** (lo hace el firmware, sección 10):
1. **Encendido.** El usuario cierra SW101, Q101 conduce y el Uno arranca. El firmware pone D13 en alto.
2. **Apagado sin ventilación en curso.** Al abrir SW101, D11 pasa a alto. El control avisa a la RPi, espera que cierre su registro y su sistema operativo (o un plazo) y pone D13 en bajo: Q101 se abre y el equipo se apaga.
3. **Apagado en ventilación obligatoria.** El control **no** suelta la retención: sigue ventilando, hace sonar el buzzer de falla (D7) y avisa a la RPi, que muestra la alarma y pide confirmación. Suelta la retención recién después de `FIN_VENTILACION`. Si el usuario vuelve a cerrar SW101, se cancela el pedido.

**Qué cubre y qué no:**
- Cubre RMVS Mon. 1b: apagar el equipo con el interruptor en plena ventilación hace sonar el buzzer y no corta la ventilación.
- No cubre la pérdida total de energía (batería cortada en 10 V, falla de la fuente): sigue en la sección 11.
- Depende del firmware. Si se cuelga con D13 en alto, SW101 no apaga el equipo hasta que el watchdog reinicie el Uno. Con un reset externo (botón o apertura del USB), el cargador de arranque hace parpadear D13 y descarga C104 por R103: si SW101 está abierto en ese momento, el equipo se apaga (**supuesto** sobre el cargador; lo confirma el carril de firmware). En modo clínico no hay USB y el botón de reset queda dentro del gabinete. El corte que no depende de nada es desenchufar y sacar F102.

---

## 8. Verificación hecha (19 y 20/11/2026)

| Qué | Resultado |
|---|---|
| **ERC** (`kicad-cli sch erc --severity-all`) | **0 errores, 0 avisos.** Antes de la revisión había 1 aviso, `four_way_junction`: los tres GND del Uno y el símbolo de GND se juntaban en un punto de la hoja de control. Se movió el símbolo a la esquina (312,42; 180,34) y el netlist no cambió |
| **Netlist contra las conexiones previstas** | Idéntico: 115 redes, 64 redes previstas, 41 pines marcados sin conexión. Se revisó que las ediciones a mano del 18/11 no cambiaran ninguna conexión |
| **Pines** | Ningún pin del Arduino en dos redes y ninguna red con dos pines de E/S. El 3V3 del Uno no se une al 3V3 de la RPi |
| **Polaridades** (en el netlist) | Cátodos de D201–D203 en +V_VALV, de D204 en +5V y de D401 en el lado + del parlante. Drenadores de los BSS138 del lado de 5 V. R2092 del lado del pin (no cambia la ganancia). J302-n con J303-n en la misma red, y la malla a GND solo en J303 |
| **Vgs contra Rds(on), disipación** | Sección 5.1 |
| **GPIO < 20 mA** | Sección 6 |
| **Batería** | Sección 4.3 |
| **Simulaciones** | Línea piloto (5.3) y conversor de nivel (7.3) |
| **PDF** | Exportado y revisado como imagen, hoja por hoja. Sin superposiciones en las zonas editadas |

Además de esos controles, la revisión del 19/11 hizo estos cambios en el esquema:
- se quitaron las velocidades de puerto que quedaban en las notas;
- se quitaron las últimas referencias "D-035, D-036" (título de la placa del amplificador y descripción del AD8628);
- U202 pasó de LM358 a **LM358B** (sección 5.2);
- R407 pasó de 0,5 W a **1 W** (sección 7.4);
- la nota de alimentación de la RPi ahora incluye la pantalla;
- a pedido de Santiago: BZ201 pasó al módulo buzzer activo KY-012 de 5 V (alimentado de +5V, con Q204 a GND) y LS401 a un parlante de 40 mm 8 Ω 0,5 W. ERC 0/0 y netlist idéntico a las conexiones previstas actualizadas.

**Cambios del 20/11, a pedido de Santiago** (editados a mano en los `.kicad_sch`, sin regenerar): PS103 (SD-25A-24) entre F103 y +V_VALV, F103 lento, solenoides de 24 V (4.1), y el divisor de +V_VALV a D12 (7.6). `verificar_esquema.py`: **ERC 0 errores, 0 avisos**; netlist idéntico a las conexiones previstas (116 redes, 66 previstas, 40 pines sin conexión). Hojas revisadas como imagen.

**Correcciones del 20/11 por la revisión crítica** (`Diseño/revision_fase8.md`). Se editaron con `agregar_apagado_suave.py` y `corregir_simbolos_y_masas.py`, que insertan solo lo nuevo, sin regenerar:
- apagado suave: Q101, Q102, R101–R104, C104, SW101 como DPST de señal, y R2191, R2192 y C207 hacia D11 (7.7);
- símbolos con los pines de sus hojas: SD-25A-5 y SD-25A-24 (1 −Vo, 2 +Vo, 3 FG, 4 +Vin, 5 −Vin, con FG a PE); CN2 de la PSC-100A con los pines en pares (el segundo de cada par, oculto y apilado sobre el primero); BZ201 con los tres pines del KY-012;
- red GND_RPI para el lado de la RPi, unida a GND solo por NT401 (el hilo GND del cable del enlace);
- F104 con el valor "4 A lento".

`verificar_esquema.py`: **ERC 0 errores, 0 avisos**; netlist idéntico a las conexiones previstas (**120 redes, 72 previstas, 38 pines sin conexión**). En el netlist, Q101 tiene la fuente (pin 3) en PSC_+V (Net-(Q101-S)), el drenador (2) en +13V8 y la compuerta (1) en Q101_G (Net-(Q101-G)); D11 y D13 están cada uno en una sola red. Hojas 2, 3 y 5 revisadas como imagen, sin superposiciones en las zonas editadas.

**C105, después de la simulación del 20/11** (`agregar_c105.py`): C105:1 en Q101_G y C105:2 en +13V8, con los dos cables partidos en las tomas. `verificar_esquema.py`: **ERC 0 errores, 0 avisos**; netlist idéntico a las conexiones previstas (120 redes, 72 previstas, 38 pines sin conexión: C105 se suma a redes existentes). Hoja 2 revisada como imagen.

**E/P en +V_VALV (26/11, a pedido de Santiago):** el símbolo de alimentación de U203:1 pasó de +13V8 a +V_VALV en la hoja de control, y `conexiones_previstas.json` se cambió igual. También cambiaron la descripción de U203, el texto del símbolo ("0-10 V cmd", movido para que no tape el pin COM, también en `lib_respirador.py`) y las notas del piloto, de los MOSFET y de D12 (hoja 3), de PS103 y de la autonomía (hoja 2). `verificar_esquema.py`: **ERC 0 errores, 0 avisos**; netlist idéntico a las conexiones previstas (120 redes, 72 previstas, 38 pines sin conexión), con U203:1 en la red +V_VALV junto a PS103:2. Hojas 2 y 3 revisadas como imagen.

---

## 9. Supuestos

| Supuesto | Dónde pesa | Qué lo confirmaría |
|---|---|---|
| Consumo en vacío y eficiencia a carga parcial de PS103 (SD-25A-24); su corriente de arranque | Presupuesto de carga (cubierto por la cota de 8,8 W de las válvulas y por los 8 W del E/P); F103 lento | Hoja SD-25 (no los da) o medición |
| MD3100: respuesta ≤ 30 ms; el ±0,5 % es del rango calibrado; los 250 mA máximos valen también con 23,5 V (la hoja no dice con qué tensión) | Velocidad del piloto, exactitud de la PEEP, carga de PS103 | Consulta a Marsh Medical (12.4). Rango, alimentación de 15–24 V, entrada de 10 kΩ y consumo ya salen de la hoja |
| RPi 4 + pantalla: 10 W medios y 15 W de pico a 5 V | Autonomía, F104 | Hoja de la pantalla elegida |
| Ciclos de trabajo de las válvulas (mezclador 0,5; V_INSP 0,35) | Autonomía | Corridas del banco |
| Factor de 0,85 por temperatura de la batería | Autonomía | Curva de temperatura de la RT1290 |
| Carga mínima del contacto AC OK (se usan ~5 mA) | Fiabilidad de D2 | Mean Well (la hoja no la da) |
| Módulo KY-012: se activa con S en alto (sin transistor o con NPN); nivel sonoro suficiente | Conexión de BZ201, audibilidad | Probar el módulo con 5 V antes de usarlo |
| Parlante de 40 mm: sensibilidad desconocida | Volumen de la alarma clínica | Medir el nivel con el patrón de alta prioridad |
| 100 pF por hilo en el cable a la RPi (~1 m) | Simulación del conversor | Largo real del cable |
| Entrada de la RPi de 5 pF y GPIO de ~40 Ω | Simulación del conversor | Hoja de la Pi 4 (Cin = 5 pF está en la tabla 3) |
| Simulación del apagado suave: salida de la PSC-100A ideal con 20 mΩ, ESR de C101 de 30 mΩ, 220 µF en la entrada de PS102 y de PS103, carga de potencia constante que se apaga bajo 8,5 V, carga de arranque de 16 W; protección de sobrecarga de la PSC-100A que actúa con cualquier pico | Pico de encendido y elección de C105 (7.7) | Hoja SD-25 (capacidad de entrada), Mean Well (tiempo de reacción de la protección) o medición |
| Rds(on) del IRF4905 con Vgs = −9,1 V (la hoja lo da con −10 V) y factor de 1,6 en caliente | Disipación de Q101 al final de la batería | Curva de Rds contra Vgs de la hoja, o medición |
| SoftwareSerial bloquea las interrupciones durante cada byte; el cargador de arranque borra la causa del reset y hace parpadear D13 con un reset externo | AltSoftSerial (D-061), buzzer después del watchdog (D-062), retención en el arranque (7.7) | Prueba en la placa, por el carril de firmware |
| Uso de las VX214 con O2: el catálogo SMC no lo lista | Y201–Y203 (12.3) | Consulta a Seler antes de construir (no se hace en este trabajo: el respirador no se construye); `fase8_esquema_neumatico.md` 3.3 |

---

## 10. Lo que el esquema le pide al firmware y al procesamiento

**Al firmware:**
- **D2 invertido:** `din` bit 0 = !digitalRead(2). Usar `INPUT`, sin pull-up interno: el pull-up de 1 kΩ es externo.
- **Filtrar `ALIM_FALLA`:** exigir que D2 quede estable un tiempo (p. ej., 1 s; **supuesto**) por el modo hiccup del relé AC OK durante una sobrecarga. Queda muy dentro de los 60 s que el banco da para activar la alarma.
- **Timer2:**
  - `TCCR2A = _BV(COM2B1) | _BV(WGM20)`, `TCCR2B = _BV(CS20)` (fase correcta, prescaler 1);
  - `OCR2B = piloto`;
  - no usar `tone()` ni `analogWrite()` en D11.
- **D4–D6:** `digitalWrite`. D5 y D6 nunca con `analogWrite` (timer0).
- **D7 y causa del reset** (D-062, R8-06). HIGH = falla.
  - Al arrancar, antes de tocar D7, averiguar si el reset fue del watchdog.
  - Si fue el watchdog: dejar D7 en alto, porque la consigna pide un pitido continuo (p. 8), y mandar la trama `E` con código `WATCHDOG` al banco y el aviso al procesamiento. Cómo se silencia lo define el carril de firmware.
  - Si no: escribir LOW en D7 lo antes posible para apagar el buzzer.
  - **A verificar en la placa.** El cargador de arranque del Uno borra MCUSR antes de pasar al programa, y según la versión pasa el valor original en un registro o lo pierde. Leer el bit WDRF de MCUSR en el `setup()` puede no funcionar. Una forma que no depende del cargador: el watchdog en modo interrupción más reset (WDIE) y, en la interrupción, una marca en una variable `.noinit`. Al arrancar, si la marca está, el reset fue del watchdog.
- **D8/D9 con AltSoftSerial** (D-061, R8-05), o una UART temporizada equivalente con el Timer1, como la del firmware desde la fase 6 (revisión del 27/11). No usar D10. SoftwareSerial solo si se demuestra en el banco, con tráfico continuo hacia la RPi, que no hay tramas `S` perdidas ni plazos vencidos (sección 2).
- **A3:** V_bat = cuentas × 5 / 1023 × 4,03. En modo ingeniería no hay señal del banco. *27/11: el firmware 0.12.7 tiene la lectura (`adcBateria()`), pero no la usa: la batería baja no se avisa. Va como limitación en la sección 13 del informe.*
- **D12 (riel de 24 V presente, 7.6):** `INPUT`, sin pull-up interno. Alto = 24 V presentes.
  - Ignorarlo los primeros 3 s desde el arranque (PS103 tarda hasta 2,5 s).
  - Falla si D12 queda en bajo 10 ticks seguidos (100 ms; **supuesto**): filtra el modo hipo de PS103 y el ruido de conmutación.
  - Ante la falla: buzzer de falla del sistema (D7), trama `E` con código `OTRO` y texto `V_VALV` hacia el banco, y aviso al procesamiento por el protocolo propio. Es una falla del equipo, no del paciente: no usa un código de alarma de la lista del banco.
  - En modo ingeniería el banco no simula D12: la capa de sensores lo da siempre en alto.
- **D11 y D13, apagado suave** (7.7; D-060):
  - D13 en `OUTPUT` y en alto en el `setup()`, lo antes posible: la retención de C104 dura como mínimo 1,2 s.
  - D11 en `INPUT`, sin pull-up interno (el de 1 kΩ es externo). Bajo = SW101 cerrado (encendido). Filtrar el rebote: p. ej., 50 ms estable (**supuesto**).
  - SW101 abierto sin ventilación en curso: avisar al procesamiento, esperar que confirme que cerró el registro y apagó el sistema operativo (o un plazo, p. ej. 30 s; **supuesto**) y poner D13 en bajo.
  - SW101 abierto en ventilación obligatoria: seguir ventilando, D7 en alto y aviso al procesamiento. Soltar D13 solo después de `FIN_VENTILACION`. Si SW101 se vuelve a cerrar, cancelar el pedido y apagar el buzzer.
  - Al arrancar con SW101 abierto: si el reset fue del watchdog, tratarlo como un apagado en ventilación; si no, apagar.
  - No usar D13 como LED: el LED de la placa queda atado a la retención.
  - En modo ingeniería el banco no simula SW101: la capa de sensores lo da siempre cerrado.
- **Calibración del piloto** (modo real): 2 puntos de la orden contra la presión del E/P, para absorber los errores de ganancia de 5.2.
- **Alarmas que el banco acepta por evento** (D-067, corregida el 23/11): `PEEP_BAJA` si la PEEP medida queda < PEEP − 3 cmH2O en 2 respiraciones seguidas, suprimida mientras `PAW_BAJA` esté activa; `APNEA` si el volumen inspirado medido queda < 50 mL en 2 respiraciones seguidas (las pide la consigna; el banco no las espera en ningún evento); con `PAW_BAJA` activa no activar `VT_BAJO` ni `VT_ALTO`; con `PAW_ALTA` activa, no `VT_BAJO`; con `GAS_FALLA` activa, no `FIO2_ALTA` ni `FIO2_BAJA`.
- **Desconexión en cualquier fase** (D-068, 20/11): `PAW_BAJA` si paw < PEEP − 3 cmH2O durante 50 ticks seguidos con V_INSP cerrada, o si el pico de la inspiración no llega a PEEP + 3; se resuelve tras 2 respiraciones sin la condición (**supuestos**). RMVS App. B pide la alarma en ≤ 3 s.
- **Compensación de PEEP** (D-069, 23/11): en la pausa y en la espiración, si paw cae por debajo de PEEP − 2 cmH2O y bajando rápido (más de 0,5 cmH2O en 5 ticks), V_INSP se abre de a 1 tick cada vez que paw < PEEP − 1, nunca dos ticks seguidos (≤ 50 %). No después de una respiración que no sostuvo la presión (desconexión); `PAW_BAJA` tras 3 respiraciones compensadas; `vte_ml` vacío en una espiración compensada. Cumple la aspiración cerrada de RMVS App. B. Los pulsos de 10 ms suponen la válvula ideal: el catálogo de la VX214 no da el tiempo de respuesta.

**Al procesamiento:**
- **Alarma clínica:** PWM por hardware en GPIO18 (PWM0), con los patrones de IEC 60601-1-8.
- **Apagado suave** (7.7): mostrar el pedido de apagado en ventilación como alarma y pedir confirmación (`FIN_VENTILACION`). Antes del corte, cerrar el registro y apagar el sistema operativo, y avisarle al control por el protocolo.
- **Alarmas:** `PEEP_BAJA` y `APNEA` llegan con condiciones que no se solapan con `PAW_BAJA` (D-067). La pantalla muestra lo que manda el control.
- **UART de la RPi** en GPIO14/15. En la Pi 4, el Bluetooth ocupa la UART PL011: hay que liberarla (`dtoverlay=disable-bt` o `miniuart-bt`) o asumir la mini UART.

---

## 11. Limitaciones

- **No se construye.** El esquema se verifica con ERC, netlist, cálculos y LTspice. No hay placa, ni mediciones, ni ensayos de compatibilidad electromagnética o seguridad eléctrica (IEC 60601-1).
- **La fuente es un punto único de falla.** Si falla la PSC-100A (no la red), el bus cae, aunque la batería esté bien. Una segunda vía (diodo ideal batería → bus) agregaría redundancia; no se incluye para no saltear el corte por batería baja de la fuente.
- **PS103 es un punto único de falla de las tres válvulas y, desde el 26/11, del E/P.** Si el convertidor falla, ninguna válvula abre y no hay ventilación, aunque el bus y el Arduino sigan bien. El E/P, en la versión de falla hacia abajo, ventea el piloto, y la espiración queda libre. El divisor de +V_VALV a D12 (7.6) lo detecta en unos 100 ms y el firmware hace sonar el buzzer de falla; las alarmas de Paw baja, Vt bajo y apnea quedan como segunda capa. La detección no devuelve la ventilación: haría falta un segundo convertidor.
- **Sin alarma de pérdida total de energía** (limitación conocida, aceptada por Santiago el 20/11). Con la batería cortada a 10 V, una falla de la fuente o sin +5 V, ningún buzzer suena. Un buzzer con su propia reserva (supercapacitor) lo resolvería. RMVS Mon. 1a (falla de la red) está cubierta por `ALIM_FALLA`, y Mon. 1b (apagado en ventilación obligatoria) por el apagado suave (7.7), porque SW101 ya no corta el bus. Hasta el 20/11, Mon. 1b no estaba cubierta (R8-07).
- **El apagado suave depende del firmware** (7.7). Un firmware colgado con D13 en alto impide apagar con SW101 hasta que actúe el watchdog. Un reset externo con SW101 abierto puede cortar la energía. Para cortar sin depender de nada, hay que desenchufar y sacar F102.
- **Uso de las válvulas con O2.** El catálogo de SMC no lista el O2 entre los fluidos de la VX214 (R8-08): es un **supuesto** apoyado en los materiales y en la limpieza PL-O2-01 (12.3). Antes de construir el equipo hay que consultarlo con Seler/SMC; en este trabajo no se hace, porque el respirador no se construye.
- **Liberación de las válvulas.** Con el diodo de rueda libre, la corriente baja con τ = L/R de la bobina (L desconocida, **supuesto**: unos ms). Eso retrasa el cierre de V_INSP. La corrección ciclo a ciclo del volumen absorbe un retardo constante. Un zener en serie con el diodo lo acortaría si hiciera falta.
- **Solenoides y regulador E/P:** el modelo quedó elegido en la lista de materiales (12.3). El esquema ya refleja el MD3100 (valor, nota y masa única). De las solenoides ya está la hoja (catálogo SMC VX21/22/23: 24 V CC, 4,5 W, ±10 %), y PS103, ajustada a 23,5 V, les da 23,5 V ± 1 %: dentro de su ±10 % y de los 15–24 V del MD3100. La pantalla la elige el carril de procesamiento. El buzzer y el parlante tienen modelo, pero sin hoja de datos: solo la página del proveedor.
- **Simulación sin los modelos exactos:** LT1013 en lugar del LM358B; BSS138 con un VDMOS armado a partir de la hoja.
- **Volumen de la alarma clínica no verificado.** IEC 60601-1-8 fija niveles y patrones; dependen del parlante y de la caja.
- **Cables, conectores y protecciones contra ESD de los conectores externos:** no se detallan.

---

## 12. Lista de componentes para la lista de materiales

Crítico = sin él no se ventila o no se detecta una falla, o tiene plazo largo.

**Criterio de compra (19/11, indicado por Santiago).**
- Los componentes electrónicos se buscan primero en tres tiendas de Montevideo: electronica.uy, Fable y Bertoni y Robotec. Si una tienda no tiene la pieza, se busca un equivalente que cumpla lo que pide el circuito. Si tampoco hay equivalente, se compra en Digi-Key.
- Las válvulas se compran a los distribuidores de neumática de Montevideo.
- El regulador E/P se compra en Digi-Key; si Digi-Key no lo tiene, en otra tienda de Estados Unidos.

**Cómo se buscó (19/11).**
- electronica.uy, con su buscador y con el buscador web. Parte de las páginas respondió con error 503, así que lo que figura como "no se encontró" en esta tienda es por búsqueda web y conviene confirmarlo en el sitio.
- Fable y Bertoni no deja leer su sitio en forma automática. Sus productos se buscaron por el buscador web.
- La página de Robotec estaba en mantenimiento ("Estamos haciendo mejoras"), sin catálogo. Ningún componente sale de ahí.
- Digi-Key tampoco deja leer sus páginas en forma automática. Sus enlaces son búsquedas por número de parte: el stock y el precio se ven al abrirlos.

**Columnas.** "Modelo (esquema)" es lo que dice el esquema. "Se compra" es la pieza que se compra; cuando la de plaza es un equivalente, la columna dice por qué sirve. Los precios son los publicados el 19/11. La tienda muestra "$" sin aclarar la moneda: pesos en electronica.uy (**supuesto**) y dólares en Fable y Bertoni, que los publica como USD. Donde no hay precio publicado (Digi-Key no deja leer sus páginas; los distribuidores y Marsh cotizan por mail), la columna dice **A cotizar**.

**Plazo** (agregado el 20/11, R8-09). Es un **supuesto** por tipo de proveedor, con el mismo criterio que la lista del esquema neumático (`fase8_esquema_neumatico.md` 8):
- plaza, en stock: 1–3 días;
- distribuidor de Montevideo, por cotización: 1–4 semanas;
- importación por courier (Digi-Key): 2–3 semanas;
- especial de fábrica: 4–8 semanas.

**Distribuidores de neumática** (cotizan por mail; no publican precio ni stock):
- **Temac S.A.**: Festo Uruguay y Bürkert. Isabela 3264, tel. 2218 8017, ventas@temac.com.uy. [temac.com.uy](https://temac.com.uy/category/neumatica-y-electroneumatica/).
- **Seler S.A.**: distribuidor exclusivo de SMC. Bvar. José Batlle y Ordóñez 2397, tel. 2486 3476, seler@seler.com.uy. [seler.com.uy](https://seler.com.uy/productos/neumatica-y-automatismo/).

#### 12.1 Alimentación y control

| Ref. | Componente | Modelo (esquema) | Se compra | Precio 19/11 | Plazo | Alternativa | Crítico |
|---|---|---|---|---|---|---|
| PS101 | Fuente con cargador y UPS, 13,8 V 100 W | Mean Well PSC-100A-C | [Digi-Key](https://www.digikey.com/en/products/result?keywords=PSC-100A-C) (no se encontró en plaza) | A cotizar | 2–3 semanas | PSC-100A (sin gabinete) + caja | **Sí** |
| BT101 | Batería VRLA 12 V 9 Ah (carga ≥ 2,5 A) | Ritar RT1290 | Kaise 12 V 9 Ah, [Fable y Bertoni](https://fabletybertoni.com/product/bateria-12v-9a-kaise/). Equivalente en tensión y capacidad; **falta confirmar** con su hoja que admite 2,5 A de carga | USD 42 | 1–3 días | Ritar RT1290 por un distribuidor; Yuasa NP12-12 (no la NP7-12) | **Sí** |
| PS102 | DC/DC aislado 5 V 5 A | Mean Well SD-25A-5 | [Digi-Key](https://www.digikey.com/en/products/result?keywords=SD-25A-5) | A cotizar | 2–3 semanas | SD-50A-5; RSD-30G-5 | Sí (RPi) |
| PS103 | DC/DC aislado 24 V 1,1 A (riel de las válvulas y del E/P), ajustado a 23,5 V con su preset | Mean Well SD-25A-24 | [Digi-Key](https://www.digikey.com/en/products/result?keywords=SD-25A-24) | A cotizar | 2–3 semanas | SD-50A-24 (misma serie, 50 W; confirmar) | **Sí** (las tres válvulas y el E/P) |
| Q101 | MOSFET P del apagado suave, en el lado alto del bus (7.7) | IRF4905PbF | [Digi-Key](https://www.digikey.com/en/products/result?keywords=IRF4905PBF). Agregado el 20/11; no se buscó en las tiendas de plaza | A cotizar | 2–3 semanas | IRF4905SPbF (la misma pastilla en D²PAK), o un MOSFET P con Vds ≥ 30 V, Vgs ±20 V y ≤ 20 mΩ con −10 V | **Sí** (sin él no hay bus) |
| U101 | Regulador lineal de 9 V | L7809CV | 7809 TO-220, [electronica.uy](https://www.electronica.uy/?s=7809&post_type=product) o [Fable y Bertoni](https://fabletybertoni.com/product/7809/) | $40 / USD 0,85 | 1–3 días | MC7809CTG ([Digi-Key](https://www.digikey.com/en/products/result?keywords=MC7809CTG)) | Sí |
| A201 | Arduino Uno R3 | Arduino A000066 | Tarjeta UNO R3 THT, [electronica.uy](https://www.electronica.uy/producto/robotica/tarjetas-de-desarrollo/tarjetas-de-desarrollo-compatibles/tarjeta-uno-r3-tht-con-cable-usb/). Es un clon con ATmega328P DIP; **falta confirmar** que su regulador de 5 V da ≥ 800 mA | A cotizar | 1–3 días | Original A000066 ([Digi-Key](https://www.digikey.com/en/products/result?keywords=A000066)) | **Sí** |
| Q201–Q203 | MOSFET N de nivel lógico | IRLZ44NPBF | IRLZ44N TO-220, [electronica.uy](https://www.electronica.uy/producto/componentes/transistores/mosfet/irlz44-tmos-n-47a-55v-0-022r-nivel-logicoto220/) | $80 | 1–3 días | IRLB8721PBF ([Digi-Key](https://www.digikey.com/en/products/result?keywords=IRLB8721PBF)) | **Sí** |
| D201–D203 | Diodo de rueda libre | UF4007 | 1N4007 (no hay UF4007 en plaza), [electronica.uy](https://www.electronica.uy/producto/componentes/diodos-y-tiristores/rectificadores/1n4007-dir-rectificador-1a-1000v-10-unidades/) o [Fable y Bertoni](https://fabletybertoni.com/product/1n4007-1000v-1a-10-unidades/). Sirve: con la válvula se conmuta unas pocas veces por segundo, así que la recuperación lenta no pesa | A cotizar | 1–3 días | UF4007 ([Digi-Key](https://www.digikey.com/en/products/result?keywords=UF4007)) | Sí |
| U202 | Operacional doble | LM358B | LM358BIDR, [Digi-Key](https://www.digikey.com/en/products/result?keywords=LM358BIDR). El LM358 clásico de plaza no alcanza: con la escala del MD3100, 75 cmH2O piden 7,4 V de orden, y el clásico garantiza solo 6,5 V con el bus en 9,5 V (~66 cmH2O) | A cotizar | 2–3 semanas | LM358P, [electronica.uy](https://www.electronica.uy/producto/componentes/circuitos-integrados/lineales/lm358p-lin00358-amp-op-dual-fuente-unica-8/) ($70), o LM358N, [Fable y Bertoni](https://fabletybertoni.com/product/lm358n/), con ese límite al final de la batería; OPA2171AID | Sí |
| Q102, Q204 | MOSFET N del buzzer de falla y de la retención de la alimentación (7.7) | BSS138 | 2N7000 TO-92, [electronica.uy](https://www.electronica.uy/producto/componentes/transistores/efecto-de-campo/2n7000-tec-power-canal-n/). Su compuerta se maneja con 5 V; según la tienda, tiene unos 5 Ω de Rds(on), lo que con 25 mA da ~0,13 V de caída (**confirmar con su hoja**) | A cotizar | 1–3 días | BSS138 ([Digi-Key](https://www.digikey.com/en/products/result?keywords=BSS138)) | Sí |
| Q401, Q402 | MOSFET N del conversor de nivel | BSS138 | [Digi-Key](https://www.digikey.com/en/products/result?keywords=BSS138). No hay equivalente en plaza: la compuerta va a 3,3 V y el 2N7000 tiene un Vgs(th) de hasta 3 V | A cotizar | 2–3 semanas | 2N7002 no sirve aquí (Vgs(th) de hasta 2,5 V) | Sí |
| BZ201 | Módulo buzzer activo 5 V | KY-012 | [electronica.uy, MK0077](https://www.electronica.uy/producto/robotica/robotica-robotica/modulo-buzzer-activo/) | $120 | 1–3 días | Buzzer activo de 5 V suelto, con el mismo cableado | Sí |
| Q403 | MOSFET N de 2,5 V | AO3400A | [Digi-Key](https://www.digikey.com/en/products/result?keywords=AO3400A). No hay equivalente en plaza que tenga Rds(on) garantizado con la compuerta a 3,3 V | A cotizar | 2–3 semanas | Si2302CDS ([Digi-Key](https://www.digikey.com/en/products/result?keywords=SI2302CDS)) | Sí |
| LS401 | Parlante 40 mm 8 Ω 0,5 W | — | [electronica.uy, A3246](https://www.electronica.uy/producto/robotica/accesorios-y-prototipado/parlante-40mm-8-ohm-0-5w/) | $70 | 1–3 días | Cualquier parlante de 8 Ω ≥ 0,25 W | **Sí** (alarma clínica) |
| R407 | Resistencia 27 Ω **1 W** | — | [Digi-Key](https://www.digikey.com/en/products/result?keywords=27%20ohm%201W%20axial). Los kits de 1 W de la tienda local no traen 27 Ω | A cotizar | 2–3 semanas | — | No |
| D401 | Schottky | 1N5819 | [electronica.uy](https://www.electronica.uy/producto/componentes/diodos-y-tiristores/schottky/1n5819-dis-diodo-schottky-1a-40v/) | $20 | 1–3 días | SS14 | No |
| D204 | Diodo de señal | 1N4148 | [electronica.uy](https://www.electronica.uy/?s=1N4148&post_type=product) (paquete de 10) o [Fable y Bertoni](https://fabletybertoni.com/product/1n4148/) | $50 / USD 0,30 | 1–3 días | 1N914 | No |

#### 12.2 Sensores y acondicionamiento

Ninguno de estos componentes apareció en las tres tiendas, así que se compran en Digi-Key.

| Ref. | Componente | Modelo (esquema) | Se compra | Precio | Plazo | Alternativa | Crítico |
|---|---|---|---|---|---|
| U301 | Operacional de deriva cero | AD8628ARZ | [Digi-Key](https://www.digikey.com/en/products/result?keywords=AD8628ARZ) | A cotizar | 2–3 semanas | OPA333AID; MCP6V01-E/SN (D-036) | **Sí** |
| U302 | Transductor de presión de vía aérea | MPX5010DP | [Digi-Key](https://www.digikey.com/en/products/result?keywords=MPX5010DP) | A cotizar | 2–3 semanas | MPXV5010DP | **Sí** |
| U303 | Transductor de presión del reservorio | MPX5100DP | [Digi-Key](https://www.digikey.com/en/products/result?keywords=MPX5100DP) | A cotizar | 2–3 semanas | MPXV5100DP | **Sí** |
| U304 | Sensor de presión diferencial | SDP810-500Pa | [Digi-Key](https://www.digikey.com/en/products/result?keywords=SDP810-500PA) | A cotizar | 2–3 semanas | SDP800-500Pa | **Sí** |
| Celda | Celda galvánica de O2 | SGX-VOX (importada, 5 a 8 semanas) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=SGX%20oxygen%20sensor) (confirmar el modelo; si no lo tiene, distribuidor de SGX) | A cotizar | 5–8 semanas (importada) | AOX; una de repuesto | **Sí** |

#### 12.3 Válvulas y regulador E/P

| Ref. | Componente | Se compra | Precio | Plazo | Por qué ese modelo | Alternativa | Crítico |
|---|---|---|---|---|---|
| Y201, Y202 (V_O2, V_AIRE) | Solenoide 2/2 NC de acción directa, 24 V CC. Uso con O2: **supuesto** (el catálogo no lo lista; R8-08) | **SMC VX214BAA**: versión "para vacío medio" (VX2□4), que el catálogo da también para uso con presión y con aire (nota *2). Se elige esa variante por su cuerpo de latón C37 (D-055): la VX210, para aire, tiene cuerpo de aluminio o de resina; G1/8, orificio de 3 mm, latón C37, juntas FKM, **sin aceite de fábrica** ("desengrase y lavado de las piezas en contacto con el fluido", pág. 35), fuga ≤ 10⁻⁶ Pa·m³/s, 0–0,6 MPa, bobina de 24 V CC con cable (código A, tensión estándar), 4,5 W. **En plaza:** Seler (distribuidor exclusivo de SMC), por cotización. **Confirmar con Seler:** precio y plazo. [catálogo SMC VX21/22/23](https://static.smc.eu/pdf/VX21-22-23-D_EU.pdf), págs. 3, 10 y 11; copia en `datasheets/SMC_VX21-22-23_catalogo.pdf` | A cotizar | 1–4 semanas (Seler; si no hay stock, importación de SMC) | Se consigue en plaza y tiene hoja completa. Su C = 1,05 dm³/(s·bar) y b = 0,68 (pág. 10): en serie con el oído de 1,70 mm, la línea entrega como mucho 0,1 % menos que en el banco (D-059, `fase8_esquema_neumatico.md` 2.1). Los 0,6 MPa cubren el regulador (2,5 bar) y, si el regulador falla abierto, la red del hospital (4,5 bar). La bobina de 24 V se alimenta de PS103 (24 V ± 1 %, 4.1). "Sin aceite" no es "limpia para O2": se inspecciona y, si hace falta, se limpia con PL-O2-01 (`fase8_esquema_neumatico.md` 3.3 y 4). **El catálogo no lista el O2 entre los fluidos aplicables** ("Air, Water, Oil, Steam" y vacío medio, pág. 1). El uso con hasta 100 % de O2 es un **supuesto** apoyado en los materiales (latón y FKM) y en PL-O2-01. **Preguntar a Seler** si SMC tiene una versión para O2 | **Bürkert 6013, versión analítica de 24 V CC, art. 137828**: G1/8, 2,5 mm, 0–10 bar, latón y FKM, sin aceite ni grasa (DS6013, pág. 20); kv 0,16, pierde hasta 3,9 %. Su bobina es de **8 W** (DS6013, pág. 20), no de 4,5 W: con el E/P también en PS103 (26/11), dos abiertas a la vez llevan PS103 al 85 % y las tres, al 116 %, por encima de su corriente nominal. Si se usara, PS103 pasaría a la SD-50A-24. En el presupuesto, 0,85 × 8 / 0,75 = 9,1 W, apenas más que la cota de 8,8 W (4.2 y 4.3; R8-16). Declara "neutral gases", no O2. El conector se pide aparte (tipo 2518). En plaza por Temac, por cotización; afuera por [Bürkert USA](https://www.burkert-usa.com/en/type/6013). [Hoja DS6013](https://www.burkert.com/en/Media/plm/DTS/DS/ds6013-standard-us-en.pdf). **Preguntar a Temac:** precio y plazo de la 137828 y del conector 2518 | **Sí** |
| Y203 (V_INSP) | Solenoide 2/2 NC de acción directa, 24 V CC, paso mayor que el orificio equivalente | **SMC VX214FAA**: misma versión, G1/4, orificio de 5 mm, latón C37, FKM, sin aceite de fábrica, 0–0,2 MPa, 24 V CC con cable (código A), 4,5 W. **En plaza:** Seler, por cotización. **Confirmar con Seler:** precio y plazo. [catálogo SMC VX21/22/23](https://static.smc.eu/pdf/VX21-22-23-D_EU.pdf), págs. 3, 10 y 11 | A cotizar | 1–4 semanas (Seler; si no hay stock, importación de SMC) | Es de acción directa: abre con 0 bar de diferencia. Su C = 2,20 dm³/(s·bar) y b = 0,39 (pág. 10) dejan pasar 226 L/min solos; el conjunto se completa con una restricción OR3 de 2,85 mm (D-053). Los 0,2 MPa casi duplican los 1,033 bar del reservorio en la peor falla (línea trabada y RV1 en +5 %, D-063; hasta el 20/11, 0,975 bar). Usa la misma bobina (tamaño 1) que Y201 e Y202: un solo repuesto. La VX224 de 4 mm también sirve, pero gasta 7 W | **Bürkert 6013, versión analítica de 24 V CC, art. 137832**: G1/4, 4 mm, 0–1,5 bar, latón y FKM, sin aceite ni grasa (DS6013, pág. 20); kv 0,30, con OR3 de 3,35 mm. Bobina de 8 W (ver Y201). Conector aparte (tipo 2518). En plaza por Temac, por cotización; afuera por Bürkert USA. **Preguntar a Temac:** precio y plazo de la 137832 y del conector 2518 | **Sí** |
| U203 | Regulador electrónico de presión con lazo interno, mando 0–10 V | **Marsh Bellofram MD3100** (línea médica de la familia T3110), a [Marsh Medical](https://marsh-medical.com) (Newell, Virginia Occidental, EE. UU.) por cotización: customerRFQ@marshbellofram.com. Código según la tabla del T3110: **1 0 T E 0 W 040 D 0 0 00** + **versión de falla hacia abajo** (especial, se pide aparte). [Ficha MD3100](https://damapi.marshbellofram.com/uploads/MD_3100_Medical_Battle_Card_8_26_24_f65485ae9a.pdf) y [hoja T3110/T3120](https://zoro.com/static/cms/enhanced_pdf/Bellofram%20Corp%20dba%20Marsh%20Bellofram%20ATC%20Diversified_T3110xxT3120xxSpecxxSheetxxdd54761076xx79f910.pdf), copias en `datasheets/MarshBellofram_MD3100.pdf` y `datasheets/MarshBellofram_T3110_T3120.pdf` | A cotizar | 4–8 semanas (versión especial de fábrica: falla hacia abajo) | En Digi-Key no hay ninguno de rango bajo. Desde el 26/11 se pide en la versión estándar de 15–24 V CC y se alimenta de +V_VALV (PS103 en 23,5 V), sin fuente extra; hasta entonces se pedía con la opción de 12 V CC, alimentada del bus. Su entrada de 10 kΩ es la que supone el circuito. Con 0–40 inH2O, la orden 255 sigue dando 75 cmH2O sin tocar la ganancia. Con la versión de falla hacia abajo, un corte total ventea el piloto. Exactitud ±0,5 % FS, con llenado y venteo de 35 L/min. Es de línea médica y se puede pedir limpio para O2 | Clippard Cordis CPC-CFE-BB-AP0.00P2.00 ([clippard.com](https://www.clippard.com/link/cordis); ±0,9 cmH2O y 15–24 V, que +V_VALV ahora da, pero necesita un venteo aparte); SMC ITV0010 por Seler (12–15 V, pero ±10 cmH2O) | **Sí** |

El código sale de la tabla de pedido del T3110 (la ficha del MD3100 no trae tabla, así que Marsh tiene que confirmarlo):
- **1** (un lazo) **0** **T** (salida lógica TTL) **E** (mando 0–10 V);
- **0 W 040**: de 0 a 40 pulgadas de columna de agua, es decir 0–101,6 cmH2O;
- **D** (bandeja DIN) **0** (1/8 NPT) **0** (conector) **00** (sin opciones: alimentación estándar de 15–24 V CC; hasta el 25/11 se pedía **14**, la opción de 12 V CC);
- versión de falla hacia abajo: la hoja dice que las unidades estándar mantienen la presión sin energía y que hay versiones especiales que fallan hacia arriba o hacia abajo. No le da código.

No publica precio ni plazo. El T3110 de 0–5 psig figura como discontinuado en Zoro, así que la compra es por cotización.

#### 12.4 Lo que implica el MD3100

**Ya resuelto en el esquema (19/11):**
- **Valor y nota** de U203 en la hoja de control.
- **Masa única.** El MD3100 tiene un solo borne de masa para la alimentación y el mando. El borne COM del símbolo pasó de GND a GNDPWR, así que los dos van a GNDPWR, con un cable propio hasta la estrella. El mando queda referido a esa masa. El error es la caída en ese cable: 250 mA × ~36 mΩ (1 m de 0,5 mm², **supuesto**) ≈ 9 mV → 0,09 cmH2O.
- **Escala.** Con 0–40 inH2O no cambia la ganancia: G = 1,50 sigue llevando 255 a ~75 cmH2O.
- **Consumo.** Hasta el 25/11, 3,45 W como máximo del bus, dentro de los ≤ 4 W del presupuesto.
- **Alimentación (26/11, a pedido de Santiago).** Versión estándar de 15–24 V CC, desde +V_VALV, con PS103 ajustada a 23,5 V (4.1). Toma hasta 7,8 W del bus a través de PS103: el presupuesto pasa a ≤ 8 W (4.2) y la autonomía se rehízo en 4.3.

**Va en el esquema neumático:**
- **Presión de entrada ≤ 20 psig (1,4 bar)** para salidas de hasta 5 psig (tabla de la hoja). La alimentación del piloto, desde la línea de aire, necesita un reductor a ~1 bar.
- **Estado sin energía.** Con la versión de falla hacia abajo no hace falta un venteo aparte. Si Marsh no la ofreciera para este rango, haría falta una solenoide 2/2 normalmente abierta o un orificio de purga en la línea piloto.

**A confirmar con Marsh Medical:**
1. Si el ±0,5 % es del rango calibrado (±0,5 cmH2O) o del sensor. Con un sensor de 5 psig serían ±1,8 cmH2O.
2. El tiempo de respuesta, que la hoja no da (**supuesto**: ≤ 30 ms, como modela el banco).
3. Si los 250 mA máximos valen también con 23,5 V, porque la hoja no dice con qué tensión (**supuesto**). Hasta el 25/11 este punto era si la opción de 12 V admitía el bus de 9,5 a 13,8 V; con la versión estándar en +V_VALV, ese supuesto ya no hace falta.
4. El código de la versión de falla hacia abajo, el precio, el plazo y la versión limpia para O2.

#### 12.5 Protecciones, conectores y pasivos

| Ref. | Componente | Se compra | Precio 19/11 | Plazo | Crítico |
|---|---|---|---|---|
| J101 + F101 | Entrada IEC C14 con portafusible 5×20 e interruptor (10 A 250 V CA), fusible T 2 A 250 V | Conector PAC405, [electronica.uy](https://www.electronica.uy/producto/componentes/cables-y-conectores/conector-chasis-c14-panel/). La tienda local solo muestra fusibles rápidos, así que el fusible T 2 A se compra en [Digi-Key](https://www.digikey.com/en/products/result?keywords=fuse%205x20%202A%20time%20lag) | $180 | 1–3 días (el fusible T, 2–3 semanas) | No |
| F102 | Fusible automotriz 7,5 A y portafusible | [Digi-Key](https://www.digikey.com/en/products/result?keywords=ATO%207.5A%20fuse) (no se encontró en las tres tiendas) | A cotizar | 2–3 semanas | No |
| F103, F104 | Fusibles 5×20: 3,15 A lento (F103, delante de PS103) y 4 A lento (F104, delante de PS102). Lentos por la corriente de arranque de los convertidores, que la hoja SD-25 no da (**supuesto**) | Portafusible de chasis MF-528, [electronica.uy](https://www.electronica.uy/producto/componentes/elementos-de-proteccion/fusibles/portafusible-chasis-5x20mm-mf-528/). Fusibles en [Digi-Key](https://www.digikey.com/en/products/result?keywords=fuse%205x20%203.15A%20slow) (la tienda local no muestra 3,15 A ni lentos) | A cotizar | 2–3 semanas | No |
| SW101 | Interruptor de encendido **DPST de señal** (dos polos; corta ~5 mA y 0,13 mA a ≤ 14 V CC). Desde el 20/11 ya no lleva la corriente del bus (7.7) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=DPST%20toggle%20switch%20panel) | A cotizar | 2–3 semanas | No |
| FB301, FB302 | Ferrita 600 Ω a 100 MHz | [Digi-Key](https://www.digikey.com/en/products/result?keywords=ferrite%20bead%20600%20ohm%20100MHz) | A cotizar | 2–3 semanas | No |
| J301–J303 | Jack de 3,5 mm, plug y cable apantallado de 3 conductores | Jack y plug en la [categoría jack de electronica.uy](https://www.electronica.uy/categoria-producto/componentes/cables-y-conectores/jack/); los que aparecieron son aéreos, falta uno de panel. Cable en [Digi-Key](https://www.digikey.com/en/products/result?keywords=shielded%20cable%203%20conductor) | A cotizar | 1–3 días (el cable, 2–3 semanas) | No |
| R2181, R2182, C206 | Divisor de +V_VALV a D12: 100 kΩ 1 %, 22 kΩ 1 %, 100 nF X7R (7.6) | Igual que los demás pasivos | A cotizar | 1–3 días | No |
| C105 | Arranque suave de Q101: 2,2 µF, **film de poliéster, ≥ 50 V** (no cerámico X7R: pierde capacidad con 14 V de continua) (7.7) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=2.2uF%2063V%20film%20capacitor). Agregado el 20/11; no se buscó en plaza | A cotizar | 2–3 semanas | No: sin él, el equipo enciende igual, pero con un pico que puede disparar la protección de la PSC-100A |
| R101–R104, C104 | Apagado suave: 100 kΩ, 4,7 kΩ, 1 kΩ y 1 MΩ al 1 %, 1 µF X7R (7.7) | Igual que los demás pasivos | A cotizar | 1–3 días | No |
| R2191, R2192, C207 | Entrada de SW101 a D11: 1 kΩ, 10 kΩ, 100 nF X7R (7.7) | Igual que los demás pasivos | A cotizar | 1–3 días | No |
| Pasivos | R al 1 % donde se indica, C cerámicos X7R | [Resistivos de electronica.uy](https://www.electronica.uy/categoria-producto/componentes/resistivos/); lo que falte, Digi-Key | A cotizar | 1–3 días | No |

**Fuera de esta lista.** La RPi 4 y su pantalla van en la lista del módulo de procesamiento. La neumática de las líneas (reductores, filtros, antirretorno, oídos, reservorio) va en la lista del esquema neumático.

---

## 13. Decisiones

En `Diseño/registro_decisiones_ia.md`. D-040 a D-049 están en estado **Vigente** (confirmadas por Santiago el 19/11/2026); D-060 a D-062, del 20/11, también (confirmadas el 20/11/2026):

| Decisión | Tema |
|---|---|
| D-040 | Sistema de 12 V con bus de 13,8 V; solenoides de 24 V CC con PS103 (revisada el 20/11); E/P también en +V_VALV, con PS103 en 23,5 V (revisada el 26/11) |
| D-041 | Etapas de las válvulas on/off: IRLZ44N, 330 Ω, 100 kΩ, UF4007 |
| D-042 | Fuente PSC-100A-C con UPS y batería VRLA de 12 V 9 Ah |
| D-043 | L7809 delante de VIN del Uno |
| D-044 | Piloto: regulador E/P, PWM de timer2 a 31,37 kHz en D3, filtro de 2 polos y LM358B |
| D-045 | Red presente por el contacto AC OK en D2; batería en A3 |
| D-046 | Masa en estrella y RPi con DC/DC aislado; lado de la RPi en GND_RPI, unido por NT401 (20/11) |
| D-047 | Buzzer de falla: módulo activo de 5 V con pull-up que lo hace sonar en reset |
| D-048 | Enlace por D8/D9 con conversor BSS138 |
| D-049 | Alarma clínica con PWM de la RPi, AO3400A y parlante |
| D-060 | Apagado suave: SW101 como señal a D11, Q101 IRF4905 en el bus y retención por D13 (RMVS Mon. 1b) |
| D-061 | AltSoftSerial en D8/D9; SoftwareSerial descartado salvo prueba en el banco (precisa D-048). Revisada el 27/11: UART temporizada propia a 19200 baudios |
| D-062 | Buzzer de falla continuo después de un watchdog: el firmware no lo apaga (precisa D-047) |

---

## 14. Referencias (en `Diseño/datasheets/`)

1. Mean Well. *PSC-100 series* (también PSC-60 y ADD-55, descartadas) y *SD-25 series*.
2. Ritar. *RT1290*. Yuasa. *NP7-12* (descartada).
3. Infineon. *IRLZ44N* e *IRF4905PbF* (rev. 2.1, 2026-04-08; descargada de infineon.com el 20/11/2026). Vishay. *UF4007*. onsemi. *BSS138*, *1N5817–1N5819*, *1N914/1N4148*, *MC7800*. STMicroelectronics. *L78* (L7809C). Analog Devices. *AD8628/AD8629/AD8630*.
4. Texas Instruments. *LM358, LM358B* y *OPA2171*.
5. Alpha & Omega. *AO3400A*.
6. Arduino. *UNO R3* (hoja de datos y esquemático). Atmel. *ATmega328P Automotive*.
7. Raspberry Pi. *Raspberry Pi 4 Model B datasheet*, rel. 1.1.
8. Sensores: ver `fase8_diseno.md`, sección 9.
9. MHRA. *RMVS001* v4.0 (Elec. 2c). IEC 60601-1-8 (patrones de alarma), citada por la consigna.
10. electronica.uy: páginas del módulo buzzer activo KY-012 (MK0077) y del parlante de 40 mm 8 Ω 0,5 W (A3246), consultadas el 19/11/2026.
11. Marsh Medical. *MD3100 Analog Electronic Regulator* (rev. 06.28.24). Marsh Bellofram. *Type 3110 / Type 3120 Analog Circuit-Card Regulators*. Clippard. *Cordis CPC Pressure Controller* (TDS CPC-01, alternativa).
12. SMC. *Direct Operated 2 Port Solenoid Valve Series VX21/22/23*, catálogo VX21-22-23-D (smc.eu, descargado el 20/11/2026; copia en `datasheets/SMC_VX21-22-23_catalogo.pdf`): válvulas elegidas (12.3). Alternativa: Bürkert. *Type 6013, Plunger valve 2/2-way direct-acting*, hoja DS6013, edición 2023-05 (copia en `datasheets/`). Las hojas DS8713 y DS8746 que se citaban antes son de los controladores de caudal másico 8713 y 8746, no de la 6013. Las versiones de 12 V CC (228954, 125305), su precio y su disponibilidad salen de las fichas de Tameson y de Bürkert USA, vistas por buscador el 20/11/2026 (Tameson no deja leer sus páginas en forma automática). Las tiendas y distribuidores de la lista de materiales se consultaron el 19/11/2026.
