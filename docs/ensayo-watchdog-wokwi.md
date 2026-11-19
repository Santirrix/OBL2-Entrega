# Ensayo watchdog en Wokwi

1. Copiar firmware/ al repo. En configuracion.h poner
   ENSAYO_BLOQUEO_WATCHDOG = true.
2. Exportar binarios para Uno desde Arduino IDE. Usar el HEX sin bootloader.
3. Ajustar firmware y elf en simulacion/wokwi.toml a los binarios recién generados.
4. Reiniciar Wokwi desde cero y mantener visible la pestaña. Detener banco Python.
5. Desde la raíz del repo ejecutar:

~~~powershell
python .\firmware\simulacion\probar_watchdog.py --puerto rfc2217://localhost:4000 --salida .\resultados\watchdog_03\tramas.jsonl
~~~

El script simula al emisor de lecturas S únicamente para este ensayo. Negocia
H/K/P, envía ticks 0 a 50 y espera un nuevo H después del bloqueo deliberado.
Renegocia y comprueba E WATCHDOG y A con buzzer=1 en dos ticks consecutivos.
Guarda las tramas y tiempos de PC en JSONL. Un reinicio solo no basta para pasar.

El bloqueo ocurre después de responder A al tick 50 y vaciar el transmisor.
El watchdog está configurado a 2 segundos simulados. El tiempo real puede variar
según la velocidad del simulador. El script permite 30 s reales por espera.

La activación se observa en A: el firmware en modo ingeniería no escribe en
un pin de buzzer físico. El banco interpreta ese campo como actuador simulado.

Resultado esperado: OK: reinicio automático, evento WATCHDOG y buzzer=1 persistente.
Si no aparece H, revisar que el HEX de prueba está actualizado y la pestaña
visible. Si aparece H pero se informa REINICIO o buzzer=0, conservar el JSONL:
la identificación de causa requiere revisión. Usar HEX sin bootloader en Wokwi.

Finalizado el ensayo, cambiar ENSAYO_BLOQUEO_WATCHDOG a false, exportar de nuevo
y reiniciar Wokwi. Esto elimina el bloqueo deliberado de la compilación normal.

Validaciones realizadas durante la preparación: prueba C++ normal y con causa
simulada correctas; sintaxis Python y roundtrip de checksum correctos.
La ejecución AVR y este ensayo completo en Wokwi quedan pendientes del usuario.
