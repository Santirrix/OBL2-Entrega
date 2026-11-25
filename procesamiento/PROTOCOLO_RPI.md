# Enlace Uno ↔ RPi: qué implementa procesamiento del contrato UART3

El contrato es el de Agustina: `protocolo-procesamiento-v3.txt`, en la raíz de la rama `firmware/clinico-0121` (firmware 0.12.1-twi). Este archivo no lo reemplaza. Dice qué parte del contrato ya cumple la RPi, dónde está en el código y qué falta.

La propuesta anterior de este archivo (texto `$...*XOR` y tramas V, Q, C, Z y F) quedó descartada. El firmware validado usa UART3 y la RPi se adaptó a él.

## Lo que ya está

| Qué | Contrato | En procesamiento |
|---|---|---|
| Transporte | D8/D9 del Uno ↔ GPIO14/15 de la RPi, 38400 baudios 8N1, conversor BSS138 | `enlace.BAUDIOS`; puerto `/dev/serial0` |
| Formato | `A6 03 TIPO`, enteros little endian, CRC16 CCITT-FALSE de todo lo anterior | `uart3.py`. Da los mismos bytes que `protocolo_procesamiento.py` de Agustina: `test_uart3.py` lo compara contra su rama |
| Telemetría | T, R, L, E y P del banco dentro de tramas D | Se leen con el parser del banco: mismos campos, y vacío = no disponible |
| Estado | S cada 500 ms: id, revisión, alarmas, los seis parámetros y estado del equipo | La pantalla toma los parámetros aplicados del S, de K/N y de P |
| Latido | Un B por cada S, con el id y el CRC de ese S. Sin latidos por 1,5 s → COM_FALLA | `enlace.tramas()` lo manda apenas llega el S, sin depender de la pantalla |
| Cambio de parámetros | C con los seis valores contra un S reciente → K (aceptado) o N (rechazado). Si falta la respuesta, se reenvía la misma C. 3 s sin respuesta = resultado desconocido | `enlace.Cambios`. La pantalla registra `CAMBIO_PARAMETRO` solo con K; si no, `CAMBIO_NO_CONFIRMADO` y un aviso |
| Versión | En modo clínico: `E OTRO "CLINICO_10MS 0.12.1-twi"` al arrancar | Se muestra en la línea de estado |
| Tramas dañadas | Se descartan y se cuentan | Cada tramo descartado queda en el log como `TRAMA_INVALIDA` |

Para probar sin el Uno, `arduino_falso.py` habla UART3 como el firmware: repite una corrida grabada dentro de tramas D, manda un S cada 500 ms y contesta las C como `enlace_procesamiento.cpp`. No simula COM_FALLA ni cuenta latidos.

## Lo que falta

1. **Probar con el Uno real**, primero en Wokwi y después en la placa con el conversor, viendo que no aparezca COM_FALLA y que un cambio vuelva con K.
2. **Apagado (Q y F).** Q confirma el apagado seguro y F confirma FIN_VENTILACION, siempre contra un S vigente con los bits 3 y 4 del estado del equipo. Antes de Q, la RPi cierra el registro y prepara el apagado del sistema operativo. Falta la pantalla de confirmación del operador y el `shutdown`.
3. **Silencio.** El control manda las alarmas L solo como activa (1) o resuelta (0). Falta acordar con Agustina cómo silencia la RPi su propio parlante sin resolver la alarma ni apagar el buzzer del Uno. Hoy la pantalla solo reconoce el estado 2, que el firmware no manda.
4. **Reconexión.** La máscara de alarmas del S dice cuáles están activas al reconectar, pero no trae prioridad, valores ni el historial. Falta mostrarlas y dejar en el log que falta el historial, sin inventar tramas L.
5. **Estado del equipo.** Falta mostrar los bits del S: watchdog, VINSP trabada, rail de válvulas, fallo temporal (bit 6 en modo clínico), pérdida de cola, etc. También falta separar «hay enlace» de «hay medidas»: el S llega aunque no haya T ni R.
