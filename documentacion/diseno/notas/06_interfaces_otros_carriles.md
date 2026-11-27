# Interfaces con los otros carriles

Estos entregables y secciones del informe los producen firmware (fases 2 a 5) y procesamiento (fases 6 y 7) [R]. Igual terminan en el informe y en el paquete que vos cerrás. Abajo está qué exige la consigna de cada uno, para revisar que esté todo antes de la fase 9.

## Lo que das y lo que recibís

| Das | A quién | Cuándo [R] |
|---|---|---|
| `equipo.json` definitivo | Firmware | Fin de la fase 1, el 18 nov |
| Rangos, pasos y valores por defecto de los 6 parámetros | Firmware (validación de rangos) y procesamiento (fila de parámetros) | Fase 1 |
| Transferencia del acondicionamiento (ganancia y offset de la celda, y cualquier otra etapa) | Firmware (capa de sensores) | Fase 8, antes del 26 nov |
| Esquema de la adaptación de niveles 5 V ↔ 3,3 V | Procesamiento (capa física del protocolo) | Fase 8 o 6 |

| Recibís | De quién | Para |
|---|---|---|
| Procedimientos de calibración y sus resultados | Firmware, fase 3 | Entregable y sección del informe |
| Tabla de alarmas (condición, umbral, persistencia, resolución, prioridad y respuesta) | Firmware, fase 5 | Va "tal cual al informe" [R] |
| Especificación del protocolo | Procesamiento, fase 6 | Entregable y sección del informe |
| Corridas finales y logs | Firmware, fase 9 | Resultados |
| Archivos de `resultados/integracion/` | Fase 7 | Resultados de integración |
| Registro de uso de IA de cada integrante | Todos | Declaración de uso de IA |

## Lo que la fase 1 le pide al firmware

**Decisiones registradas** (detalle en `Diseño/registro_decisiones_ia.md`; todas verificadas con `Diseño/verificacion_banco.py`, que no es el firmware):

- **D-013, pausa inspiratoria:** objetivo de 150 ms, recortada a lo que quede del Ti. Si queda en menos de 50 ms, la trama R va sin meseta (`pmeseta_x10` vacío).
- **D-018 y D-027, pulsado de `vinsp` con R alta:** el Vt se reparte en **Ti − 150 ms** (la pausa del modo pulsado siempre es de 150 ms). En el modo pulsado, la corrección ciclo a ciclo usa 0,3 × la ganancia y se reinicia al cambiar de modo (supuestos).
- **D-026, corte predictivo en Plím:**
  - `vinsp` no se abre si paw + la subida del último tick abierto ≥ Plím. Reemplaza el corte reactivo con margen de 5. En la primera respiración se usa la cota del equipo, 11,1 cmH2O por tick.
  - `vinsp` nunca queda **25 ticks** cerrada durante la entrega: si la bloquea el Plím, la entrega termina; si la cierra el reparto, se fuerza un pulso.
- **D-025, rampa del piloto en la espiración:** piloto = max(PEEP, paw − 7,5 cmH2O) en cada tick (limita la válvula a ~90 L/min). Si `dp` satura en la espiración, `vte_ml` va vacío en la trama R.
- **D-022, reservorio:** reponer siempre que p < 0,8 bar, también durante la inspiración, y cerrar en el tick en que pasa 0,8. El 0,6 bar ya **no** es criterio de alarma (D-028).
- **D-028, falla de gas:**
  - Con `vinsp` cerrada y una sola línea abierta, la subida del reservorio por tick se compara con la de la calibración de esa línea.
  - **< 70 %:** `GAS_FALLA`, y la línea se sigue usando. **< 30 %:** se bloquea y se ventila con la otra. **≥ 90 %:** vuelve a normal. Cada cambio pide 2 mediciones seguidas.
  - La línea que no se usó en 30 s se abre 1 tick para sondearla.
  - Con `GAS_FALLA` activa se suprimen `FIO2_ALTA` y `FIO2_BAJA`.
- **D-029, `PAW_ALTA`:** se activa cuando el corte por Plím actúa en 2 respiraciones seguidas, y se resuelve tras 2 sin corte. Incluye la prueba ocluida de RMVS App. B.
- **D-067, alarmas de desconexión y supresión** (confirmada el 23/11, RF-07; antes "a coordinar"): el banco acepta solo `GAS_FALLA` en `caida_aire` y solo `PAW_ALTA` en `aumento_r`, y nunca espera `PEEP_BAJA` ni `APNEA`, que la consigna pide como alarmas mínimas.
  - La desconexión y la fuga grande se avisan con `PAW_BAJA` (RMVS Mon 1d: "equivalent to disconnection alarm").
  - `PEEP_BAJA` si la PEEP medida queda < PEEP − 3 cmH2O en 2 respiraciones seguidas, suprimida mientras `PAW_BAJA` esté activa; `APNEA` si el volumen inspirado medido queda < 50 mL en 2 respiraciones seguidas (**supuestos**; corregido el 23/11: la versión del 20/11 las dejaba sin usar, lo que contradice la consigna pp. 5–6). Con el controlador mínimo, 0 activaciones en la grilla, en los eventos y en las desconexiones.
  - Con `PAW_BAJA` activa se suprimen `VT_BAJO` y `VT_ALTO`; con `PAW_ALTA` activa, `VT_BAJO`; con `GAS_FALLA` activa, `FIO2_*`.
