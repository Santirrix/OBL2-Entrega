# Puesta en marcha en la Raspberry Pi 4

Pasos para que la interfaz corra en la RPi con el Uno real. **Todavía no se probó en la placa**: cuando se pruebe, corregir lo que no ande.

## 1. UART y PWM

En `/boot/firmware/config.txt` (Raspberry Pi OS Bookworm), al final:

```
enable_uart=1
dtoverlay=disable-bt
dtoverlay=pwm,pin=18,func=2
```

- `disable-bt` libera la UART de GPIO14/15, que en la Pi 4 usa el Bluetooth. Después: `sudo systemctl disable hciuart`.
- Sacar la consola de Linux de la UART, que si no le manda el login al Uno: `sudo raspi-config` → Interface Options → Serial Port → *login shell*: **No**, *hardware*: **Sí**.
- El overlay de PWM habilita GPIO18 para la alarma sonora (`sonido.py` la maneja por `/sys/class/pwm/pwmchip0`).

Reiniciar. Debe existir `/dev/serial0`.

## 2. Dependencias

```
cd procesamiento
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Si pip no encuentra PySide6 para la RPi, instalarlo desde apt (PySide6, pyqtgraph y pyserial vienen en Debian 12) y crear el venv con `--system-site-packages`.

## 3. Correr

```
.venv/bin/python interfaz.py --puerto /dev/serial0 --usuario <quien opera> --pantalla-completa
```

Los logs quedan en `procesamiento/registros/`.

## 4. Verificar

- **Sonido:** si arriba aparece "⚠ Sin sonido de alarma", no se pudo abrir el PWM. Revisar el overlay. Si da *Permission denied*, el usuario necesita permiso sobre `/sys/class/pwm` (regla de udev o correrlo como servicio).
- **Enlace:** con el Uno conectado, arriba a la derecha tiene que decir "● Recibiendo datos".
- **Prueba de integración**, con el banco corriendo: `python ../banco_pruebas_estudiantes/banco_pruebas/comparar_logs.py --banco <banco_*.jsonl> --procesamiento registros/<log>.jsonl`. Para que mida bien la demora, la hora de la RPi y la de la PC del banco tienen que estar sincronizadas.

## Pendiente de probar en la placa

- Que pip consiga PySide6 para aarch64, o los nombres exactos de los paquetes de apt.
- Los permisos del PWM.
- El arranque automático de la interfaz al prender la RPi.
