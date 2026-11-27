<!-- Extraído por documentacion/actualizar.sh de Diseño/fase8_esquema_neumatico.md, sección 8. No editar acá. -->

## 8. Lista de materiales neumáticos

**Criterio de compra (indicado por Santiago).** Primero en plaza; si no hay, un equivalente de plaza que cumpla; si tampoco, del exterior.

**Cómo se buscó (19/11).**
- Mercado Libre Uruguay respondió 403 a la lectura automática: lo que figura de ahí salió del buscador web, con el precio que mostró el buscador.
- Temac (Festo, Bürkert) y Seler (SMC) cotizan por mail y no publican precio (`fase8_esquema_electrico.md` 12).
- Del exterior, el precio y el plazo se piden por cotización.

**Columnas.**
- **Plazo** es un **supuesto** por tipo de proveedor: plaza en stock, 1–3 días; distribuidor de Montevideo por cotización, 1–4 semanas; importación por courier, 2–3 semanas; especial de fábrica (preajuste, limpieza para O2), 4–8 semanas.
- **Precio**: el visto el 19/11/2026, en pesos uruguayos ($) o en dólares (USD).
- **Crítico** = sin la pieza no se ventila, no se detecta una falla o no se cumple un requisito "Must".

**No se duplican.** Las válvulas Y201–Y203 (SMC VX214) y el regulador E/P U203 (MD3100) están en 12.3 de `fase8_esquema_electrico.md`. Los sensores U302–U304 y la celda, en 12.2.

### 8.1 Líneas de gas (cantidad por equipo)

