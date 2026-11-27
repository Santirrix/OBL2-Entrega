# Integración física control–procesamiento, 27/11/2026

Registro de la jornada de pruebas con el Uno real y la PC haciendo de Raspberry Pi. Las evidencias
crudas (logs del banco, registros de la interfaz, `comparar.txt`) están en
`salida/integracion_20261127/`, carpeta que no se versiona. Se nombran por carpeta en cada punto.

## Montaje

| Elemento | Detalle |
|---|---|
| Rama | `integracion/fw0124-procesamiento` (firmware 0.12.4 + procesamiento `c9ca114`) |
| Banco | PC, COM3, 250000 baudios, juego `prueba02`, semilla 3 |
| Procesamiento | `procesamiento/interfaz.py` en la misma PC, UART3 por un CP2102 en COM11 |
| Cableado UART3 | CP2102 TX → D8, CP2102 RX ← D9, GND común. Buzzer en D7 |
| Placa | Uno compacto `obl2:avr:uno`, cargado con arduino-cli |

Dos fallas de cableado (TX del CP2102 flojo, después GND flojo) dieron COM_FALLA al principio.
Se corrigieron antes de los ensayos que siguen.

## Velocidad de UART3: 38400 → 19200 (firmware 0.12.5, commit `1240520`)

A 38400 la UART por temporizador del Uno (detección del bit de arranque por PCINT0, 26 µs por bit)
perdía bytes del heartbeat B cuando el USB del banco estaba cargado, y aparecía COM_FALLA
intermitente. A 19200 (52 µs por bit) no hubo ninguna en todo el resto de la jornada. Los 38400
venían de SoftwareSerial en la fase 2 (`b459e6d`), un motivo que ya no aplica. La ocupación medida
del enlace es de ~290 B/s, con una cota teórica de ~800 B/s, menos del 45 % de los ~1920 B/s
disponibles.

Se cambiaron el firmware, `procesamiento/enlace.py`, el contrato `protocolo-procesamiento-v3.txt`,
la documentación de procesamiento, el peer de Wokwi y sus pruebas, y `herramientas/uno_fisico`.

## Ensayos de la guía (a 19200)

| Ensayo | Resultado |
|---|---|
| Matriz B | C con VT 405 (paso inválido) y con Plim 800 (fuera de rango): N, revisión sin cambio. VT 410: K, revisión 1, P |
| Matriz C | K ignorada y C idéntica repetida dos veces: K cada vez, una sola P, revisión 2 |
| Matriz D / PF-03 | 3 s sin B: COM_FALLA a 1,5 s, la ventilación sigue. C durante COM_FALLA: N. Recupera 1,0 s después de volver los B. B cada 1 s: no recupera |
| Matriz E | Interfaz cerrada con VT_BAJO activa y relanzada: recupera la alarma desde el S a 1,5 s (`ALARMA_SIN_HISTORIAL`) |
| Matriz F | T/R descartadas 15 s: SIN_MEDIDAS a 1,2 s, DATOS_OK 0,2 s después, sin COM_FALLA |
| PF-04 (300 s, con interfaz) | Ver el Cuadro siguiente. `comparar_logs` OK en los tres |
| PF-06 watchdog | Reinicio 1,9–2,0 s después del cuelgue, bit watchdog fijo en el S, buzzer sonando. El banco abortaba antes de verlo (corregido en 0.12.6) |

| Paciente | Plazos vencidos | VT fuera de ±10 mL | Pico (cmH2O) | Alarmas |
|---|---|---|---|---|
| EPOC | 39 / 30000 | 1 / 54 | 32,5 | ninguna |
| Sano | 25 / 30000 | 2 / 94 | 30,5 | PAW_BAJA de arranque, GAS_FALLA espuria a 260 s |
| SDRA | 13 / 30000 | 1 / 94 | 34,0 | 3 GAS_FALLA espurias |

## Fallas encontradas y correcciones (firmware 0.12.6)

### GAS_FALLA espuria

**Causa.** Las cuatro activaciones de los registros del banco (`pf04_sano300`, `pf04_sdra300`,
`v0125_epoc120`) siguen el mismo patrón. Se pierde la A del tick en que el firmware cierra VINSP y
abre el relleno. El banco mantiene la A anterior, así que VINSP queda abierta un tick más y el
reservorio baja (−19 a −73 mV) mientras el firmware cree estar rellenando. GestionGases toma esa
pendiente negativa como medida de la línea. Esa única muestra hunde el filtro, y la siguiente muestra
normal no lo levanta por encima de 0,70, con lo que se confirman dos clases DEGRADADA seguidas.

