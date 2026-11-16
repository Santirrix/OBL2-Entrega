# Banco de pruebas – Obligatorio 2, Opción A

Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026

Simula el equipo neumático, los sensores y un paciente virtual, y se conecta por
USB al módulo de control (Arduino Uno). El modelo, el protocolo, los escenarios y
los formatos de registro están definidos en el **Manual de diseño del banco de
pruebas**.

## Instalación

Requiere Python 3.9 o superior (en Windows se recomienda 3.11 o superior, por la
precisión de los temporizadores).

```
pip install -r requirements.txt
```

## Uso

1. Completar `equipo.json` (copia de `equipo_ejemplo.json`) con los valores del diseño.
2. Cargar en el Arduino un firmware en modo ingeniería (ver `ejemplo_arduino/`).
3. Cerrar el Monitor Serie del IDE de Arduino: el puerto no puede estar abierto dos veces.
4. Ejecutar el banco:

```
python banco.py --listar-puertos
python banco.py --puerto COM3 --equipo equipo.json --escenario sdra --sensores lote01
python banco.py --puerto COM3 --equipo equipo.json --escenario sano --evento desconexion@60 --evento fin_evento@90
python banco.py --puerto COM3 --equipo equipo.json --modo jeringa --sensores lote01
python banco.py --puerto COM3 --equipo equipo.json --modo calibracion_o2 --sensores lote01
```

Opciones útiles:

| Opción | Descripción |
|---|---|
| `--duracion` | Segundos de simulación (300 por defecto). |
| `--sin-procesamiento` | El módulo de procesamiento no está conectado: COM_FALLA es esperable. |
| `--rapido` | No espera el tiempo real: avanza en cuanto llega cada trama A. Sirve para pruebas largas, siempre que el firmware use el tick como base de tiempo. |
| `--salida` | Carpeta de resultados (`salida/` por defecto). |
| `--semilla` | Fija el ruido de los sensores para repetir exactamente una prueba. |

Eventos disponibles: `fuga[:R]`, `desconexion`, `aumento_r[:factor]`, `caida_o2[:bar]`,
`caida_aire[:bar]`, `falla_alimentacion` y `fin_evento` (revierte el último evento).
Se escriben como `nombre[:parámetro]@segundos`.

## Resultados

En la carpeta de salida quedan:

- `banco_*.jsonl`: registro completo (valores reales, lecturas, actuadores, tramas, eventos y errores).
- `muestras_*.csv`: una fila por tick para graficar.
- `ciclos_*.csv`: una fila por ciclo ventilatorio, con los valores reales y los informados por el firmware.
- `informe_*.txt`: verificación automática (volumen, presiones, FiO2, consumo, alarmas y comunicación).

## Prueba de integración

```
python comparar_logs.py --banco salida/banco_..._sano.jsonl --procesamiento log_procesamiento.jsonl
```

## Ejemplo para Arduino

`ejemplo_arduino/ejemplo_protocolo/ejemplo_protocolo.ino` muestra la presentación,
la validación de las tramas y la respuesta a cada trama S. No ventila: es un punto
de partida.

## Problemas frecuentes

- **No se recibe la trama H:** el firmware no está en modo ingeniería, la velocidad no es
  250000 baudios o el Monitor Serie está abierto.
- **Muchos plazos vencidos:** el lazo del firmware se bloquea (`delay()`, esperas, `String`)
  o envía demasiadas tramas por tick.
- **Tramas inválidas:** revisar el cálculo del checksum y que ninguna trama supere 64 caracteres.
