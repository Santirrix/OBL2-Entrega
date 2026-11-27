# Saturacion del sensor de flujo: ensayo de falla inyectada

Fecha: 2026-11-20. Firmware: 0.9-control-aj4, sin modificaciones.

## Alcance

El escenario llamado saturacion de la matriz de PC no acredita que el sensor alcance su limite. Este ensayo inyecta deliberadamente una sola muestra dp=-30000 cuentas (-500 Pa a escala 60) por espiracion elegible entre los segundos 12 y 18. Permite comprobar el requisito de publicar VTe vacio cuando se satura dp en espiracion y recuperar VTe numerico en ciclos siguientes.

Se modifica la lectura enviada al firmware a traves de un envoltorio Python. El modelo fisico y los archivos del banco docente se conservan. Es una prueba de inyeccion de falla, no una saturacion fisica causada por el paciente. No se usa el informe de esta prueba para validar precision de volumen: se evalua el tratamiento del dato invalido.

La inyeccion requiere telemetria E reciente, flujo fisico negativo y evita la frontera inicial de cada respiracion. El checksum de S se genera con la funcion original del banco; la muestra alterada y el evento de inyeccion quedan registrados en el JSONL.

## Instalacion y configuracion

Extraer el ZIP sobre la raiz del repositorio. Se agregan cuatro scripts en firmware/simulacion; se utiliza el banco_wokwi.py existente. No se reemplaza firmware ni configuracion de Wokwi.

Conservar en configuracion.cpp:

```cpp
int vt_ml    = 400;
int fr_x10   = 200;
int ie_x10   = 20;
int peep_x10 = 150;
int plim_x10 = 350;
int fio2_pct = 100;
```

Son los mismos valores del ensayo limitado por presion anterior, pero se selecciona paciente sano en el banco. Mantener ENSAYO_UART_SOFTWARE=1 y ENSAYO_BLOQUEO_WATCHDOG=false. Si se cambia configuracion.cpp, exportar nuevamente el HEX de Uno y actualizar su ruta antes de reiniciar Wokwi. La version debe seguir siendo 0.9-control-aj4.

## Ejecutar desde la raiz del repo

Con Wokwi recien iniciado, ejecutar en la terminal que funciono con los ensayos anteriores:

```powershell
python .\firmware\simulacion\banco_wokwi_saturacion.py `
  --puerto rfc2217://localhost:4000 `
  --equipo .\equipo.json `
  --escenario sano `
  --modo prueba `
  --sensores prueba02 `
  --semilla 2 `
  --duracion 60 `
  --rapido `
  --sin-procesamiento `
  --salida .\resultados\wokwi09_saturacion_inyectada_60s
```

La ventana 12-18 s es predeterminada. Puede indicarse con --sat-desde y --sat-hasta; no es necesario modificarlos para esta prueba.

## Comprobar la captura

```powershell
$capturaSat = Get-ChildItem .\resultados\wokwi09_saturacion_inyectada_60s\banco_*.jsonl |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 1

python .\firmware\simulacion\verificar_saturacion.py $capturaSat.FullName `
  --salida .\resultados\wokwi09_saturacion_inyectada_60s\verificacion_saturacion.json
```

El verificador exige muestras S con -30000 realmente registradas, resumenes R de las respiraciones correspondientes con vte_ml=null y vti_ml numerico, valores numericos en los ciclos no afectados, y al menos dos ciclos de recuperacion. Rechaza VTe=0 como sustituto de vacio. Tambien exige FIN, firmware esperado, cero tramas invalidas, cero reinicios y plazos vencidos dentro del 5%.

En el protocolo R el VTe vacio se representa con un campo sin caracteres entre dos comas. En el JSONL el parser del banco lo representa como null; en ciclos_*.csv, vte_firmware queda vacio. El informe promedio no alcanza para comprobar esta condicion.

## Verificacion previa en PC

Se ejecuto el mismo firmware real compilado para escritorio contra el banco, durante 60 segundos, con la misma inyeccion. Resultado: FIN, cero tramas invalidas y atrasadas, 3 muestras inyectadas, VTe vacio en 3 resumenes, con valores numericos antes y despues. Se incluyen el resultado y un extracto minimo del registro en docs/evidencias/saturacion_inyectada_host/.

El verificador paso cinco pruebas: acepta vacio con recuperacion y rechaza cero, ausencia de inyeccion, falta de recuperacion y muestra no saturada. La ejecucion en Wokwi queda pendiente de la captura del usuario.