- **D-068, detector de desconexión** (confirmada el 23/11): `PAW_BAJA` si paw < PEEP − 3 cmH2O durante 50 ticks seguidos con `vinsp` cerrada, o si el pico de la inspiración queda < PEEP + 3. Se resuelve tras 2 respiraciones sin la condición. Después de un cambio de PEEP, durante 2 respiraciones se usa la menor de las dos (**supuestos**). Con `verificacion_banco.py --desconexion`: 480 de 480 detectadas en 0,50–2,00 s (con la compensación de D-069) y resueltas; 0 falsas en la grilla y en los otros eventos.
- **D-069, compensación de PEEP** (Vigente, elegida por Santiago el 23/11; antes era un incumplimiento declarado): en la pausa y en la espiración, si paw cae por debajo de PEEP − 2 cmH2O y bajando rápido (más de 0,5 cmH2O en 5 ticks), V_INSP se abre de a 1 tick cada vez que paw < PEEP − 1, nunca dos ticks seguidos (≤ 50 %). No después de una respiración que no sostuvo la presión (desconexión). 3 respiraciones compensadas seguidas → `PAW_BAJA`. `vte_ml` vacío en una espiración compensada. Umbrales **supuestos**. Con `verificacion_banco.py --aspiracion`, la PEEP no baja de 6,72 cmH2O en la aspiración cerrada de RMVS App. B. Costo: mientras compensa, el banco junta respiraciones (solo en desconexión y fugas grandes; 0 pulsos en ventilación normal).

**Nota sin decisión registrada: resolución del Vt por el tick de 10 ms** (`Diseño/verificacion_banco.py --vt400`, controlador mínimo sobre el simulador del banco, grilla genérica):

- Con el orificio de 2,75 mm el flujo es de 85–97 L/min, así que **un tick de `vinsp` son 14–16 mL**. Solo la cuantización ya da ±7–8 mL, y RMVS Vent 7a pide 400 ± 10 mL. Quedan 2–3 mL para todo lo demás.
- Con Vt 400 en la grilla, el controlador mínimo deja ~91 % de los ciclos dentro de ±10 mL; el peor queda en 17,2 mL, en un ciclo pulsado.
- Lo que más mejoró en esa prueba:
  - **integrar el flujo con trapecios** en lugar de rectángulos: en toda la grilla el error máximo es de 22,7 mL con trapecios y 30,9 con rectángulos;
  - **cerrar `vinsp` con predicción de medio tick** (cerrar si el volumen medido + ½·Q·10 ms alcanza el objetivo);
  - **corrección ciclo a ciclo con ganancia menor que 1** en el modo pulsado (0,3; D-027).
- El manual del banco (§3.4) pide evaluar en el informe el efecto de la resolución de 10 ms sobre la exactitud del volumen entregado.
- Son sugerencias de la prueba; el diseño del control es del carril de firmware.

## Lo que la fase 8 le pide al firmware

Detalle en `Diseño/fase8_diseno.md`, sección 5, y en D-034, D-035, D-037, D-038 y D-039. Reemplaza la ganancia provisional de la fase 2; después hay que recalibrar la celda.

**Se lo pasé al carril el 17/11** en la sección 8 de `Fase1_para_carril_firmware.pdf`, con el porqué de cada punto. Falta su confirmación y las cuentas de la nueva calibración de O2.

| Señal | Capa de sensores en modo ingeniería | Para los dos modos |
|---|---|---|
| O2 | `V_celda = o2_uv · 10⁻⁶` → pasabajos de 1er orden con **τ = 49,2 ms** (por tick, α = 0,184) → `cuentas = round(1023 · 63,76 · V / 5)`, recortado a 0–1023 | Aplicarle a Paw la misma réplica del RC y después `FiO2 = lectura · 1013,25 / (1013,25 + Paw[hPa])`. Calibración en dos puntos por celda. `SENSOR_FALLA` si en aire da menos de ~104 cuentas (8 mV) o más de ~183 (14 mV) |
| Paw | `cuentas = round(1023 · paw_mv / 5000)` | Cero calibrado. Convertir al final del tick; como mucho 2 a 4 conversiones, sin promediar el tick entero (el promedio agrega 5 ms ≈ 5,5 cmH2O de error con la rampa de 11,1 cmH2O/tick) |
| Reservorio | `cuentas = round(1023 · pres_mv / 5000)` | Cero calibrado; el filtro de la pendiente, en el firmware |
| Flujo | Cuentas del SDP tal cual | Una lectura por tick (modo "average till read") |