**Corrección** (`gestion_gases.cpp`). Una clase de falla solo cuenta para la confirmación si la
medida cruda de ese tick también está bajo el umbral (`fmaxf(filtrada, cruda)`). Una línea degradada
o bloqueada da muestras crudas bajas consecutivas, así que su detección no cambia. Se probó además
descartar las pendientes negativas y se rechazó: con `caida_aire:0` el gas vuelve del reservorio a la
línea y la presión baja de verdad, de modo que esas muestras son la evidencia de la falla.

**Verificación.** `tests/ensayo_a_perdidas.py` corre el banco original contra el sketch en PC
descartando tramas A.

| Caso (300 s) | 0.12.5 | 0.12.6 |
|---|---|---|
| A descartada en cada cierre de VINSP, sano / SDRA / EPOC | GAS_FALLA a 1,2 / 1,2 / 1,5 s | ninguna |
| A descartadas al azar (0,2 %), sin eventos | — | ninguna |
| `caida_o2:0` y `caida_aire:0` a 60 s, A al azar 0,2 % | — | detectadas a ~1,2 s, resueltas ~1,3 s después de `fin_evento` |
| Uno real, EPOC 120 s con fuga (`v0126_epoc120`) | 1 espuria a 1,7 s | ninguna; VT_BAJO 11,1 s / 16,1 s; `comparar_logs` OK |

Con la pérdida extrema (A descartada en todos los cierres, ~2,5 % de los ticks), una falla real a
veces no se resuelve dentro de los 60 s posteriores a `fin_evento`. A 0.12.5 le pasa igual. En la
placa la tasa fue de 0,04–0,13 %. Prueba unitaria nueva en `tests/gases_fio2_0123.cpp`: falla con
0.12.5 y pasa con 0.12.6.

### El banco no llegaba a ver el reinicio por watchdog

Con `WDTO_1S` en dos etapas el reinicio llegaba a los ~2 s, el mismo tiempo que el banco espera
antes de abortar con SIN_RESPUESTA. Ahora es `WDTO_500MS` (`supervision.cpp`): el reinicio llega a
~1 s y la H a ~1,5 s. El lazo no bloquea y el arranque espera menos de 0,1 s (SDP810), así que
500 ms alcanzan. Con el Uno real (`pf06c_watchdog0126`) el banco llegó a FIN, registró
`E WATCHDOG` a 2,1 s y siguió.

### Buzzer encendido después de terminar el banco

`buzzerBase` solo se recalcula con cada muestra. Tras la X conservaba el valor del último tick, por
ejemplo con COM_FALLA, y D7 quedaba sonando aunque el enlace se recuperara. Ahora se apaga al
recibir X (`protocolo_sesion.cpp`). El watchdog y la COM_FALLA siguen encendiendo D7 por sus propias
vías.

### Alarmas de FiO2 inhibidas durante GAS_FALLA

Es una decisión de diseño, no una falla. Con el mezclador sin poder cumplir, el desvío de FiO2 es
consecuencia de una alarma que ya está activa. El banco acepta GAS_FALLA o FIO2_BAJA para
`caida_o2`. Solo era un problema combinado con las GAS_FALLA espurias, que la cegaban sin motivo.

## Revisión contra el carril de diseño (firmware 0.12.7)

Se comparó el firmware 0.12.6 y el procesamiento con la última versión del carril de diseño y
documentación: `main` (`93f1707`), los PDF de traspaso del 23/11 y `Diseño/fase8_esquema_electrico.md`
del 26/11. Coinciden:
- los pines del netlist, con sus polaridades, en el firmware y en `procesamiento/PINOUT.md`;
- las transferencias de la capa de sensores, los rangos y pasos de los parámetros, las reglas R1 a R7;
- las alarmas, las protecciones del equipo y los cálculos de la pantalla.

Las diferencias encontradas y lo que se hizo con cada una:

