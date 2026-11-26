# Enlace Uno ↔ RPi: qué implementa procesamiento del contrato UART3

El contrato es el de Agustina: `protocolo-procesamiento-v3.txt`, en la raíz de la rama `firmware/clinico-0121` (firmware 0.12.4-vol). Este archivo no lo reemplaza. Dice qué parte del contrato ya cumple la RPi, dónde está en el código y qué falta.

La propuesta anterior de este archivo (texto `$...*XOR` y tramas V, Q, C, Z y F) quedó descartada. El firmware validado usa UART3 y la RPi se adaptó a él.

## Lo que ya está

| Qué | Contrato | En procesamiento |
|---|---|---|
| Transporte | D8/D9 del Uno ↔ GPIO14/15 de la RPi, 38400 baudios 8N1, conversor BSS138 | `enlace.BAUDIOS`; puerto `/dev/serial0` |
| Formato | `A6 03 TIPO`, enteros little endian, CRC16 CCITT-FALSE de todo lo anterior | `uart3.py`. Da los mismos bytes que `protocolo_procesamiento.py` de Agustina: `test_uart3.py` lo compara contra su rama |
| Telemetría | T, R, L, E y P del banco dentro de tramas D, con cuerpos de hasta 63 bytes | Se validan como en el banco (mismos campos; vacío = no disponible), pero sin su límite de 64 caracteres |
| Estado | S cada 500 ms: id, revisión, alarmas, los seis parámetros y estado del equipo | La pantalla toma los parámetros aplicados del S, de K/N y de P |
| Latido | Un B por cada S, con el id y el CRC de ese S. Sin latidos por 1,5 s → COM_FALLA | `enlace.tramas()` lo manda apenas llega el S, sin depender de la pantalla |
| Cambio de parámetros | C con los seis valores contra un S reciente, después de 3 latidos seguidos → K (aceptado) o N (rechazado). Si falta la respuesta, se reenvía la misma C. 3 s sin respuesta = resultado desconocido | `enlace.Cambios`. La pantalla registra `CAMBIO_PARAMETRO` solo con K; si no, `CAMBIO_NO_CONFIRMADO` y un aviso. Una N a una C reenviada se avisa como «pudo llegar tarde» |
| Recuperación | La máscara de alarmas del S recupera las activas al reconectar | `Alarmas.con_mascara`: corrige si no coincide en 4 S seguidos. La alarma recuperada queda «sin historial» y se registra `ALARMA_SIN_HISTORIAL` |
| Estado del equipo | Bits 0..7 del S (watchdog, VINSP trabada, sin 24 V en válvulas, apagado, espera del fin, alimentación liberada, fallo temporal, pérdida de tramas) | Aviso «⚠ Equipo» y registro `ESTADO_EQUIPO`. Los bits 3 a 5 van en el panel de apagado |
| Apagado | F confirma el fin de la ventilación (bits 3 y 4); Q confirma el apagado (bit 3 sin el 4), después de cerrar los registros | `enlace.Apagado` y el panel de apagado: el operador confirma el fin; la RPi cierra el registro, hace `sync` y pide la Q. Si a los 5 s sigue prendida, se apaga sola |
| Versión | En modo clínico: `E OTRO "CLINICO_10MS <versión>"` al arrancar | Se muestra en la línea de estado. La batería (`VBAT_MV=`, cada 1 s) va aparte |
| Tramas dañadas | Se descartan y se cuentan | Cada tramo descartado queda en el log como `TRAMA_INVALIDA` |

El silencio de alarmas no está en el contrato. La pantalla tiene un silencio local: «Silenciar 2 min» calla solo el parlante de la RPi y registra `SILENCIO_ALARMA`.

Para probar sin el Uno, `arduino_falso.py` habla UART3 como el firmware:
- repite una corrida grabada dentro de tramas D y manda un S cada 500 ms;
- pide 3 latidos antes de aceptar una C y contesta las C como `enlace_procesamiento.cpp`;
- simula el interruptor (`--interruptor-abierto-en S`, `--sin-ventilar`) y contesta la F y la Q.

No simula COM_FALLA ni el plazo de 30 s sin Q.

El 26/11 también se probó contra el firmware real 0.12.4 compilado para PC (`firmware/tests/firmware_host.cpp` de su rama). Pasaron el latido, la COM_FALLA de control, el cambio con K y la telemetría idéntica a la del USB.

## Lo que falta

1. **Probar con el Uno real**, en Wokwi y en la placa con el conversor. Ver que no aparezca COM_FALLA, que un cambio vuelva con K y que el apagado termine con el corte.
2. **Acordar con Agustina:**
   - **Gracia de COM_FALLA al arrancar.** El Uno la da a los 1,5 s, mucho antes de que bootee la RPi, y el buzzer suena hasta que la interfaz contesta 3 S. Del lado de la RPi ayuda el arranque automático (`RASPBERRY.md`).
   - **Que repita la versión al reconectar.** Hoy el evento `CLINICO_10MS` sale una sola vez, al arrancar, y la RPi bootea después.
   - **Silenciar el buzzer del Uno.** No está en el contrato.
