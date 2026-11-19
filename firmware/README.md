# Firmware 0.8 — compensaciones y calibración por juego

El paquete está configurado como 0.8-medicion con constantes lote01. El
ensayo de mezclador queda desactivado y las válvulas permanecen cerradas.
La carga UART por software y el watchdog siguen activos.

Cambios:
- Presión de vía aérea a partir de paw_mv y su cero calibrado.
- O2 compensado por presión parcial.
- Densidad de la mezcla calculada a partir del O2 medido para corregir flujo.
- T incorpora presión, flujo y volumen. D conserva o2_x100.
- D al iniciar sesión identifica juego=lote01 (o el encabezado instalado).

Constantes activas: firmware_base/calibracion_sensores.h.
calibracion_flujo.h conserva la inclusión compatible del encabezado.

El procedimiento completo está en docs/fase3-compensaciones-y-recalibracion.md.
Las calibraciones completas con 0.8 en Wokwi y con prueba02 están pendientes.

## Pruebas PC

Desde firmware/, con g++ de escritorio disponible en PATH:

~~~powershell
g++ -std=c++11 -Wall -Wextra -Werror tests/compensaciones.cpp firmware_base/medicion_o2.cpp firmware_base/medicion_flujo.cpp -o prueba_compensaciones.exe
.\prueba_compensaciones.exe
g++ -std=c++11 -Wall -Wextra -Werror -Itests tests/telemetria_o2.cpp firmware_base/*.cpp -o prueba_telemetria.exe
.\prueba_telemetria.exe
~~~

Estas dos pruebas se ejecutaron correctamente durante la preparación.
Los casos incluyen 0/30/60 cmH2O y 20,95/60/100 % O2, flujo positivo y negativo,
integración y formato completo del sketch con identificación del juego.

Regresión base con modos de medición desactivados:

~~~powershell
g++ -std=c++11 -Wall -Wextra -Werror -DPRUEBA_HOST -DENSAYO_CALIBRACION_FLUJO=0 -DENSAYO_CALIBRACION_O2=0 -DENSAYO_CALIBRACION_MEZCLADOR=0 -Itests tests/sesion.cpp firmware_base/*.cpp -o prueba_sesion.exe
.\prueba_sesion.exe
~~~

La regresión base compiló, pero Windows bloqueó ejecutar ese binario en la
sesión del agente. Compilación y ejecución en el entorno del usuario pendientes.

Desde la raíz del repo, cinco pruebas Python del generador y el verificador:

~~~powershell
python .\calibracion\test_calibracion.py
~~~

No requieren paquetes adicionales. Las pruebas usan señales sintéticas
con parámetros conocidos y detectan juego/equipo equivocados.