- En el hardware real, el Arduino se alimenta por Vin: la celda no es ratiométrica (D-035).
- **Corrección:** el τ de la celda es 49,2 ms, no ~47 ms como se había dicho antes.

**Lo que el esquema eléctrico le pide al firmware** (detalle en `Diseño/fase8_esquema_electrico.md` 10; agregado el 20/11 por la revisión de la fase 8). Incluido en las secciones 8 (seguridad y apagado) y 9 (pines, **como sugerencia**: si el carril quiere otros, se ajusta el esquema) de `Fase1_para_carril_firmware.pdf`, actualizado el 23/11 (RF-05); falta mandarlo y la confirmación de lectura del carril:
- **AltSoftSerial** en D8/D9 para el enlace con la RPi (D-061). SoftwareSerial bloquea las interrupciones durante cada byte y haría perder bytes de las tramas `S` del banco a 250 000 baudios.
- **Buzzer después del watchdog** (D-062): averiguar la causa del reset antes de tocar D7; si fue el watchdog, dejar D7 en alto (pitido continuo, consigna p. 8) y mandar `E` `WATCHDOG`. El cargador de arranque puede borrar MCUSR: se propone una marca `.noinit` escrita en la interrupción del watchdog.
- **Apagado suave** (D-060): D13 en alto en el `setup()` (retención de la alimentación; la de C104 dura como mínimo 1,2 s); D11 = SW101 (bajo = encendido). En ventilación obligatoria, al abrir SW101 se sigue ventilando con el buzzer y el aviso a la RPi, y se corta recién después de `FIN_VENTILACION`. En modo ingeniería, SW101 se da siempre cerrado.
- **V_INSP trabada abierta** (D-065, 20/11): si Paw supera Plím + 2 cmH2O durante 3 ticks con V_INSP mandada a cerrar, piloto en 0, V_O2 y V_AIRE cerradas, `PAW_ALTA`, buzzer de falla y `E` `OTRO` (`VINSP_TRABADA`). Umbral y ticks son **supuestos**.
- **`equipo.json` cambió el 20/11** (D-063, D-064): `alivio_reservorio_bar` 0,865 (antes 0,85) y `alivio_circuito_cmh2o` 76 (antes 78). Está actualizado en `OBL2 - Entrega/equipo.json` y en las dos copias de `banco_pruebas/` (20/11).
- Lo que ya estaba: D2 invertido y filtrado, timer2 a 31,37 kHz en D3, D12 (riel de 24 V), A3 (batería) y la calibración de 2 puntos del piloto.

## Calibraciones (fase 3, carril firmware)

**Consigna** [C p.7, p.12]:

- **Sensor de flujo**: procedimiento con una **jeringa de calibración de 1 L** que incluya el **ajuste de cero**, la **obtención de la curva del sensor** y la **verificación del volumen integrado**, con un **criterio de aceptación definido**.
- **Celda de O2**: procedimiento de calibración con un **criterio de aceptación definido**.
- **Flujo por línea del mezclador**: un procedimiento para determinar el flujo real de cada línea **a partir de la velocidad de llenado del reservorio**, medida con su transductor. El control usa esos valores en el cálculo de la mezcla.

**Cómo lo soporta el banco** [M §6.3; B nucleo.py]:

- `--modo jeringa`:
  - Las válvulas se ignoran, Paw queda forzada a 0 y el gas es aire al 21 %.
  - Hay **18 emboladas de 1,000 L** en medio seno, con Q = V·π/(2T)·sen(π·t/T): 3 s, 1,5 s y 1 s, × 3 repeticiones, × 2 sentidos.
  - Empiezan en t = 2 s, con pausas de 2 s.
  - **(derivado)** Los picos de flujo son unos 31, 63 y 94 L/min.
  - El informe compara el cambio de `vol_ml` de las tramas T en cada embolada contra ±1000 mL, así que **el volumen tiene que integrarse sin reiniciarse** en este modo.
- `--modo calibracion_o2`:
  - Flujo cero.
  - La celda ve 21 % de 0 a 60 s, 100 % de 60 a 150 s y 21 % de 150 a 210 s.
  - Con t90 ≈ 12 s, el informe sugiere esperar unos 30 s antes de promediar.