| Ref. | Cant. | Componente | Modelo | Dónde se compra | Precio 19/11 | Plazo | Alternativa | Compatibilidad con O2 | Origen | Crítico |
|---|---|---|---|---|---|---|---|---|---|---|
| — | 2 | Manguera de entrada y conector | Manguera para O2 de soldadura (ISO 3821), con el conector de la toma del hospital | Casas de soldadura; el conector, proveedor de gases medicinales | A cotizar | 1–3 días | Manguera médica ISO 5359 con sonda o NIST, de un proveedor de gases medicinales | Hecha para O2; se limpia por dentro (paso 4) | Plaza | Sí |
| F1 | 1 | Trampa de agua 5 µm, línea de O2 | Filtro de inoxidable 316 con purga manual y FKM, serie inoxidable de Parker/Watts | Distribuidor de Parker del exterior ([PF501, MFCP](https://www.mfcp.com/product/air-preparation/stainless-steel-frls/ss-miniature-series/pf501-miniature-coalescing-filter)) | A cotizar | 2–3 semanas | SMC AF20 con vaso metálico, limpiado (no recomendado: cuerpo de aluminio) | Inoxidable y FKM [A21]; limpieza completa | Exterior | **Sí** |
| F2 | 1 | Coalescente 0,3 µm, línea de O2 | Parker PF501 (inoxidable, 0,3 µm, FKM, purga manual) | Ídem | A cotizar | 2–3 semanas | Ídem, con SMC AFM20 | Ídem | Exterior | **Sí** |
| F3 | 1 | Trampa de agua 5 µm, línea de aire | SMC AF20 con vaso metálico (opción 2) | Seler: [seler.com.uy](https://seler.com.uy/productos/neumatica-y-automatismo/) | A cotizar | 1–4 semanas | Festo MS4-LF (Temac) | Solo aire, antes de CV2. Aluminio, NBR; sin grasa (paso 2) | Plaza | Sí |
| F4 | 1 | Coalescente 0,3 µm, línea de aire | SMC AFM20 con vaso metálico | Seler | A cotizar | 1–4 semanas | Festo MS4-LFM (Temac) | Ídem | Plaza | Sí |
| PR1, PR2 | 2 | Regulador | Regulador de oxígeno para soldadura de latón (ISO 2503), p. ej. [Famabras FRG-116-N](https://www.mercadolibre.com.uy/regulador-de-gas-oxigeno-para-soldadura-famabras-frg-116-n/p/MLU32313587): entrada W21,8×1/14, salida 9/16-18 UNF | Casas de soldadura; Mercado Libre (por buscador) | $1.500–5.000 (rango de los avisos de reguladores de O2 vistos por buscador) | 1–3 días | Regulador de línea (segunda etapa) para O2 de GCE o Harris por un distribuidor de gases | Hecho y armado para O2 | Plaza | **Sí** |
| — | 2 | Adaptador de entrada al regulador | Tuerca W21,8 a la conexión de la manguera | Casas de soldadura | A cotizar | 1–3 días | Adaptador mecanizado de latón | Latón | Plaza | Sí |
| CV1, CV2 | 2 | Antirretorno | Antirretorno de gas ISO 5175-2 de latón, 9/16-18 UNF, para O2 | Casas de soldadura | A cotizar | 1–3 días | WITT (latón, limpio según EIGA 33), importado | Diseñado y limpiado para O2 (hoja WITT) | Plaza | **Sí** |
| PG1, PG2 | 2 | Manómetro 0–4 bar | Manómetro para O2 "sin aceite", Ø 50 mm, rosca 1/4 (**supuesto** de rango) | Casas de soldadura | A cotizar | 1–3 días | Manómetro seco de latón de un distribuidor de gases (no de glicerina: **supuesto**, la glicerina es un orgánico que no conviene en O2) | Rotulado para O2 | Plaza | No |
| OR1, OR2 | 2 + repuestos | Oído de garrafa de 0,8 mm, agrandado a 1,7 mm | Oído de latón de cocina de garrafa, nuevo | [Mercado Libre (por buscador)](https://listado.mercadolibre.com.uy/oidos-para-cocina-a-gas-de-garrafa); ferreterías | $240 el juego de 4 (Super Gas) | 1–3 días | Restricción mecanizada en latón | Latón; desbarbado y limpieza completa | Plaza | **Sí** |
| — | 1 | Mechas de 1,70 mm (oídos) y de 2,80 / 2,85 / 2,90 mm (OR3) | HSS, métrica | Ferreterías | A cotizar | 1–3 días | — | — | Plaza | No |
| OR3 | 1 | Restricción inspiratoria Ø 2,85 mm inicial (D-053) | Niple o tapón ciego de latón G1/4, perforado | Seler o Temac (niple); ferretería (mecha) | A cotizar | 1–7 días | Restricción mecanizada en tornería | Latón; desbarbado y limpieza completa | Plaza | **Sí** |
| — | ~3 m | Caño de cobre 3/8" ACR | Rollo de refrigeración | Casas de refrigeración, Refricom | $2.295–3.090 el rollo de 15 m de 1/4" (por buscador); el de 3/8" a cotizar | 1–3 días | PTFE 8×6 (SMC TL0806, Seler) | Cobre [A21]; limpieza completa | Plaza | Sí |
| — | 1 lote | Racores flare 3/8" y adaptadores 9/16 UNF, G1/8, G1/4 y 1/8 NPT | Latón | Casas de refrigeración (flare); Seler o Temac (G y NPT) | A cotizar | 1–7 días | Racores de compresión de latón | Latón; limpieza completa | Plaza | Sí |

### 8.2 Reservorio y alivios

| Ref. | Cant. | Componente | Modelo | Dónde se compra | Precio 19/11 | Plazo | Alternativa | Compatibilidad con O2 | Origen | Crítico |
|---|---|---|---|---|---|---|---|---|---|---|
| T1 | 1 | Termo de acero inoxidable de 1 L | Doble pared, interior AISI 304, p. ej. [Discovery 1 L](https://www.mercadolibre.com.uy/termo-acero-inoxidable-bala-discovery-1-litro-camping-mate-plateado/p/MLU19132616) o Tramontina 1 L | Mercado Libre (por buscador); bazares | $699–2.390 según la marca (por buscador; Tramontina $1.999) | 1–3 días | Otro termo de inoxidable de 1–1,5 L (rehacer `dimensionado.py --volumen-medido`) | Inoxidable de pared fina a < 0,21 MPa [A21]; prueba de 1,6 bar (D-066) | Plaza | **Sí** |
| — | 1 | Tapón metálico con pasamuros | Disco de latón o inoxidable mecanizado, 5 pasamuros G1/4, junta de silicona o FKM | Tornería (**supuesto**) | A cotizar | 1–2 semanas | Tapón roscado metálico de otro termo de inoxidable con la misma boca, perforado para los pasamuros (**supuesto**: se elige con el termo en la mano) | Latón o inoxidable; FKM | Plaza | **Sí** |
| RV1 | 1 | Alivio del reservorio 0,865 bar ±5 % (D-063) | **Generant VRV** de latón, 1/4", sello de Viton, preajuste de fábrica a 12,5 psig, opción *Cleaned & packed for Oxygen Service* ([página](https://www.generant.com/product/vent-relief-valve/)) | Generant (EE. UU.), por cotización | A cotizar | 4–8 semanas (**supuesto**) | Circle Seal serie 500 de latón, asiento de Viton, ±5 % ([catálogo](https://circleseal.circor.com/sites/circleseal/files/2024-08/complete_catalog.pdf)); Circle Seal L500 ajustada en un banco (sin tolerancia publicada). Swagelok RL3 -SC11 **descartada** (±0,2 bar) | Latón y FKM; comprarla limpia para O2 | Exterior | **Sí** |
| RV2 | 1 | Alivio del circuito 76 cmH2O ±5 % (D-064) | **Circle Seal serie 500**, popoff de 1/4" con deflector (**D500-2M**), latón, asiento de Viton, preajuste de fábrica a 1,08 psig ([catálogo](https://circleseal.circor.com/sites/circleseal/files/2024-08/complete_catalog.pdf)) | Circle Seal Controls (EE. UU.), por cotización | A cotizar | 4–8 semanas (**supuesto**) | Circle Seal L500 a 1,08 psig (sin tolerancia publicada; ajustada en un banco, 5.4) | Latón y FKM; limpieza completa (PL-O2-01) | Exterior | **Sí (RMVS Vent 3d, Must)** |

### 8.3 Línea piloto

| Ref. | Cant. | Componente | Modelo | Dónde se compra | Precio 19/11 | Plazo | Alternativa | Compatibilidad con O2 | Origen | Crítico |
|---|---|---|---|---|---|---|---|---|---|---|
| PR3, PR4 | 2 | Reductor de precisión 0–2 bar | Regulador miniatura de cuerpo metálico, rango ≤ 2 bar (SMC serie IR o ARJ; **modelo y material a confirmar** con Seler) | Seler | A cotizar | 1–4 semanas | Festo LRP/LRMA (Temac) | PR4 ve O2: cuerpo de latón o inoxidable; si es de aluminio, no sirve | Plaza | **Sí** |
| V2 | 1 | Válvula selectora | SMC VR1210F-01 (G1/8). Una hoja de SMC la da en latón niquelado con NBR; distribuidores la listan en aluminio: **confirmar** | Seler | A cotizar | 1–4 semanas | Festo OS-1/8 (Temac), confirmando el material | Latón y NBR en una rama de ≤ 1,2 bar | Plaza | **Sí** |
| U203 | 1 | Regulador E/P | Marsh Bellofram MD3100 | Ver 12.3 de `fase8_esquema_electrico.md` | — | — | — | **Pedirlo limpio para O2** (la hoja lo ofrece), porque ahora puede recibir O2 | Exterior | **Sí** |
| — | 2 m | Tubo PTFE 6×4 para la rama piloto | SMC TL0604 | Seler | A cotizar | 1–4 semanas | Festo PTFE (Temac) | PTFE [N09] | Plaza | No |
| — | 1 | Cinta de PTFE apta para O2 (NPT del MD3100) | Cinta de PTFE de alta densidad especificada para O2 | Exterior (en plaza, solo si su hoja lo dice) | A cotizar | 2–3 semanas | Adaptadores NPT con junta tórica de FKM en la cara | [A21] 5.2.3.7 | Exterior | No |

### 8.4 Circuito del paciente y sensores proximales

| Ref. | Cant. | Componente | Modelo | Dónde se compra | Precio 19/11 | Plazo | Alternativa | Compatibilidad con O2 | Origen | Crítico |
|---|---|---|---|---|---|---|---|---|---|---|
| — / V1 | 1 por paciente | Circuito de una rama de 22 mm con válvula espiratoria activa y línea de control | Intersurgical, circuito de 22 mm con válvula espiratoria y línea de monitoreo, 1,6 m (cat. 5183010, ficha GUDID) o equivalente | Distribuidor de insumos médicos, por cotización | A cotizar | 1–4 semanas | Circuito de una rama con válvula espiratoria de otra marca (Philips/ResMed); **confirmar** que la línea sea de pilotaje de la válvula | Descartable médico | Plaza (distribuidor) o exterior | **Sí** |
| FS1 | 1 por paciente + repuestos | Sensor de flujo proximal | Hamilton Medical 281637 (adulto/pediátrico, de un solo uso, 188 cm) | Distribuidor de Hamilton Medical; la consigna lo da como disponible en plaza [C p. 7] | A cotizar | 1–2 semanas | Hamilton 282049 (260 cm) | Descartable médico (PSU, tubos de PVC) | Plaza | **Sí** |
| F5 | 1 por paciente | Filtro antibacteriano/viral (HMEF) de 22 mm | Provisto aparte (RMVS) | Distribuidor médico | A cotizar | 1–7 días | Filtro bacteriano/viral de 22 mm descartable de otra marca, con resistencia ≤ ~2 cmH2O a 30 L/min (**supuesto**: a confirmar con el distribuidor) | Descartable médico | Plaza | Sí |
| — | 1 | T de 22 mm para la celda de O2 | Adaptador de celda O2 de 22 mm (M16×1) | Distribuidor médico o de SGX | A cotizar | 2–3 semanas | T mecanizada en latón con rosca M16×1 | Latón o plástico médico | Exterior | Sí |
| — | 1 | Conector de salida macho de 22 mm (ISO 5356-1), metálico | Latón o inoxidable | Tornería o distribuidor médico | A cotizar | 1–2 semanas | Conector cónico de 22 mm metálico de repuesto de un equipo de anestesia (distribuidor médico) | Latón o inoxidable | Plaza | Sí |
| — | 1 m | Tubo de silicona 3 mm DI (MPX5100DP y MPX5010DP) | Grado médico o alimentario | Plaza (electronica.uy o insumos médicos) | A cotizar | 1–3 días | Tubo de PTFE con adaptadores | Silicona a baja presión [N09] | Plaza | No |

---

