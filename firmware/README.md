# Firmware base — fase 2

Versión 0.4.1-uart-on, modo ingeniería, Arduino Uno. Abrir
firmware_base/firmware_base.ino con todos los .h/.cpp junto al sketch.

Configuración: watchdog de 2 s, prueba de bloqueo desactivada y carga UART
activada. D8 reservado RX, D9 TX, 38400 baudios 8N1. Los actuadores simulados
permanecen cerrados. El enlace completo con procesamiento queda por desarrollar.

## Pruebas PC

Desde firmware/ con MinGW-w64 en PATH:

~~~powershell
g++ -std=c++11 -Wall -Wextra -Werror -DPRUEBA_HOST -Itests tests/sesion.cpp firmware_base/*.cpp -o prueba_sesion.exe
.\prueba_sesion.exe
.\prueba_sesion.exe watchdog
python .\simulacion\test_receptor_uart.py
~~~

Repetir la compilación con -DENSAYO_UART_SOFTWARE=0 permite probar sin carga.
La prueba de watchdog en PC sustituye la causa de reinicio. El ensayo real
de bloqueo en Wokwi está documentado en docs/ensayo-watchdog-wokwi.md.

## Wokwi

Exportar binarios para Uno desde Arduino IDE. simulacion/wokwi.toml apunta a
firmware_base.ino.standard.hex exportado junto al .ino. Ajustar si cambia el
nombre. Abrir firmware/simulacion en VS Code y reiniciar Wokwi antes de cada
captura. El banco se ejecuta mediante simulacion/banco_wokwi.py en modo rápido.

ENSAYO_UART.md documenta la carga y el receptor VCD. Usar bufferSize=2000000.
El estado de cierre y los límites están en docs/avances/cierre-fase2-2026-11-18.md.
La validación temporal con la versión final en Uno físico sigue pendiente.
