# Revisión de requisitos y avance — 18/11/2026

Registro intermedio. El estado posterior se encuentra en
avances/cierre-fase2-2026-11-18.md.

Se revisaron las páginas 5 a 12 de la consigna de Fundamentos de Ingeniería
Biomédica, opción A, y los criterios de fase 2 del roadmap.

## Requisitos que condicionan el firmware

| Requisito | Estado y acción |
| --- | --- |
| Arduino Uno para control en tiempo real | Firmware preparado para Uno. Validaciones anteriores en placa y 0.2 en Wokwi. |
| UART hardware reservada al banco | Serial a 250000 baudios, protocolo docente conservado. |
| UART por software hacia Raspberry | Pendiente. Pines, biblioteca, velocidad y protocolo siguen sin acuerdo de equipo. |
| Diferencia de niveles eléctricos | Arduino transmite 5 V y Raspberry recibe 3,3 V. Incluir adaptación en esquema antes de conectar hardware. |
| Configuración, telemetría, alarmas y checksum | El protocolo USB ya existe. Falta definir e implementar el de procesamiento en la fase 6. |
| Confirmación de parámetros y heartbeat | Deben formar parte del contrato con procesamiento. Mantener última configuración válida ante pérdida de enlace y generar alarma. |
| Control independiente de procesamiento | El algoritmo se ejecutará en Uno. Actualmente mantiene actuadores cerrados. |
| Buzzer propio continuo para fallas del sistema | Versión 0.3 activa buzzer en cada A si detecta causa watchdog. Falla de enlace y otros eventos siguen pendientes de sus módulos. |
| Modos ingeniería y clínico con el mismo control | Existe flag, representación de sensores y salida simulada. Falta implementar lectura y salida físicas, acondicionamiento y asignación de pines. |
| Eventos y registro para integración | E de inicio y tramas inválidas disponibles. WATCHDOG añadido en 0.3. Envío equivalente a procesamiento pendiente. |

El roadmap organiza las tareas por fases. La fase 2 prepara la base y el ensayo
temprano del puerto por software. El control ventilatorio y las alarmas clínicas
se implementan en fases 4 y 5; la aplicación y protocolo de procesamiento en fase 6.

## Evidencia

Wokwi, versión 0.2, informe del 18/11 a las 18:10:12: FIN a 30 s, 0/3000 plazos
vencidos, 0 tramas inválidas, 25 T/s y un evento REINICIO.

Versión 0.3 preparada en este paquete:

- Watchdog AVR de 2 s. Se alimenta después de terminar cada vuelta de loop.
- MCUSR se conserva en .noinit durante .init3 y el watchdog se desactiva temprano.
- Un reinicio reconocido por WDRF genera WATCHDOG y activa el buzzer continuo
  en las respuestas A. Se mantiene hasta el siguiente reinicio.
- Lectura serie limitada a 128 bytes por vuelta para devolver el control a loop.
- Pruebas PC con -Wall -Wextra -Werror correctas. Carga de 30000 ticks comprobando
  A/T/D exactas, longitud por línea y presupuesto de 250 bytes por tick.
- Prueba separada con causa watchdog simulada verifica evento y buzzer persistente.
  Esta prueba sustituye el backend AVR y no provoca un reset físico.
- La compilación AVR no pudo iniciarse desde el agente: Windows denegó ejecutar
  arduino-builder. Queda pendiente exportar y probar con Arduino IDE/Wokwi.

## Limitación de causa de reinicio

El código captura MCUSR al entrar en la aplicación. Wokwi con el HEX sin
bootloader permite ensayar ese recorrido. Algunos bootloaders de Uno borran
MCUSR antes de entrar en el sketch. Debe verificarse la versión instalada y
adaptar la recuperación de causa si es necesario. Un evento REINICIO por sí solo
no demuestra que se identificó un reset watchdog.

Referencias técnicas consultadas:
https://avrdudes.github.io/avr-libc/avr-libc-user-manual/wdt_8h_source.html
https://github.com/Optiboot/optiboot/examples/demo_reset/demo_reset.ino

## Pruebas para cerrar fase 2

1. PC: compilar prueba con -DPRUEBA_HOST y ejecutarla en sus dos variantes.
2. Arduino IDE: exportar binarios de 0.3; anotar Flash y SRAM del compilador.
3. Wokwi: corrida de 300 s con banco, sin carga adicional, en tiempo real y rápido.
4. Watchdog: provocar un bloqueo controlado en una compilación de ensayo, comprobar
   reinicio y causa, luego volver a compilar el firmware normal.
5. Revisar D en JSONL: RAM instantánea y tiempo de controlar. Complementar con
   medida del paso completo y márgenes de ejecución al crecer el algoritmo.
6. Acordar pines y tecnología del puerto por software. Ensayar tráfico hacia un
   receptor, repetir banco y comparar plazos/tramas. Registrar velocidad y carga.
7. Registrar los resultados, límites de simulación y pendientes de placa.

La fase 2 sigue abierta. El paquete permite avanzar con watchdog y documentación;
el ensayo UART por software y sus decisiones siguen pendientes.

## Inicio de fase 3

Se incluye calibracion/estimar_ceros.py para analizar los primeros 2 s sin flujo
del modo jeringa. Estima media y desviación de dp, paw_mv y pres_mv, el cero de dp
en Pa y los offsets respecto de los 200 mV nominales de presión a cero.

Usar únicamente una corrida con ausencia de flujo y presiones de referencia cero.
Este cálculo no ajusta la curva no lineal del flujo, no calibra la celda O2 y no
modifica automáticamente el firmware. Quedan los ajustes y verificaciones de
volumen con jeringa, oxígeno y caudales de cada línea del mezclador.

El análisis usa lecturas crudas. No usa parámetros internos del juego de sensores.
El script se comprobó con datos sintéticos de cero conocido y rechazo de CSV
insuficiente. Una calibración real sigue pendiente.

## Uso de IA

Codex revisó la consigna, preparó el módulo de supervisión, adaptó las pruebas y
elaboró esta matriz y el analizador de ceros. Las corridas de Wokwi anteriores
fueron ejecutadas por Agustín. El equipo debe revisar las decisiones y registrar
las nuevas corridas con versión, semilla y comandos.
