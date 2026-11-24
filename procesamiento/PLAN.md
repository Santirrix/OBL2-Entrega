# Plan del carril de procesamiento (Raspberry Pi)

Responsable: Mateo · 24/11/2026

Fuentes:
- `Fase1_para_carril_procesamiento.pdf` (Santiago, 23/11).
- Banco: `banco_lib/protocolo.py` y `comparar_logs.py`.
- Firmware de Agustina en `origin/firmware/fase4-control`.

## Estado (24/11/2026)

| Fase | Estado | Archivos |
|---|---|---|
| F1 Protocolo | ✅ | `protocolo.py` |
| F2 Datos simulados (Arduino falso A) | ✅ | `enlace.py`, `arduino_falso.py` |
| F3 Log | ✅ Pasa `comparar_logs.py` | `registro.py` |
| F4 Lógica de pantalla (PDF, secciones 1–5) | ✅ | `parametros.py`, `calculos.py`, `alarmas.py` |
| F5 Interfaz | ✅ Pantalla de 800×480 mínimo | `interfaz.py` |
| F6 Enlace real y envío de cambios | ⛔ Falta acordar el protocolo | Propuesta en `PROTOCOLO_RPI.md` |
| F7 Sonido | ✅ Patrones IEC (confirmar con la norma) | `sonido.py` |
| F7 Apagado suave | ⛔ Necesita el aviso del control | `PROTOCOLO_RPI.md` |
| Arduino falso B (firmware real) | ⛔ Cuando Agustina tenga las fases 5 y 6 | — |
| Puesta en marcha en la RPi | 📝 Escrita, sin probar en la placa | `RASPBERRY.md` |

## 0. ¿Qué depende de Agustina y qué no?

| Tema | ¿Quién lo fija? | Estado |
|---|---|---|
| Formato de trama `$TIPO,campos*CC\n` con checksum XOR y 64 caracteres como máximo | **Manual del banco (§4)** | Fijo. El parser se puede escribir ya |
| Campos de las tramas T, R, L, E, P, D y H | **Manual del banco** | Fijo: T, R, L, E y P tienen 5, 8, 6, 3 y 7 campos. Un campo vacío significa «no disponible» |
| 11 códigos de alarma; prioridad A/M/B; estado 0 = resuelta, 1 = activa, 2 = silenciada | **Manual del banco** | Fijo |
| Formato del log de procesamiento (§9.1) | **`comparar_logs.py`** | Fijo. Cada fila es un JSONL con `fecha`, `tick`, `origen`, `tipo`, `codigo`, `estado`, `detalle` y `usuario` |
| Velocidad, biblioteca serie (Soft vs. AltSoftSerial) y pines | **Acuerdo Mateo + Agustina** | Hoy: SoftwareSerial a 38400 baudios 8N1 en D8/D9. El PDF pide AltSoftSerial |
| Qué tramas reenvía el control a la RPi | **Acuerdo** | El PDF dice que son las mismas que van al banco. **Hoy no se envía ninguna**: por D9 sale solo un ensayo de 4 bytes (`A5`, tick bajo, tick alto, XOR) |
| Tramas de la RPi al control (pedido de cambio de parámetros, confirmación o rechazo, heartbeat, FIN_VENTILACION, apagado) | **Acuerdo (fase 6)** | No existen todavía. Hay que diseñarlas juntos |
| COM_FALLA: cuándo la declara el control | **Acuerdo** | Depende del heartbeat |

**Conclusión:** el contenido de los datos ya está definido por el banco, así que se puede arrancar sin esperar. Lo que depende de Agustina es el transporte y los mensajes de vuelta de la RPi al control.

## 1. Preguntas para Agustina