| Diferencia | Acción |
|---|---|
| Valores por defecto con el perfil EPOC de la jornada (FR 12, I:E 1:3, PEEP 5, FiO2 40) desde `a726708`; el diseño pide 400 / 20 / 1:2 / 15 / 35 / 100, también en modo clínico | Vueltos a los del diseño en `configuracion.cpp`; firmware 0.12.7 |
| UART temporizada propia (Timer1 y PCINT0) en lugar de AltSoftSerial (D-061) | Aceptada a 19200 baudios: D-061 revisada, informe y PDF de traspaso actualizados en `main` |
| `PINOUT.md` con el E/P alimentado desde +13V8 | Corregido: el E/P va en +V_VALV (PS103 a 23,5 V) desde el 26/11 |
| La batería en A3 no se lee (`adcBateria()` sin uso) | Declarada como limitación en el informe; no se implementó |
| `calibracion_piloto.h` con los nominales 0/255 | Declarada como pendiente del equipo real en el informe |

## Pendientes para decidir

1. **H acumuladas en el puerto (sin corregir).** Mientras nadie tiene abierto COM3, las H que el Uno
   manda cada 500 ms quedan en cola, y el banco las recibe todas al abrir. Esto ocurrió en la mitad
   de las corridas.
   - Si el último que abrió el puerto lo hizo a 250000 baudios, la cola llega como H, y el informe
     muestra entre 61 y 212 "Reinicios del firmware". En `pf06c` fueron 84: 42 s de H.
   - Si fue avrdude a 115200, al cargar el firmware, llega como basura, y el informe muestra entre
     78k y 104k tramas inválidas.

   La ventilación no se ve afectada, pero el informe del banco sí. Silenciar la H tras unos segundos o
   tras FIN lo evitaría, pero rompería los equipos que no reinician el Uno al abrir el puerto, como
   Wokwi por RFC2217. Mientras tanto, conviene correr el banco enseguida después de cargar o de
   abrir el puerto.
2. **Degradación parcial del aire no detectada.** El caso `sano_degradada_aire` de
   `bateria_final.py --grupo gases` (regulador a 1,2 bar, FiO2 100 %) falla con 0.12.5 y con 0.12.6
   en las semillas 3 a 6; con 0.12.3 pasaba. Con FiO2 100 % el aire solo se usa en los sondeos, cada
   30 s, y la pendiente medida a 1,2 bar es 0,79, por encima del umbral de 0,70. Es una cuestión de
   sensibilidad: el umbral, la frecuencia y la duración de los sondeos. Los otros cinco casos de
   degradación pasan.
3. Confirmación en la interfaz de Plim > 35 cmH2O: falta probarla a mano.

## Pruebas

Las pruebas vigentes están en `firmware/README.md`. Con 0.12.6, y repetidas con 0.12.7 donde se indica:

| Prueba | Resultado |
|---|---|
| `bateria_final.py` (completa), 0.12.6 y 0.12.7 | 0 criterios incumplidos. Con 0.12.7: banco 34/34, unidades 13/13, clínico 5/5, enlace 8/8, regresiones 14/14 |
| pytest `firmware/tests`, `probar_clinico.py` y `test_presion_conservada.py`, 0.12.7 | 143 (1 omitida), 5/5 y 66 fuentes conservadas |
| `bateria_final.py --grupo gases` | 1 caso incumplido, el pendiente 2 (anterior a 0.12.6) |
| `probar_clinico.py`, `probar_procesamiento.py`, `probar_diagnostico_usb.py` | aprobadas |
| pytest `firmware/tests` y `procesamiento` | 143 (1 omitida) y 196 |
| `test_peer.mjs`, `test_peer_equipo.mjs`, `test_sensores_clinicos.mjs` | aprobadas |

Además se actualizaron estas pruebas:

- **Reescritas para el protocolo v3:** `test_peer.mjs` y `test_peer_equipo.mjs`, que todavía
  probaban los protocolos v1/v2.
- **Reemplazada:** `sesion.cpp` (fase 2) por `test_sesion_usb.py`, con los mismos casos contra el
  firmware actual.
- **Corregida:** `probar_clinico.py`, que suponía FR 20 y la configuración tiene el perfil EPOC
  (FR 12).
- **Actualizada:** la guarda `test_presion_conservada.py` con los dos cambios deliberados en
  fuentes protegidas.

Los demás `probar_*.py` y `matriz_host.py` son de fases anteriores, ya reemplazados por la batería.
Quedan documentados en el README.

Nota de entorno: desde Git Bash hay que poner `C:\msys64\ucrt64\bin` primero en el PATH. Si no,
`ld` termina con código 1 o 5 sin mensaje, porque toma las DLL de Git.
