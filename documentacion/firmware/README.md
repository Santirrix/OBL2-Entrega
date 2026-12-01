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

Abrir firmware/firmware_base/firmware_base.ino en Arduino IDE y elegir la placa
Arduino Uno estándar. Desde la 0.12.9, optimizacion_tamano.h (incluido en la primera
línea de cada .cpp y del .ino) fija las opciones del compilador en el código: 30782 bytes
en ingeniería y 29742 en clínico, sobre 32256. El perfil Arduino Uno (OBL2 compacto), que
se instala con calibracion/instalar_perfil_avr.py, ya no hace falta, pero sigue sirviendo.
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

PATH: poner C:\msys64\ucrt64\bin delante. Desde Git Bash, con las DLL de Git
mingw64 primero, ld de msys64 termina con código 1 o 5 sin ningún mensaje.

### Qué pruebas están vigentes (0.12.7)

| Prueba | Cubre |
|---|---|
| tests/bateria_final.py --salida D | 14 unitarias, clínico, UART3 y 37 casos del banco (pacientes y eventos) |
| tests/probar_clinico.py --salida D | modo clínico con HAL simulada (5 casos) |
| tests/probar_procesamiento.py --salida D | enlace UART3: sketch real y peer WASM, 14 regresiones |
| python -m pytest firmware/tests | oráculos, sesión USB (test_sesion_usb.py), códec |
| node tests/test_peer.mjs, test_peer_equipo.mjs, test_sensores_clinicos.mjs | chips WASM de Wokwi |
| tests/ensayo_a_perdidas.py | banco con A descartadas (USB cargado), para GAS_FALLA |
| tests/probar_diagnostico_usb.py --firmware host.exe | líneas parciales, rechazos y omisiones; host compilado con -DENSAYO_DIAGNOSTICO_USB=1 |

Los demás probar_*.py y matriz_host.py son registros de fases anteriores
(0.10–0.12.1). bateria_final.py los reemplazó. Fallan a propósito o porque
dependen de diseños que ya no existen: comparan hashes de fuentes congeladas
(probar_optimizacion, probar_calibracion_fm_adc), enlazan con listas viejas de
módulos (probar_alarmas_pdf, probar_protecciones, probar_r2_r6, probar_paw_alta,
matriz_host), usan la API anterior de PAW_BAJA (paw_baja.cpp, en probar_apnea,
probar_gases, probar_paw_baja, probar_peep_baja, probar_vt_alto, probar_vt_bajo;
la vigente es paw_baja_0122.cpp) o la HAL anterior a I2C/A3
(probar_sensores_adc), o prueban comportamientos reemplazados (fio2.cpp, en
probar_fio2, probar_com y probar_alimentacion; el vigente es
gases_fio2_0123.cpp). No se corrigen para no duplicar la batería: quedan como
evidencia de desarrollo.

Para el Uno físico conectado al banco, seleccionar --perfil ingenieria,
compilar y cargar esa variante. La validación temporal oficial sigue pendiente.
Ver docs/avances/cierre-clinico0121-2026-11-25.txt.
