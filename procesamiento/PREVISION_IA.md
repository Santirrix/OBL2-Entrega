# Previsión para inteligencia artificial (módulo de procesamiento)

Qué pide el enunciado (Opción A, «Previsión para inteligencia artificial»): dejar el diseño preparado para funciones
de IA futuras, sin implementarlas. El módulo de procesamiento tiene que guardar las curvas de presión, flujo y
volumen en un formato estructurado, con una frecuencia de muestreo definida, y prever un punto de conexión (API)
para un módulo de análisis externo. Además hay que proponer funciones y explicar cómo las soporta la arquitectura.
La regla de seguridad es que esas funciones solo sugieren: nunca comandan el control, y el operador confirma
cualquier cambio.

## 1. Curvas en formato estructurado (`curvas.py`)

Por cada sesión, en la carpeta de registros y con la misma fecha que el log de eventos:

| Archivo | Contenido | Frecuencia |
|---|---|---|
| `curvas_<fecha>.csv` | `fecha, tick, t_s, paw_cmh2o, flujo_lmin, vol_ml, fase` | 25 Hz: una trama T cada 4 ticks de 10 ms |
| `ciclos_<fecha>.csv` | `fecha, tick, ppico_cmh2o, pmeseta_cmh2o, peep_cmh2o, vti_ml, vte_ml, fr_rpm, fio2_pct` | Una fila por respiración (trama R) |
| `curvas_<fecha>.json` | Frecuencia, columnas y unidades de los dos CSV | — |

- El tick del control da el instante exacto de cada muestra aunque falte alguna. Así un análisis no depende del
  reloj de la Raspberry Pi.
- Un dato no disponible queda vacío, nunca 0, igual que en las tramas.
- Cada fila se escribe en el momento. En el apagado suave, los archivos se cierran junto con el log antes de
  pedir el corte.

## 2. Punto de conexión: API local (`api_analisis.py`)

Es un servidor HTTP con JSON que escucha solo en `127.0.0.1:8765`, así que no es accesible desde la red. Se cambia
con `--puerto-api` y se desactiva con `--sin-api`.

| Método y ruta | Devuelve |
|---|---|
| `GET /v1/estado` | Parámetros aplicados, alarmas vigentes, último ciclo, tick, versión del firmware y frecuencia de las curvas |
| `GET /v1/curvas?desde_tick=N` | Las muestras de los últimos 60 s (como en el CSV), desde el tick N |
| `POST /v1/sugerencias` | Recibe `{"origen", "texto", "parametros"?}` y contesta 202 |

**Seguridad:** la API no tiene ningún camino al enlace con el control.

- Una sugerencia válida aparece en pantalla durante 2 minutos («💡 Sugerencia de …») y queda en el log como
  `SUGERENCIA_ANALISIS`, con origen `procesamiento` y tipo `tecnico`.
- Si propone parámetros, se validan con el mismo rango y paso que la pantalla. Igual no se aplican: el operador los
  cambia con los botones de siempre, que piden su confirmación (por ejemplo, la del Plím por encima de 35 cmH2O).
- Un cuerpo inválido, demasiado grande o con parámetros fuera de rango se rechaza con 400 o 413 y no llega a la
  pantalla.

## 3. Funciones propuestas y cómo las soporta la arquitectura

| Función | Datos que usa | Qué sugeriría |
|---|---|---|
| Estimación continua de complacencia y resistencia | Curvas de presión, flujo y volumen; meseta y pico de cada ciclo: C = VTe / (Pmeseta − PEEP), R = (Ppico − Pmeseta) / flujo | Tendencias de C y R. Avisa si C baja o R sube (por ejemplo, broncoespasmo o secreciones) |
| Detección de auto-PEEP | Flujo espiratorio que no vuelve a cero antes de la siguiente inspiración | Bajar la frecuencia o alargar el Te (I:E) |
| Ventilación protectora | Vt / peso predicho (de la talla y el sexo que ya pide la pantalla), driving pressure y meseta | Llevar el Vt a 6 mL/kg, mantener la ΔP en 15 cmH2O o menos y la meseta en 30 cmH2O o menos |
| Asincronías paciente-respirador | Formas de onda de presión y flujo | Hoy no aplica: el paciente del banco está sedado y el modo es controlado. Queda prevista para un paciente con esfuerzo |
| Detección temprana de fugas | Diferencia VTi − VTe por ciclo | Revisar el circuito o el manguito antes de que salte la alarma |

Cómo lo soporta la arquitectura:

- El módulo de análisis corre como otro proceso en la misma Raspberry Pi y lee la API o los CSV.
- La ventilación no depende de él. La separación control/procesamiento del enunciado se mantiene: si el análisis
  falla o se cuelga, la pantalla y el control siguen igual.
- La única salida del módulo es una sugerencia de texto que ve el operador.

## 4. Límites de esta etapa

- No hay ningún modelo implementado. Lo que está hecho es el formato de los datos y el punto de conexión.
- La API no tiene autenticación. Alcanza porque solo escucha en `127.0.0.1`; si alguna vez se expone a la red,
  hay que agregar autenticación y cifrado.
- Las curvas son las que manda el control a 25 Hz. Para analizar formas de onda finas (asincronías) haría falta
  más frecuencia, y eso cambia el presupuesto del enlace UART3.