1. ¿Por el enlace con la RPi reenviás exactamente las mismas tramas T, R, L, E, P y H que al banco, con el mismo formato y el mismo tick?
2. ¿Pasás a AltSoftSerial, como pide el PDF? ¿A qué velocidad? Propuesta: 38400 baudios. La carga es de ~800 B/s solo de T, y 38400 baudios da ~3840 B/s.
3. ¿Cómo se pide un cambio de parámetros desde la RPi? Propuesta: la RPi manda `$C,vt,fr,ie,peep,plim,fio2*CC` y el control responde con la P aplicada, o con un rechazo que indique qué campo se rechazó.
4. Heartbeat: ¿cada cuánto, en qué sentido y después de cuánto tiempo sin recibirlo el control declara COM_FALLA?
5. Silenciar alarmas: ¿lo hace la RPi y se lo avisa al control (estado 2), o lo decide el control?
6. Apagado suave: ¿qué mensajes se usan para «interruptor abierto», «FIN_VENTILACION confirmado» y «RPi lista para el corte»?
7. Al reconectar, ¿el control reenvía P y H para que la pantalla muestre los valores vigentes?
8. ¿Cuándo calculás tener las tramas L (fase 5)? Hasta entonces pruebo las alarmas con datos simulados.

## 2. Fases de trabajo

### F1. Núcleo del protocolo (sin dependencias)
- `protocolo.py`: armar y parsear tramas y validar el checksum. Se puede reutilizar la lógica de `banco_lib/protocolo.py`, incluido `LectorLineas`.
- Modelo de estado: parámetros vigentes, última T, último R y alarmas activas.
- Tests con tramas inválidas, campos vacíos (que se muestran como «—», nunca como 0) y basura antes del `$`.

### F2. Fuente de datos simulada (sin dependencias)
- **Reproducir los JSONL de Agustina:** en `resultados/wokwi09_*` de la rama fase4 están las tramas reales del control (registros con `tipo: "rx"`), así que sirven como datos de prueba reales.
- Interfaz `Fuente` con dos implementaciones: `FuenteReplay`, que lee un JSONL, y `FuenteSerie`, que lee de `/dev/serial0`.
- Generador de tramas L de mentira mientras no exista la fase 5.

### F3. Log de procesamiento (sin dependencias)
- Un JSONL por sesión que cumpla §9.1 y pase `comparar_logs.py`.
- **Alarmas:** se registran con el tick exacto de la trama L.
- **Cambios de parámetros:** `tipo: "usuario"`, `codigo: "CAMBIO_PARAMETRO"`. En `detalle` van talla, sexo, peso predicho, Vt sugerido, Vt aceptado y la confirmación de Plím > 35.
- Fecha en ISO 8601. La RPi tiene que tener la hora sincronizada.

### F4. Lógica de la pantalla (sin dependencias)
- Validar rango y paso de los 6 parámetros. El I:E se muestra como 1:1 … 1:3.
- Confirmación extra para Plím > 35. Aviso de «Plím limitando» mientras PAW_ALTA esté activa.
- Vt sugerido por peso predicho: 6 mL/kg, redondeado a 10 mL y acotado a 100–600 mL.
- Driving pressure (se resalta si pasa de 15) y consumo de O2 (se resalta si pasa de 6 L/min). No se calculan con datos vacíos.
- **No se generan alarmas propias.**

### F5. Interfaz gráfica
- Curvas de paw, flujo y volumen, con una ventana de al menos 10 s.
- Fila de parámetros, panel de alarmas por prioridad y valores de la trama R.
- Tecnología: a definir (PyQt/pyqtgraph, Tkinter o una página web local).

### F6. Enlace real (depende de Agustina)
- Configurar la UART de la Pi: `enable_uart=1`, `dtoverlay=disable-bt` y GPIO14/15.
- Implementar los mensajes acordados en la sección 1: cambio de parámetros, heartbeat y COM_FALLA.
- Probar con el Uno, el conversor de nivel BSS138 y el banco corriendo a la vez. Después correr `comparar_logs.py`.

### F7. Sonido y apagado
- Alarma sonora con PWM en GPIO18, un AO3400A y un parlante de 8 Ω, con los patrones de IEC 60601-1-8 (hay que confirmarlos con la norma).
- Apagado suave: confirmar FIN_VENTILACION, cerrar el log, avisar al control y ejecutar `shutdown`.

## 3. Orden sugerido

F1 → F3 → F2 → F4 → F5 se pueden hacer ya. F6 arranca cuando se cierren las respuestas de la sección 1. F7 va al final.
