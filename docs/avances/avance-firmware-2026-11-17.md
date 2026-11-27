# Avance de firmware — 17/11/2026

## Estado actual

Se inició la fase 2 del roadmap y se preparó el firmware base para Arduino Uno en modo ingeniería, usando como punto de partida el ejemplo de protocolo entregado con el banco.

La comunicación básica ya se ensayó con el Arduino y el banco. El firmware modular pasó la prueba C++ en PC y se ejecutó una corrida de 30 segundos en placa. Falta revisar el informe de esa última corrida para confirmar sus métricas.

## Implementación

- Identificación de grupo GRUPO-A-C-O y versión de firmware informada 0.1.
- Parámetros iniciales del documento de traspaso a firmware: Vt 400 mL, frecuencia 20 rpm, I:E 1:2, PEEP 15 cmH2O, límite de presión 35 cmH2O y FiO2 100 %.
- Recepción serie sin esperas deliberadas, con buffer fijo y validación del checksum XOR.
- Validación de cantidad de campos y conversión numérica. Descarte de campos obligatorios vacíos, tramas incompletas y líneas excesivas, con recuperación en la siguiente línea.
- Presentación H cada 500 ms hasta recibir K válido. Se conservan dt_ms y escala_dp recibidos y se envían los parámetros P.
- Respuesta A con el mismo tick de cada lectura S válida, antes de enviar T. Telemetría cada cuatro ticks.
- Cierre con X y posibilidad de iniciar otra sesión.
- Los actuadores simulados permanecen cerrados. La telemetría conserva valores de ejemplo en cero y fase E.

## Organización de firmware/

| Archivo o módulo | Responsabilidad |
| --- | --- |
| firmware_base/firmware_base.ino | Entrada de Arduino mediante setup() y loop(). |
| firmware_base/configuracion.h y .cpp | Identificación, modo ingeniería y parámetros iniciales. |
| firmware_base/protocolo_sesion.h y .cpp | Recepción, validación, sesión y transmisión hacia el banco. |
| firmware_base/sensores_actuadores.h y .cpp | Lecturas crudas y salida de actuadores simulados mediante A. |
| firmware_base/control.h y .cpp | Paso de control, actualmente con actuadores cerrados. |
| tests/Arduino.h y tests/sesion.cpp | Puerto serie y reloj simulados para probar el sketch y sus módulos en PC. |
| README.md | Instrucciones de compilación y prueba. |

Las conversiones y calibraciones de sensores se desarrollarán en las etapas siguientes.

## Evidencia de pruebas

| Versión ensayada | Prueba | Resultado |
| --- | --- | --- |
| Base inicial | Prueba C++ de parser y sesión en Windows | Código de salida 0, informado por el responsable. |
| Base inicial | Banco sano, 30 s en tiempo real | FIN; 3/3000 plazos vencidos (0,1 %); 0 tramas inválidas; 25 T/s; 0 reinicios. |
| Base inicial | Banco sano, 300 s en tiempo real | FIN; 32/30000 plazos vencidos (aprox. 0,107 %); 0 tramas inválidas; 25 T/s; 0 reinicios. |
| Base inicial | Banco sano, 300 s con --rapido | FIN; 0/30000 plazos vencidos; 0 tramas inválidas; 25 T/s; 0 reinicios. |
| Modular | Prueba C++ enlazando los .cpp por separado | Ejecutada durante la preparación y repetida por el responsable, con código de salida 0. |
| Modular | Banco, 30 s en placa | Ejecución informada por el responsable. Informe pendiente de revisión. |

Los tres informes revisados cumplen los criterios de comunicación de 0 tramas inválidas, menos de 5 % de plazos vencidos y al menos 24 T/s. En todos se informó firmware 0.1. La versión modular conserva ese identificador, por lo que hay que asociar cada registro con el código o commit ensayado.

La ausencia de ciclos ventilatorios y consumo de gases coincide con los actuadores cerrados de esta etapa. Estas pruebas acreditan el intercambio básico con el banco; la validación del control de ventilación corresponde a etapas posteriores.

Los informes revisados están en las carpetas de salida del banco:

- primera_corrida/informe_2026-11-17_174657_sano.txt
- base_300s/informe_2026-11-17_180704_sano.txt
- base_300s_rapido/informe_2026-11-17_181223_sano.txt

Conservar las carpetas completas de resultados, incluidos JSONL y CSV, para respaldar el informe técnico.

## Prueba C++ actual

Desde firmware/, en PowerShell con MinGW-w64 UCRT64 instalado en C:\msys64:

~~~powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
g++ -std=c++11 -Wall -Wextra -Werror -Itests tests/sesion.cpp firmware_base/*.cpp -o prueba_sesion.exe
if ($LASTEXITCODE -eq 0) {
    .\prueba_sesion.exe
    "Código de salida: $LASTEXITCODE"
}
~~~

Resultado esperado: OK: parser y sesion y código de salida 0.

La prueba cubre inicio y negociación, recepción fragmentada, finales CRLF, campos faltantes o vacíos, checksum inválido, desborde de línea y recuperación, orden A/T, cierre y nueva sesión.

## Próximos pasos

1. Revisar el informe de la corrida modular de 30 segundos y registrar sus métricas.
2. Completar las funciones pendientes de fase 2: eventos técnicos E, watchdog, medición de recursos mediante D y prueba temprana del enlace serie hacia procesamiento.
3. Coordinar con el carril de procesamiento el protocolo de ese enlace y su presupuesto de tiempo.
4. Repetir las pruebas de aceptación sobre la versión final de fase 2 antes de cerrar la etapa.
5. Continuar con las calibraciones de la fase 3, usando el documento de traspaso del 16/11 como referencia de diseño del equipo.

## Uso de IA y revisión

Se utilizó Codex para estudiar los documentos y el código suministrado, preparar el parser y el manejo de sesión, reorganizar el firmware en módulos, elaborar la prueba C++ y analizar los informes del banco. El responsable ejecutó las pruebas en Windows y las corridas con Arduino Uno. El equipo debe revisar y comprender el código y las decisiones para la defensa.

Este registro describe el trabajo preparado y las pruebas comunicadas hasta el 17/11/2026. La incorporación de los archivos al repositorio y su commit quedan por verificar.
