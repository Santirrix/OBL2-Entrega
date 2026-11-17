# Firmware base en modo ingeniería

Abrir `firmware_base/firmware_base.ino` en Arduino IDE y seleccionar Arduino Uno.
Este sketch responde al banco con todos los actuadores simulados cerrados.

## Prueba de parser y sesión

Desde `firmware/`, con un compilador C++ de escritorio:

```sh
g++ -std=c++11 -Wall -Wextra -Werror -Itests tests/sesion.cpp -o prueba_sesion
./prueba_sesion
```

La prueba usa el sketch real con un puerto serie y un reloj simulados.
Comprueba presentación, inicio, campos faltantes o vacíos, checksum inválido,
desborde de línea, recuperación, orden A/T, cierre y nueva sesión.

El ensayo físico con el banco requiere Arduino Uno y el puerto COM
correspondiente. Cerrar el Monitor Serie antes de ejecutarlo. Los tiempos y
plazos del banco se comprueban en ese ensayo.
