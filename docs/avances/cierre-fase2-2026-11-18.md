# Fase 2 — base validada en simulación

Fecha: 18/11/2026. Responsable de firmware: Agustín.

## Resultado

La base de firmware puede pasar a fase 3 con validación funcional en simulación.
La aceptación temporal sobre Arduino Uno físico sigue pendiente. El modo clínico
y el contrato completo con procesamiento tienen desarrollo pendiente.

## Evidencia de cierre funcional

- Parser y sesión modular probados en C++ con -Wall -Wextra -Werror.
- Watchdog probado en Wokwi mediante bloqueo deliberado. Tras reinicio se
  verificaron WATCHDOG y buzzer=1 en dos respuestas A consecutivas.
- Versión 0.4.1-uart-off: 30 s rápidos, FIN, 0 tramas inválidas y 25 T/s.
- Versión 0.4.1-uart-on: corrida de 300 s rápidos, FIN, 0/30000 plazos vencidos
  del modo rápido, 0 tramas inválidas, 0 A atrasadas, 25 T/s y 0 reinicios.
- Informe de referencia final: resultados/uart041_on_300s_reintento/
  informe_2026-11-18_215223_sano.txt.
- VCD de esa carpeta verificado: 30000 tramas y 120000 bytes, secuencia y XOR
  correctos. El agente repitió la verificación sobre la captura.
- 300 muestras D: RAM instantánea 1421 bytes en todas; duración de controlar
  entre 0 y 12 us. El algoritmo actual mantiene actuadores cerrados.
- UART provisional: SoftwareSerial, D8 reservado RX, D9 TX, 38400 baudios 8N1.
  Carga de cuatro bytes por lectura S. El receptor pasivo valida TX; RX no fue
  ejercitado. Son decisiones de ensayo, pendientes de acuerdo para fase 6.

## Límites y pendientes

- --rapido espera por cada respuesta; sus contadores no prueban el plazo físico
  de 10 ms. Las corridas en tiempo real por RFC2217 fallaron y se conservan como
  evidencia de un ensayo que no permite declarar aceptado ese plazo.
- Repetir aceptación temporal en placa con carga y validar margen de memoria
  cuando crezca el control. Registrar Flash/SRAM del compilador.
- RAM de D es una muestra instantánea, no el mínimo histórico de pila.
  control_us excluye recepción, transmisión y UART adicional.
- Verificar detección de causa watchdog con el bootloader de la placa real.
- Completar la implementación física del modo clínico y acordar su mapa de pines.
- Implementar el protocolo con procesamiento, RX, confirmaciones y heartbeat
  en las etapas correspondientes. Continuidad del control y COM_FALLA pendientes.
- La prueba de transmisión de cuatro bytes no representa todavía todo el tráfico
  de telemetría, configuración y alarmas de la integración final.

## Uso de IA

Codex preparó el firmware y las pruebas y analizó los registros. Agustín ejecutó
los ensayos físicos y Wokwi. Se revisó el estado de Git y se recompuso el sketch
modular a partir de la versión 0.4.1 validada antes de publicar este cierre.
