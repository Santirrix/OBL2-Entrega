# Pinout del respirador

**Arduino Uno (control) + Raspberry Pi 4 (procesamiento)** · OBL2, Opción A · GRUPO-A-C-O

Armado el 24/11/2026 cruzando:

- el esquema eléctrico de Santiago (`informe/esquema_electrico/`: netlist `conexiones_previstas.json`, ERC sin errores);
- sus PDF `Fase1_para_carril_firmware.pdf` (sección 9) y `Fase1_para_carril_procesamiento.pdf` (secciones 7 y 8), y sus simulaciones de `ltspice/esquema/`;
- el firmware de Agustina, `0.9-control-aj4` (rama `firmware/fase4-control`).

Si cambia el esquema o el firmware, este documento hay que actualizarlo.

---

## Contenido

- [Diagrama de bloques](#diagrama-de-bloques)
- [Conectores](#conectores)
- [Alimentación y masas](#alimentación-y-masas)
- [Arduino Uno](#arduino-uno)
- [Raspberry Pi 4](#raspberry-pi-4)
- [Enlace Uno ↔ RPi](#enlace-uno--rpi)
- [Qué usa hoy el firmware](#qué-usa-hoy-el-firmware)
- [Diferencias encontradas](#diferencias-encontradas)

---

## Diagrama de bloques

```mermaid
flowchart LR
    RED["J101 Red 230 VCA"] --> UPS["PS101 PSC-100A-C<br/>13,8 V UPS"]
    BAT["BT101 12 V 9 Ah"] <--> UPS
    UPS --> Q101["Q101 IRF4905<br/>encendido suave"]
    Q101 --> BUS["+13V8"]
    BUS --> REG["U101 L7809<br/>+9 V"] --> UNO["A201 Arduino Uno"]
    BUS --> PS103["PS103 SD-25A-24<br/>24 V válvulas"]
    BUS --> PS102["PS102 SD-25A-5<br/>5 V RPi"] --> RPI["J402 Raspberry Pi 4"]
    BUS --> EP["U202 LM358 + U203<br/>E/P MD3100 (piloto)"]

    SENS["O2, Paw, reservorio,<br/>flujo SDP810"] --> UNO
    UNO --> MOS["Q201–Q203 IRLZ44N"] --> VALV["Y201–Y203<br/>solenoides 24 V"]
    PS103 --> VALV
    UNO --> EP
    UNO --> BZ["BZ201 buzzer de falla"]
    UNO <--> LVL["Q401/Q402 BSS138<br/>conversor 5 V ↔ 3,3 V"] <--> J401["J401 cable 4 hilos"] <--> RPI
    RPI --> SPK["Q403 AO3400A<br/>parlante de alarma"]
```

---

## Conectores

| Ref. | Función | Pines |
|---|---|---|
| J101 | Entrada de red IEC C14 (L, N, PE) | 3 |
| J102 | 5 V al USB-C de la RPi (desde PS102) | 2 |
| J301 | Jack 3,5 mm de la celda de O2 (SGX-VOX) | 3 |
| J302 / J303 | Cable apantallado (~1,5 m) entre el amplificador de O2 y el Uno | 3 + malla |
| J401 | Cable de 4 hilos al GPIO de la RPi | 4 |
| J402 | Header GPIO de 40 pines de la Raspberry Pi 4 | 40 |

**J401, cable al GPIO de la RPi:**

| Pin J401 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Señal | +3V3 (de la RPi) | RPI_TXD | RPI_RXD | GND |
| Pin RPi | 1 | 8 (GPIO14) | 10 (GPIO15) | masa (vía NT401) |

---

## Alimentación y masas

| Riel | Origen | Alimenta | Protección |
|---|---|---|---|
| +13V8 | PS101 (UPS 13,8 V, con BT101) a través de Q101 | L7809, PS102, PS103, LM358, regulador E/P | F101 T 2 A en la red, F102 7,5 A en la batería |
| +9V | U101 L7809 | VIN del Uno | — |
| +5V | Regulador del Uno | Sensores (con ferrita FB301/FB302), buzzer, pull-ups, lado 5 V del conversor | — |
| +V_VALV (24 V) | PS103 SD-25A-24, aislado | Solenoides Y201–Y203 | F103 3,15 A lento |
| +5V_SD25 | PS102 SD-25A-5, aislado | RPi por USB-C (J102) | F104 4 A lento |
| +3V3 | Pin 1 de la RPi | Lado 3,3 V del conversor, por J401 | — |

| Masa | Qué tiene | Unión |
|---|---|---|
| GND | Uno, sensores, conversor | — |
| GNDPWR | Fuentes, válvulas, source de los IRLZ44N | NT101, punto estrella con GND |
| GND_RPI | RPi, parlante | NT401, el hilo de masa del cable J401 |

---

## Arduino Uno

### Entradas analógicas

| Pin | Red | Señal | Circuito | Conversión |
|---|---|---|---|---|
| A0 | ADC_O2 | Celda de O2 | Amplificador AD8628 junto a la celda, cable apantallado, filtro R305 470 Ω + R307 10 kΩ / C305 4,7 µF (τ = 49,2 ms) | Ganancia 63,76 (PDF). Esperable en aire: 117–170 cuentas, y SENSOR_FALLA fuera de 104–183 |
| A1 | ADC_PAW | Paw, MPX5010DP | R308 1 kΩ / C309 100 nF | `cuentas = 1023 × paw_mv / 5000`. Ratiométrico: `analogReference(DEFAULT)` |
| A2 | ADC_RES | Reservorio, MPX5100DP | R309 10 kΩ / C313 1 µF | `cuentas = 1023 × pres_mv / 5000` |
| A3 | ADC_BAT | Tensión de batería | Divisor R2171 100 kΩ / R2172 33 kΩ, C205 100 nF | `V_bat = cuentas × 5 / 1023 × 4,03` |

### I2C

| Pin | Red | Señal | Notas |
|---|---|---|---|
| A4 (SDA) | I2C_SDA | SDP810-500Pa (flujo) | Pull-up R310 4,7 kΩ a +5V. Pines I2C fijos del Uno |
| A5 (SCL) | I2C_SCL | SDP810-500Pa | Pull-up R311 4,7 kΩ a +5V. Modo continuo, una lectura por tick |

### Entradas digitales

| Pin | Red | Señal | Circuito | Lógica |
|---|---|---|---|---|
| D2 | RED_PRESENTE | ACOK de la UPS (red presente) | Pull-up R2151 1 kΩ a +5V, R2152 10 kΩ en serie, C204 100 nF | `din bit 0 = !digitalRead(2)`. `INPUT` sin pull-up interno. Exigir 1 s estable |
| D11 | APAG_SENS_IN | Interruptor de encendido SW101, polo B | Pull-up R2191 1 kΩ a +5V, R2192 10 kΩ, C207 100 nF | **Bajo = encendido.** `INPUT` sin pull-up interno, 50 ms de antirrebote |
| D12 | VALV_OK | Riel de 24 V de las válvulas | Divisor R2181 100 kΩ / R2182 22 kΩ (24 V → 4,33 V), C206 100 nF | Alto = hay 24 V. Ignorar los primeros 3 s; falla si falta 10 ticks seguidos |

### Salidas digitales

| Pin | Red | Controla | Circuito | Lógica |
|---|---|---|---|---|
| D3 | PILOTO_PWM | Presión piloto (regulador E/P MD3100) | Filtro RC de 2 polos (10 kΩ/100 nF y 100 kΩ/10 nF) → LM358 no inversor G = 1,50 → E/P 0–10 V = 0–100 cmH2O. R2092 100 kΩ a masa | Timer2 a 31,37 kHz: `TCCR2A = _BV(COM2B1) \| _BV(WGM20)`, `TCCR2B = _BV(CS20)`, `OCR2B = piloto`. `round(P × 255 / 75)` |
| D4 | V_O2_CMD | Válvula de O2 (Y201) | R2011 330 Ω → Q201 IRLZ44N (R2012 100 kΩ a GNDPWR), flyback D201 UF4007 | Alto = abierta. Solenoide NC de 24 V |
| D5 | V_AIRE_CMD | Válvula de aire (Y202) | Ídem con Q202 / D202 | Alto = abierta. **Nunca `analogWrite`** (timer0) |
| D6 | V_INSP_CMD | Válvula inspiratoria (Y203) | Ídem con Q203 / D203 | Alto = abierta. **Nunca `analogWrite`** (timer0) |
| D7 | BUZZER_CMD | Buzzer de falla BZ201 (activo, 5 V) | R2041 330 Ω → Q204 BSS138. **Pull-up R2042 10 kΩ a +5V en la compuerta** | Alto = suena. Con el Uno en reset el pull-up lo hace sonar: el firmware lo apaga poniendo D7 en bajo |
| D13 | APAG_RET | Retención de la alimentación | R103 1 kΩ → Q102 BSS138 (R104 1 MΩ a masa) → mantiene encendido Q101 | **`OUTPUT` en alto en el `setup()`, lo antes posible.** No usarlo como LED |

### Enlace con la RPi y USB

| Pin | Red | Función | Notas |
|---|---|---|---|
| D0 / D1 | — (USB) | Serial a 250000 baudios con el banco (modo ingeniería) | Libres en el esquema; la UART por hardware es del banco |
| D8 | RX_RPI | RX desde la RPi | Conversor Q402 BSS138; pull-ups R404 4,7 kΩ a +5V y R403 4,7 kΩ a +3V3 |
| D9 | TX_RPI | TX hacia la RPi | Conversor Q401 BSS138; pull-ups R402 4,7 kΩ a +5V y R401 4,7 kΩ a +3V3 |

### Alimentación del Uno

| Pin | Red |
|---|---|
| VIN | +9V (de U101 L7809) |
| 5V | +5V (sale del regulador del Uno) |
| GND | GND (×3) |

**Libres en el esquema:** D0, D1, D10, AREF, IOREF, RESET, 3V3 y los SDA/SCL del header (duplicados de A4/A5).

**Restricciones:**

- **D3 usa el timer2:** el piloto tiene que estar en un pin del timer2 (D3 o D11), y con eso no se puede usar `tone()`.
- **D5 y D6 usan el timer0** (`millis()`): son salidas digitales, nunca `analogWrite`.
- **AltSoftSerial fija D8 (RX) y D9 (TX)** y le quita el PWM a **D10**, que por eso queda libre.
- **D2, D11 y D12 tienen pull-up o divisor externo:** van en `INPUT`, sin `INPUT_PULLUP`.
- **Watchdog:** antes de tocar el buzzer, averiguar si el reset fue del watchdog. El bootloader puede borrar MCUSR; la alternativa es una marca en `.noinit`.

---

## Raspberry Pi 4

### Pines usados del header (J402)

| Pin físico | GPIO | Red | Función | Notas |
|---|---|---|---|---|
| 1, 17 | — | +3V3 | Lado 3,3 V del conversor, por J401.1 | |
| 2, 4 | — | +5V_RPI | Alimentación del parlante, por R407 27 Ω 1 W | La RPi se alimenta por USB-C (J102), no por estos pines |
| 8 | GPIO14 | RPI_TXD | UART TXD → D8 del Uno | UART por hardware |
| 10 | GPIO15 | RPI_RXD | UART RXD ← D9 del Uno | UART por hardware |
| 12 | GPIO18 | ALARMA_PWM | PWM0 → R405 470 Ω → Q403 AO3400A (R406 100 kΩ a masa) → parlante 8 Ω 0,5 W + R407 27 Ω, flyback D401 1N5819 | Alternativa: GPIO12. Unos 143 mA con PWM al 100 % |
| 6, 9, 14, 20, 25, 30, 34, 39 | — | GND_RPI | Masa | |

**Libres:** todos los demás GPIO (2–13, 16, 17, 19–27).

**Configuración de la RPi** (en `/boot/firmware/config.txt`):

- `enable_uart=1` y `dtoverlay=disable-bt` (o `miniuart-bt`): en la Pi 4 el Bluetooth ocupa la UART de GPIO14/15. El puerto queda en `/dev/serial0`.
- PWM por hardware en GPIO18 para la alarma. Los patrones de prioridad alta, media y baja son de IEC 60601-1-8: confirmarlos con la norma.

---

## Enlace Uno ↔ RPi

```
Uno D9 (TX, 5 V) ── Q401 BSS138 ── J401.3 ── RPi pin 10 GPIO15 (RXD, 3,3 V)
Uno D8 (RX, 5 V) ── Q402 BSS138 ── J401.2 ── RPi pin 8  GPIO14 (TXD, 3,3 V)
             +5V ─ 4,7 kΩ │ 4,7 kΩ ─ +3V3 (J401.1 ← RPi pin 1)
             GND ──────────── J401.4 ── NT401 ── GND_RPI
```

| Qué | Valor |
|---|---|
| Niveles | Uno a 5 V, RPi a 3,3 V. Conversor bidireccional con BSS138, simulado en LTspice en el peor caso (VGS(th) = 1,5 V) |
| Biblioteca en el Uno | AltSoftSerial (PDF y esquema) |
| Velocidad | A definir entre firmware y procesamiento en la fase 6. Hoy, 38400 baudios 8N1 |
| Carga | Las tramas T solas son ~800 B/s (25/s × ~32 B), más R, L, E, el heartbeat y el protocolo |
| En la RPi | `enlace.tramas("/dev/serial0")` en `procesamiento/enlace.py` |

---

## Qué usa hoy el firmware

El firmware `0.9-control-aj4` funciona en **modo ingeniería**: los sensores llegan del banco en la trama S y los actuadores salen en la trama A, todo por el USB. **Todavía no usa pines físicos** fuera de estos:

| Pin | Uso en el firmware | Coincide con el esquema |
|---|---|---|
| D0 / D1 | `Serial` a 250000 baudios con el banco | ✅ |
| D8 / D9 | `SoftwareSerial` a 38400 baudios (`PIN_RX_PROCESAMIENTO`, `PIN_TX_PROCESAMIENTO`). Ensayo de carga: solo transmite 4 bytes por tick, sin recibir | ⚠️ Pines correctos, otra biblioteca |
| — | Watchdog de 2 s, causa del reset guardada desde MCUSR en `.noinit` | ✅ Es la alternativa que propone el PDF |

El resto de los pines (A0–A5, D2–D7, D11–D13) está en el esquema pero sin código: se va a usar en el modo real.

---

## Diferencias encontradas

Para avisarles a Santi y a Agustina; no se tocó nada de ellos.

1. **SoftwareSerial en lugar de AltSoftSerial.** El firmware usa `SoftwareSerial` en D8/D9. El PDF y el esquema piden AltSoftSerial, porque SoftwareSerial bloquea las interrupciones en cada byte y puede perder tramas S del banco. Los pines coinciden, así que el cambio es solo de biblioteca.
2. **Velocidad del enlace sin acordar.** El firmware usa 38400 baudios de forma provisoria, y `procesamiento/enlace.py` también. Se cierra en la fase 6.
3. **Sin mapeo de pines físicos en el firmware.** Es lo esperable en modo ingeniería, pero el modo real tiene que respetar las restricciones de arriba: timer2 en D3, D13 en alto en el `setup()` y D7 en bajo apenas arranca.
