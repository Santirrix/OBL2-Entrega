# Firmware: cierre clínico 0.12.1-twi

Control, mediciones, once alarmas y protecciones del Uno. El mismo núcleo
tiene dos backends seleccionados al compilar:

- Clínico: tick autónomo de 10 ms, ADC/I2C y salidas GPIO/PWM.
- Ingeniería: sensores y actuadores del banco por USB a 250000 baudios.

La versión clínica es 0.12.1-twi. Ingeniería conserva el identificador
0.11-proto de las pruebas anteriores: registrar también el commit y el perfil.
El enlace D8/D9 usa UART3 a 19200 baudios, 8N1 y CRC16 (38400 hasta la 0.12.4).
La aplicación real de procesamiento está pendiente de integración.

## Estado validado

- Escritorio: 5/5 casos clínicos, TWI, planificador y enlace.
- Regresiones: codec 9/9, parámetros 8/8 y alarmas/R2-R6 14/14.
- Wokwi: 407 lecturas I2C con CRC válido y prueba completa de 21,5122 s.
- Compilación Uno compacto: 31366 bytes flash, 1091 bytes globales SRAM.

La evidencia final está en resultados/clinico0121_21s_20261125_121603/.
Los intentos anteriores y diagnósticos conservados no son aceptaciones finales.
El fixture comprueba E/S y fallos; no es un modelo de pulmón.
Quedan pendientes la batería final, aceptación temporal en placa e integración.

## Compilar

Abrir firmware/firmware_base/firmware_base.ino en Arduino IDE. Usar
Arduino Uno (OBL2 compacto). El perfil se instala con
calibracion/instalar_perfil_avr.py indicando el sketchbook configurado en el IDE.
Conserva ATmega328P a 16 MHz y el límite real de 32256 bytes.

Para seleccionar clínico, desde la raíz del repositorio:

~~~powershell
python .\calibracion\preparar_clinico.py --repo . --perfil clinico
~~~

Compilar y usar Sketch > Exportar binarios compilados. Las constantes activas
son calibracion_sensores.h y calibracion_o2_adc.h; pertenecen al juego indicado.
Antes de iniciar clínico, el circuito y reservorio deben estar despresurizados
para el cero inicial. Los dos puntos del piloto son nominales hasta medirlos.

## Wokwi desde una copia nueva

Los binarios no se versionan. Compilar/exportar como arriba y ejecutar:
La configuración wokwi.toml es local e ignorada; se versiona su plantilla.

~~~powershell
Copy-Item .\firmware\simulacion\wokwi-clinico.ejemplo.toml .\firmware\simulacion\wokwi.toml
python .\calibracion\preparar_clinico.py --repo . --perfil clinico --wokwi
$hex = Get-ChildItem .\firmware\firmware_base -File -Filter "*.hex" |
    Where-Object { $_.Name -notmatch 'with_bootloader' } |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $hex) { throw "Falta exportar el HEX desde Arduino IDE." }
python .\calibracion\instalar_hex_clinico.py --repo . --hex $hex.FullName
if ($LASTEXITCODE -ne 0) { throw "Revisar la exportación antes de iniciar Wokwi." }
~~~

Seleccionar firmware/simulacion/wokwi.toml, iniciar y dejar llegar a 21 s
SIMULADOS. Detener con Stop para guardar clinico012.vcd. El monitor USB
permanece vacío en clínico; la comunicación va por D9.
Verificar con firmware/simulacion/verificar_clinico_vcd.py y una salida nueva.

## Pruebas de escritorio

Con g++ y Node disponibles en PATH:

~~~powershell
$r = ".\resultados\clinico_pc_$(Get-Date -Format yyyyMMdd_HHmmss)"
python .\firmware\tests\probar_clinico.py --repo . --salida $r
~~~

Ante WinError4551, repetir el mismo comando con --continuar conservando la
carpeta. No omite el paso. Si cambian las fuentes, elegir una salida nueva.
La regresión de ingeniería usa firmware/tests/probar_procesamiento.py.

Para el Uno físico conectado al banco, seleccionar --perfil ingenieria,
compilar y cargar esa variante. La validación temporal oficial sigue pendiente.
Ver docs/avances/cierre-clinico0121-2026-11-25.txt.
