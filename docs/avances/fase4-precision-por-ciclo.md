# Precision por ciclo: VTe, presion pico y meseta

Fecha: 2026-11-20. Firmware: 0.9-control-aj4. Juego de sensores de las capturas: prueba02.

## Resultado previo

Se ejecutó el verificador sobre las seis capturas de 300 segundos ya guardadas: sano, SDRA, EPOC, adicional1, adicional2 y limitado por presión. Los 464 ciclos evaluados pasaron los tres criterios. Se descartan los primeros cinco ciclos completos de cada captura, como en el informe del banco, y el último ciclo incompleto. No se excluyen ciclos por su error ni se validan solamente medias.

| Captura | Ciclos | Error maximo VTe mL | Error maximo pico cmH2O | Error maximo meseta cmH2O |
|---|---:|---:|---:|---:|
| wokwi09_ajuste4_sano_300s | 94 | 7.500 | 0.179 | 0.185 |
| wokwi09_ajuste4_sdra_300s | 94 | 5.300 | 0.185 | 0.200 |
| wokwi09_ajuste4_epoc_300s | 54 | 2.000 | 0.155 | 0.512 |
| wokwi09_ajuste4_adicional1_300s | 74 | 6.500 | 0.180 | 0.176 |
| wokwi09_ajuste4_adicional2_300s | 54 | 3.200 | 0.132 | 0.286 |
| wokwi09_limitadoporpresion_sdra_300s | 94 | 4.900 | 0.170 | 0.213 |

Las evidencias previas están en docs/evidencias/precision09_ajuste4/. El resumen guarda el SHA-256 de cada captura de entrada. El paquete no modifica firmware, constantes de calibración, banco docente ni capturas.

## Criterios y referencias

Se usan los criterios de medición del documento del proyecto Fase1_para_carril_firmware.pdf:

- VTe: error absoluto <= 4 mL + 15% del volumen real, cuando el real es >50 mL.
- Presión pico y meseta: error absoluto <= 2 cmH2O + 4% del valor real absoluto.

VTe se compara con vt_real_ml, la referencia que usa banco_lib.informe: máximo volumen pulmonar del ciclo menos volumen al primer tick de apertura, con el redondeo del banco a 0.1 mL. No se modifica esa definición ni se sustituye silenciosamente por otra medida de volumen espirado.

El pico se compara con el máximo paw de la verdad del modelo en el ciclo. Los ciclos se delimitan igual que en el informe: apertura después de al menos 30 ticks cerrados. La trama R se asocia por el tick de su contenido, sin usar como identificador del ciclo el tick de recepción, que puede atrasarse.

Para meseta se aplica la regla R2 del firmware: paw al final de 15 ticks de pausa, truncada al Ti restante; si quedan menos de 5 ticks corresponde campo vacío. Se reconstruye la transición I->P con T, las duraciones con P y el final de ciclo con R. La telemetría cada cuatro ticks deja hasta cuatro instantes posibles para el inicio de pausa. Se comprueba el límite frente a TODOS los valores de referencia compatibles: no se elige solo el que más favorece al firmware. Un resultado mixto es INDETERMINADO y no aprueba. Si no hay suficiente referencia temporal, tampoco aprueba.

S(k) se obtiene del estado del modelo al terminar k-1. Por eso la referencia de meseta usa verdad de k-1 para una medición en k. El máximo alveolar de todo el ciclo se conserva como diagnóstico en el CSV, pero no sustituye a paw al final de pausa.

Este verificador es de precisión de las mediciones informadas, no una nueva validación de VT entregado contra consigna ni de alarmas. El caso limitado por presión también debe informar correctamente el volumen que realmente entregó, por lo que se evalúa la precisión de su VTe.

## Ejecutar

Extraer el ZIP sobre la raíz del repo. No requiere Wokwi abierto, Arduino conectado, compilación C++ ni paquetes Python adicionales.

Desde la raíz del repo en PowerShell:

```powershell
python .\firmware\simulacion\verificar_mediciones.py `
  --capturas `
    .\resultados\wokwi09_ajuste4_sano_300s `
    .\resultados\wokwi09_ajuste4_sdra_300s `
    .\resultados\wokwi09_ajuste4_epoc_300s `
    .\resultados\wokwi09_ajuste4_adicional1_300s `
    .\resultados\wokwi09_ajuste4_adicional2_300s `
    .\resultados\wokwi09_limitadoporpresion_sdra_300s `
  --salida .\resultados\precision09_ajuste4
```

Cada entrada puede ser un JSONL exacto o una carpeta; en una carpeta se selecciona el banco_*.jsonl más reciente y se imprime el nombre elegido. Se pueden indicar los archivos exactos para fijar explícitamente una corrida.

Se genera verificacion_mediciones.json y un *_precision.csv por captura, con las mediciones, referencias, tolerancias, errores y estado de cada ciclo. La salida final esperada es:

```text
OK: precision por ciclo verificada en todas las capturas.
```

El resumen debe tener ok=true y los tres estados OK en todos los ciclos. Datos ausentes, resumen R duplicado o faltante, o referencias ambiguas no se ignoran. La corrida debe terminar FIN, cubrir al menos 300 s, tener parámetros constantes y firmware 0.9-control-aj4, sin tramas inválidas ni reinicios y con plazos vencidos dentro del 5%. Las capturas con inyección de fallas se rechazan: este ensayo usa las corridas normales.

Los volúmenes reales <=50 mL o las pausas cortas no permiten aprobar la precisión de esa medición; se registran como no evaluables/pedientes. No se los cuenta silenciosamente como aprobados. En las seis capturas evaluadas todas las mediciones resultaron evaluables.

## Pruebas del verificador

```powershell
python .\firmware\simulacion\test_verificar_mediciones.py
```

Diez regresiones comprobaron límites inclusivos, rechazo de excesos, ausencia de datos, exclusión explícita de volumen <=50 mL, incertidumbre temporal, asociación por tick del contenido de R, rechazo de R duplicada o ausente, agrupación de pulsos y la referencia de modelo anterior a S.
