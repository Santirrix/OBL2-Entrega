# Corrección de ensayo — 0.4.1

Las corridas Wokwi por RFC2217 en tiempo real recibidas el 18/11 terminaron
SIN_RESPUESTA y no cumplen los criterios. Para aislar transmisión y recepción
del ensayo, usar --rapido en ambas variantes, verificando la captura VCD.
El modo rápido comprueba secuencia e intercambio. La aceptación temporal
de 10 ms requiere el ensayo físico o una instrumentación temporal adicional.

H y el informe ahora identifican 0.4.1-uart-off o 0.4.1-uart-on según el flag
compilado. Al cambiar el flag, guardar, exportar y reiniciar Wokwi desde cero.
El paquete se entrega con carga desactivada.

# Ensayo UART por software — fase 2, firmware 0.4

## Configuración provisional

- Biblioteca SoftwareSerial incluida en Arduino AVR.
- RX reservado en D8, TX en D9. Formato 38400 baudios, 8N1.
- D0/D1 conservan el enlace USB con el banco.
- RX por software deshabilitado con stopListening en este ensayo.
- Watchdog habilitado y ENSAYO_BLOQUEO_WATCHDOG=false.
- ENSAYO_UART_SOFTWARE=0 por defecto; poner en 1 para aplicar carga.

En cada S válida se envía primero A y se vacía Serial. Después se transmiten
cuatro bytes por D9: A5, tick bajo, tick alto, XOR de los tres anteriores.
El contador se representa módulo 65536. Para 300 s hay 30000 tramas.
Con dt=10 ms: 400 bytes/s, 4000 bits/s con start/stop y aproximadamente 1,04 ms
de transmisión por tick. Es una carga de ensayo provisional que se deberá
revisar cuando el equipo defina tamaño y frecuencia del protocolo final.

SoftwareSerial bloquea interrupciones durante parte de cada byte. El ensayo
busca comprobar si esto perjudica el USB. Si hay pérdidas, hay que revisar la
biblioteca o planificación del enlace antes de cerrar el criterio. El modo
rápido puede exponer solapamientos entre el envío de una nueva S y la carga.

## Receptor pasivo en Wokwi

El diagram.json incluido conecta:
- Arduino D9 -> analizador receptor D0.
- Arduino GND.1 -> analizador GND.

El analizador captura el nivel de TX. El script verificar_uart_vcd.py actúa como
decodificador UART posterior a la captura. No envía datos al Uno ni confirma
parámetros. Este ensayo valida TX bajo carga; RX y heartbeat quedan para la
implementación del contrato con procesamiento.

El atributo channelNames denomina SOFT_TX al canal. Al detener Wokwi se guarda
uart-software.vcd en firmware/simulacion (carpeta abierta en VS Code).
La captura se sobrescribe en la próxima corrida; copiarla a resultados.
wokwi.toml apunta al HEX exportado firmware_base.ino.standard.hex.
Ajustar esa ruta si Arduino IDE usa otro nombre o ubicación.

Referencias:
https://docs.arduino.cc/learn/built-in-libraries/software-serial
https://docs.wokwi.com/parts/wokwi-logic-analyzer
https://docs.wokwi.com/guides/logic-analyzer

## Pruebas PC

> Desde la 0.12.6, `tests/sesion.cpp` ya no existe: probaba la trama de ensayo SoftwareSerial de esta fase,
> que el firmware actual no tiene. Sus casos de parser y sesión USB están en `tests/test_sesion_usb.py`
> (`python -m pytest firmware/tests/test_sesion_usb.py`) y el enlace UART3 en `tests/probar_procesamiento.py`.
> Los comandos de abajo quedan como registro de la fase 2.

Desde firmware/:

~~~powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
g++ -std=c++11 -Wall -Wextra -Werror -DPRUEBA_HOST -DENSAYO_UART_SOFTWARE=0 -Itests tests/sesion.cpp firmware_base/*.cpp -o prueba_sin_carga.exe
if ($LASTEXITCODE -eq 0) { .\prueba_sin_carga.exe }
g++ -std=c++11 -Wall -Wextra -Werror -DPRUEBA_HOST -DENSAYO_UART_SOFTWARE=1 -Itests tests/sesion.cpp firmware_base/*.cpp -o prueba_con_carga.exe
if ($LASTEXITCODE -eq 0) { .\prueba_con_carga.exe }
python .\simulacion\test_receptor_uart.py
~~~

Se verificaron ambas variantes de C++ con 30000 ticks, las tramas USB y los
cuatro bytes por tick bajo carga. Se verificaron cuatro pruebas del receptor:
VCD sintético con 300 tramas, checksum corrupto, byte incompleto y bytes faltantes.
Las pruebas de PC no simulan tiempos ni interrupciones AVR.
La compilación AVR y las capturas reales de Wokwi siguen pendientes.

## Corridas comparables

1. Incorporar la carpeta firmware al repo.
2. En configuracion.h dejar ENSAYO_BLOQUEO_WATCHDOG=false y
   ENSAYO_UART_SOFTWARE=0. Exportar binarios desde Arduino IDE para Uno.
3. Abrir firmware/simulacion en VS Code, revisar el HEX y reiniciar Wokwi.
4. Desde la raíz del repo ejecutar la referencia sin carga:

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --escenario sano --sensores lote01 --duracion 30 --sin-procesamiento --semilla 1 --rapido --salida .\resultados\uart04_sin_carga
~~~

5. Detener Wokwi. Poner ENSAYO_UART_SOFTWARE=1 en configuracion.h, guardar,
   exportar nuevamente y reiniciar Wokwi desde cero. Correr:

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --escenario sano --sensores lote01 --duracion 30 --sin-procesamiento --semilla 1 --rapido --salida .\resultados\uart04_con_carga
~~~

6. Al finalizar el banco, detener Wokwi para guardar la captura, copiar y verificar:

~~~powershell
Copy-Item .\firmware\simulacion\uart-software.vcd .\resultados\uart04_con_carga\uart-software.vcd
python .\firmware\simulacion\verificar_uart_vcd.py .\resultados\uart04_con_carga\uart-software.vcd --ticks 3000
~~~

Esperado: OK: 3000 tramas UART, 12000 bytes, secuencia y XOR correctos.

7. Reiniciar Wokwi desde cero y repetir el ensayo con carga en rápido:

~~~powershell
python .\firmware\simulacion\banco_wokwi.py --puerto rfc2217://localhost:4000 --equipo .\equipo.json --escenario sano --sensores lote01 --duracion 30 --sin-procesamiento --semilla 1 --rapido --salida .\resultados\uart04_con_carga_rapido
~~~

Detener Wokwi y guardar la nueva captura en esa carpeta; verificar con --ticks 3000.

## Aceptación

Comparar referencia y carga: FIN, 0 tramas inválidas, menos de 5 % de plazos
vencidos, al menos 24 T/s y ausencia de reinicios inesperados. La captura con
carga debe tener 3000 tramas consecutivas y XOR correcto.

Si falla el banco o la captura, conservar informe, JSONL y VCD. No declarar
cerrado el ensayo. En particular un SIN_RESPUESTA en rápido puede mostrar una
interferencia real entre SoftwareSerial y la UART hardware del Uno.

Después de aprobar las corridas cortas se repiten 300 s en tiempo real y rápido,
guardando capturas separadas y usando --ticks 30000. Registrar Flash/SRAM del
compilador y valores D. Solo entonces evaluar el cierre de fase 2 en simulación.

Estas decisiones son provisionales del ensayo y deben coordinarse con el equipo.
El hardware real requiere adaptar niveles de 5 V del Uno a 3,3 V de Raspberry.
