# Puesta en marcha en la Raspberry Pi 4

Pasos para que la interfaz corra en la RPi con el Uno real. **Todavía no se probó en la placa**: todo lo de este archivo está a probar, y cuando se pruebe hay que corregir lo que no ande.

## 1. UART y PWM

En `/boot/firmware/config.txt` (Raspberry Pi OS Bookworm), al final:

```
enable_uart=1
dtoverlay=disable-bt
dtoverlay=pwm,pin=18,func=2
dtparam=audio=off
```

- `disable-bt` libera la UART de GPIO14/15, que en la Pi 4 usa el Bluetooth. Después: `sudo systemctl disable hciuart`.
- Sacar la consola de Linux de la UART, que si no le manda el login al Uno: `sudo raspi-config` → Interface Options → Serial Port → *login shell*: **No**, *hardware*: **Sí**.
- El overlay de PWM habilita GPIO18 para la alarma sonora (`sonido.py` la maneja por `/sys/class/pwm/pwmchip0`).
- `dtparam=audio=off` apaga el audio analógico, que usa el mismo periférico PWM y podría pisar la alarma. A confirmar en la placa; la interfaz no usa ese audio.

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

## 3 bis. Arranque automático

Hace falta: el Uno da COM_FALLA a los 1,5 s de encender si nadie contesta sus S, y su buzzer suena sin parar hasta que la interfaz contesta 3 seguidos. Cuanto antes arranque la interfaz, menos suena.

1. `sudo raspi-config` → System Options → Boot / Auto Login → *Desktop Autologin*.
2. Arrancar la interfaz con el escritorio. En Bookworm con labwc (el escritorio por defecto en las versiones nuevas), agregar una línea a `~/.config/labwc/autostart`:

   ```
   /home/<usuario>/OBL2-Entrega/procesamiento/.venv/bin/python /home/<usuario>/OBL2-Entrega/procesamiento/interfaz.py --puerto /dev/serial0 --pantalla-completa &
   ```

   Con el escritorio X11/LXDE, en cambio, crear `~/.config/autostart/respirador.desktop`:

   ```
   [Desktop Entry]
   Type=Application
   Name=Respirador
   Exec=/home/<usuario>/OBL2-Entrega/procesamiento/.venv/bin/python /home/<usuario>/OBL2-Entrega/procesamiento/interfaz.py --puerto /dev/serial0 --pantalla-completa
   ```

## 3 ter. Apagado

Cuando abren el interruptor, la interfaz sigue al control (`PROTOCOLO_RPI.md`):

- Si estaba ventilando, el operador confirma el fin de la ventilación en pantalla.
- Después la interfaz cierra el registro, hace `os.sync()` y pide la Q. Con la Q, el Uno corta la alimentación.
- Si a los 5 s la RPi sigue prendida, la interfaz llama a `systemctl poweroff`. Hay que verificar que logind se lo permita al usuario de la sesión de escritorio, sin contraseña. Si no, agregar una regla de polkit.

## 4. Verificar

- **Sonido:** si arriba aparece "⚠ Sin sonido de alarma", no se pudo abrir el PWM. Revisar el overlay. Si da *Permission denied*, el usuario necesita permiso sobre `/sys/class/pwm` (regla de udev o correrlo como servicio).
- **Enlace:** con el Uno conectado, arriba a la derecha tiene que decir "● Recibiendo datos". "● Enlace, sin medidas" significa que llegan los S pero no las curvas (por ejemplo, después del fin de la ventilación).
- **Prueba de integración**, con el banco corriendo: `python ../banco_pruebas_estudiantes/banco_pruebas/comparar_logs.py --banco <banco_*.jsonl> --procesamiento registros/<log>.jsonl`. Para que mida bien la demora, la hora de la RPi y la de la PC del banco tienen que estar sincronizadas.

## Pendiente de probar en la placa

- Que pip consiga PySide6 para aarch64, o los nombres exactos de los paquetes de apt.
- Los permisos del PWM.
- El arranque automático de la interfaz al prender la RPi (labwc o LXDE, según la imagen).
- `dtparam=audio=off` y que la alarma suene bien con el audio apagado.
- El apagado completo con el interruptor real: F, Q, corte, y `systemctl poweroff` sin contraseña.