- Los dos modos fijan su propia duración y descartan los eventos.
- Las constantes de calibración **valen solo para el nombre de juego** con que se obtuvieron [M §6.4]. El juego de la evaluación "se informará con anticipación", sin fecha [M §6.5; R riesgo 4].

**Para revisar antes de integrarlo al informe**:

- ¿Cada procedimiento tiene un criterio de aceptación explícito y numérico?
- ¿Se probó con dos juegos de sensores distintos? [R fase 3]
- ¿El de flujo por línea usa la pendiente de la presión del reservorio, como pide la consigna?
- ¿Se compararon esos flujos con tu cálculo de la fase 1? [R]
- **En el equipo real, ¿se corrige la temperatura del gas?** (agregado el 20/11, R8-03 de `Diseño/revision_fase8.md`). Un llenado o un vaciado rápido del reservorio es casi adiabático. La cuenta isotérmica del banco [M §3.1] sobreestimaría el caudal hasta un 40 %. El método está en `Diseño/fase8_esquema_neumatico.md` 5.3: medir el exponente k = (P₀ − P_c)/(P₀ − P_eq) en el mismo registro y corregir el caudal. En el banco el reservorio es isotérmico y no hace falta.

## Protocolo control ↔ procesamiento (fase 6, carril procesamiento)

**Consigna** [C p.9-10]:

- UART por **GPIO**. La UART por hardware del Uno queda tomada por el banco, así que se usa un **puerto serie por software**, y el protocolo tiene que tener en cuenta sus limitaciones de velocidad.
- **Niveles de tensión distintos**: se debe implementar una solución.
- Trama con **encabezado, tipo de mensaje, datos y checksum**.
- Mensajes de **configuración, telemetría y alarma**.
- **Confirmación** de los parámetros recibidos.
- **Heartbeat**: si el procesamiento deja de responder, el control sigue ventilando con la última configuración válida y dispara una alarma (`COM_FALLA`, con el buzzer de falla del control en continuo [C p.8]).
- El protocolo tiene que transportar **el tick** en la telemetría, las alarmas y los eventos, para que el log del procesamiento lo incluya [M §9.1].
- En modo ingeniería, el control manda al banco **la misma** telemetría, resúmenes, alarmas y eventos que manda al procesamiento [M §4.6; C p.10].
- Riesgo 1 del roadmap: SoftwareSerial deshabilita las interrupciones durante cada byte y puede interferir con el banco a 250000 baudios. Por eso AltSoftSerial en D8/D9 (D-061).
- **Velocidad:** la elige este carril en el protocolo. Dato para elegirla: con la misma telemetría que va al banco [M §4.6], las `T` solas son ~800 B/s (25/s × ~32 B), más `R`, `L`, `E` y el heartbeat, y el límite lo pone AltSoftSerial en el Uno.
- **Alarmas (D-067):** la desconexión llega como `PAW_BAJA`; `PEEP_BAJA` y `APNEA` existen, pero el control no las manda por la misma causa que `PAW_BAJA`.

## Log del procesamiento y prueba de integración (fases 6 y 7)

**Formato** [M §9.1]: JSON Lines, con estos campos en cada línea.

| Campo | Contenido |
|---|---|
| `fecha` | ISO 8601 local con milisegundos |
| `tick` | Tick del control, o null |
| `origen` | `control` o `procesamiento` |
| `tipo` | `usuario`, `alarma` o `tecnico` |
| `codigo` | Código de alarma, código de evento técnico, o `CAMBIO_PARAMETRO` / `INICIO_VENTILACION` / `FIN_VENTILACION` / `SILENCIO_ALARMA` |
| `estado` | `activa`, `resuelta` o `silenciada` en las alarmas |
| `detalle` | Objeto |
| `usuario` | Identificación del usuario en las acciones de usuario |

**Qué verifica `comparar_logs.py`** [M §9.2; B]:

- Cada trama L tiene que aparecer en el log con el **mismo código, estado y tick**. Con el mismo código a menos de 50 ticks cuenta como discordante; si no, como faltante.
- La demora entre la activación en el control y su registro en el procesamiento. Supone relojes sincronizados.
- Cada `CAMBIO_PARAMETRO` tiene que tener una trama P dentro de 3 s, y cada P no inicial su cambio registrado.
- Sale con código 1 si hay faltantes, discordantes o errores de formato.

**Previsión para IA** (sección tuya del informe, que se apoya en esta app):

- registro estructurado de las curvas, con frecuencia de muestreo y unidades declaradas
- un punto de conexión (API) para un módulo externo
- las sugerencias nunca comandan el control [C p.11; R fase 6]
