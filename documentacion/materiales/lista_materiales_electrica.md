<!-- Extraído por documentacion/actualizar.sh de Diseño/fase8_esquema_electrico.md, sección 12. No editar acá. -->

## 12. Lista de componentes para la lista de materiales

Crítico = sin él no se ventila o no se detecta una falla, o tiene plazo largo.

**Criterio de compra (19/11, indicado por Santiago).**
- Los componentes electrónicos se buscan primero en tres tiendas de Montevideo: electronica.uy, Fable y Bertoni y Robotec. Si una tienda no tiene la pieza, se busca un equivalente que cumpla lo que pide el circuito. Si tampoco hay equivalente, se compra en Digi-Key.
- Las válvulas se compran a los distribuidores de neumática de Montevideo.
- El regulador E/P se compra en Digi-Key; si Digi-Key no lo tiene, en otra tienda de Estados Unidos.

**Cómo se buscó (19/11).**
- electronica.uy, con su buscador y con el buscador web. Parte de las páginas respondió con error 503, así que lo que figura como "no se encontró" en esta tienda es por búsqueda web y conviene confirmarlo en el sitio.
- Fable y Bertoni no deja leer su sitio en forma automática. Sus productos se buscaron por el buscador web.
- La página de Robotec estaba en mantenimiento ("Estamos haciendo mejoras"), sin catálogo. Ningún componente sale de ahí.
- Digi-Key tampoco deja leer sus páginas en forma automática. Sus enlaces son búsquedas por número de parte: el stock y el precio se ven al abrirlos.

**Columnas.** "Modelo (esquema)" es lo que dice el esquema. "Se compra" es la pieza que se compra; cuando la de plaza es un equivalente, la columna dice por qué sirve. Los precios son los publicados el 19/11. La tienda muestra "$" sin aclarar la moneda: pesos en electronica.uy (**supuesto**) y dólares en Fable y Bertoni, que los publica como USD. Donde no hay precio publicado (Digi-Key no deja leer sus páginas; los distribuidores y Marsh cotizan por mail), la columna dice **A cotizar**.

**Plazo** (agregado el 20/11, R8-09). Es un **supuesto** por tipo de proveedor, con el mismo criterio que la lista del esquema neumático (`fase8_esquema_neumatico.md` 8):
- plaza, en stock: 1–3 días;
- distribuidor de Montevideo, por cotización: 1–4 semanas;
- importación por courier (Digi-Key): 2–3 semanas;
- especial de fábrica: 4–8 semanas.

**Distribuidores de neumática** (cotizan por mail; no publican precio ni stock):
- **Temac S.A.**: Festo Uruguay y Bürkert. Isabela 3264, tel. 2218 8017, ventas@temac.com.uy. [temac.com.uy](https://temac.com.uy/category/neumatica-y-electroneumatica/).
- **Seler S.A.**: distribuidor exclusivo de SMC. Bvar. José Batlle y Ordóñez 2397, tel. 2486 3476, seler@seler.com.uy. [seler.com.uy](https://seler.com.uy/productos/neumatica-y-automatismo/).

#### 12.1 Alimentación y control

| Ref. | Componente | Modelo (esquema) | Se compra | Precio 19/11 | Plazo | Alternativa | Crítico |
|---|---|---|---|---|---|---|
| PS101 | Fuente con cargador y UPS, 13,8 V 100 W | Mean Well PSC-100A-C | [Digi-Key](https://www.digikey.com/en/products/result?keywords=PSC-100A-C) (no se encontró en plaza) | A cotizar | 2–3 semanas | PSC-100A (sin gabinete) + caja | **Sí** |
| BT101 | Batería VRLA 12 V 9 Ah (carga ≥ 2,5 A) | Ritar RT1290 | Kaise 12 V 9 Ah, [Fable y Bertoni](https://fabletybertoni.com/product/bateria-12v-9a-kaise/). Equivalente en tensión y capacidad; **falta confirmar** con su hoja que admite 2,5 A de carga | USD 42 | 1–3 días | Ritar RT1290 por un distribuidor; Yuasa NP12-12 (no la NP7-12) | **Sí** |
| PS102 | DC/DC aislado 5 V 5 A | Mean Well SD-25A-5 | [Digi-Key](https://www.digikey.com/en/products/result?keywords=SD-25A-5) | A cotizar | 2–3 semanas | SD-50A-5; RSD-30G-5 | Sí (RPi) |
| PS103 | DC/DC aislado 24 V 1,1 A (riel de las válvulas y del E/P), ajustado a 23,5 V con su preset | Mean Well SD-25A-24 | [Digi-Key](https://www.digikey.com/en/products/result?keywords=SD-25A-24) | A cotizar | 2–3 semanas | SD-50A-24 (misma serie, 50 W; confirmar) | **Sí** (las tres válvulas y el E/P) |
| Q101 | MOSFET P del apagado suave, en el lado alto del bus (7.7) | IRF4905PbF | [Digi-Key](https://www.digikey.com/en/products/result?keywords=IRF4905PBF). Agregado el 20/11; no se buscó en las tiendas de plaza | A cotizar | 2–3 semanas | IRF4905SPbF (la misma pastilla en D²PAK), o un MOSFET P con Vds ≥ 30 V, Vgs ±20 V y ≤ 20 mΩ con −10 V | **Sí** (sin él no hay bus) |
| U101 | Regulador lineal de 9 V | L7809CV | 7809 TO-220, [electronica.uy](https://www.electronica.uy/?s=7809&post_type=product) o [Fable y Bertoni](https://fabletybertoni.com/product/7809/) | $40 / USD 0,85 | 1–3 días | MC7809CTG ([Digi-Key](https://www.digikey.com/en/products/result?keywords=MC7809CTG)) | Sí |
| A201 | Arduino Uno R3 | Arduino A000066 | Tarjeta UNO R3 THT, [electronica.uy](https://www.electronica.uy/producto/robotica/tarjetas-de-desarrollo/tarjetas-de-desarrollo-compatibles/tarjeta-uno-r3-tht-con-cable-usb/). Es un clon con ATmega328P DIP; **falta confirmar** que su regulador de 5 V da ≥ 800 mA | A cotizar | 1–3 días | Original A000066 ([Digi-Key](https://www.digikey.com/en/products/result?keywords=A000066)) | **Sí** |
| Q201–Q203 | MOSFET N de nivel lógico | IRLZ44NPBF | IRLZ44N TO-220, [electronica.uy](https://www.electronica.uy/producto/componentes/transistores/mosfet/irlz44-tmos-n-47a-55v-0-022r-nivel-logicoto220/) | $80 | 1–3 días | IRLB8721PBF ([Digi-Key](https://www.digikey.com/en/products/result?keywords=IRLB8721PBF)) | **Sí** |
| D201–D203 | Diodo de rueda libre | UF4007 | 1N4007 (no hay UF4007 en plaza), [electronica.uy](https://www.electronica.uy/producto/componentes/diodos-y-tiristores/rectificadores/1n4007-dir-rectificador-1a-1000v-10-unidades/) o [Fable y Bertoni](https://fabletybertoni.com/product/1n4007-1000v-1a-10-unidades/). Sirve: con la válvula se conmuta unas pocas veces por segundo, así que la recuperación lenta no pesa | A cotizar | 1–3 días | UF4007 ([Digi-Key](https://www.digikey.com/en/products/result?keywords=UF4007)) | Sí |
| U202 | Operacional doble | LM358B | LM358BIDR, [Digi-Key](https://www.digikey.com/en/products/result?keywords=LM358BIDR). El LM358 clásico de plaza no alcanza: con la escala del MD3100, 75 cmH2O piden 7,4 V de orden, y el clásico garantiza solo 6,5 V con el bus en 9,5 V (~66 cmH2O) | A cotizar | 2–3 semanas | LM358P, [electronica.uy](https://www.electronica.uy/producto/componentes/circuitos-integrados/lineales/lm358p-lin00358-amp-op-dual-fuente-unica-8/) ($70), o LM358N, [Fable y Bertoni](https://fabletybertoni.com/product/lm358n/), con ese límite al final de la batería; OPA2171AID | Sí |
| Q102, Q204 | MOSFET N del buzzer de falla y de la retención de la alimentación (7.7) | BSS138 | 2N7000 TO-92, [electronica.uy](https://www.electronica.uy/producto/componentes/transistores/efecto-de-campo/2n7000-tec-power-canal-n/). Su compuerta se maneja con 5 V; según la tienda, tiene unos 5 Ω de Rds(on), lo que con 25 mA da ~0,13 V de caída (**confirmar con su hoja**) | A cotizar | 1–3 días | BSS138 ([Digi-Key](https://www.digikey.com/en/products/result?keywords=BSS138)) | Sí |
| Q401, Q402 | MOSFET N del conversor de nivel | BSS138 | [Digi-Key](https://www.digikey.com/en/products/result?keywords=BSS138). No hay equivalente en plaza: la compuerta va a 3,3 V y el 2N7000 tiene un Vgs(th) de hasta 3 V | A cotizar | 2–3 semanas | 2N7002 no sirve aquí (Vgs(th) de hasta 2,5 V) | Sí |
| BZ201 | Módulo buzzer activo 5 V | KY-012 | [electronica.uy, MK0077](https://www.electronica.uy/producto/robotica/robotica-robotica/modulo-buzzer-activo/) | $120 | 1–3 días | Buzzer activo de 5 V suelto, con el mismo cableado | Sí |
| Q403 | MOSFET N de 2,5 V | AO3400A | [Digi-Key](https://www.digikey.com/en/products/result?keywords=AO3400A). No hay equivalente en plaza que tenga Rds(on) garantizado con la compuerta a 3,3 V | A cotizar | 2–3 semanas | Si2302CDS ([Digi-Key](https://www.digikey.com/en/products/result?keywords=SI2302CDS)) | Sí |
| LS401 | Parlante 40 mm 8 Ω 0,5 W | — | [electronica.uy, A3246](https://www.electronica.uy/producto/robotica/accesorios-y-prototipado/parlante-40mm-8-ohm-0-5w/) | $70 | 1–3 días | Cualquier parlante de 8 Ω ≥ 0,25 W | **Sí** (alarma clínica) |
| R407 | Resistencia 27 Ω **1 W** | — | [Digi-Key](https://www.digikey.com/en/products/result?keywords=27%20ohm%201W%20axial). Los kits de 1 W de la tienda local no traen 27 Ω | A cotizar | 2–3 semanas | — | No |
| D401 | Schottky | 1N5819 | [electronica.uy](https://www.electronica.uy/producto/componentes/diodos-y-tiristores/schottky/1n5819-dis-diodo-schottky-1a-40v/) | $20 | 1–3 días | SS14 | No |
| D204 | Diodo de señal | 1N4148 | [electronica.uy](https://www.electronica.uy/?s=1N4148&post_type=product) (paquete de 10) o [Fable y Bertoni](https://fabletybertoni.com/product/1n4148/) | $50 / USD 0,30 | 1–3 días | 1N914 | No |

#### 12.2 Sensores y acondicionamiento

Ninguno de estos componentes apareció en las tres tiendas, así que se compran en Digi-Key.

| Ref. | Componente | Modelo (esquema) | Se compra | Precio | Plazo | Alternativa | Crítico |
|---|---|---|---|---|---|
| U301 | Operacional de deriva cero | AD8628ARZ | [Digi-Key](https://www.digikey.com/en/products/result?keywords=AD8628ARZ) | A cotizar | 2–3 semanas | OPA333AID; MCP6V01-E/SN (D-036) | **Sí** |
| U302 | Transductor de presión de vía aérea | MPX5010DP | [Digi-Key](https://www.digikey.com/en/products/result?keywords=MPX5010DP) | A cotizar | 2–3 semanas | MPXV5010DP | **Sí** |
| U303 | Transductor de presión del reservorio | MPX5100DP | [Digi-Key](https://www.digikey.com/en/products/result?keywords=MPX5100DP) | A cotizar | 2–3 semanas | MPXV5100DP | **Sí** |
| U304 | Sensor de presión diferencial | SDP810-500Pa | [Digi-Key](https://www.digikey.com/en/products/result?keywords=SDP810-500PA) | A cotizar | 2–3 semanas | SDP800-500Pa | **Sí** |
| Celda | Celda galvánica de O2 | SGX-VOX (importada, 5 a 8 semanas) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=SGX%20oxygen%20sensor) (confirmar el modelo; si no lo tiene, distribuidor de SGX) | A cotizar | 5–8 semanas (importada) | AOX; una de repuesto | **Sí** |

#### 12.3 Válvulas y regulador E/P

| Ref. | Componente | Se compra | Precio | Plazo | Por qué ese modelo | Alternativa | Crítico |
|---|---|---|---|---|---|
| Y201, Y202 (V_O2, V_AIRE) | Solenoide 2/2 NC de acción directa, 24 V CC. Uso con O2: **supuesto** (el catálogo no lo lista; R8-08) | **SMC VX214BAA**: versión "para vacío medio" (VX2□4), que el catálogo da también para uso con presión y con aire (nota *2). Se elige esa variante por su cuerpo de latón C37 (D-055): la VX210, para aire, tiene cuerpo de aluminio o de resina; G1/8, orificio de 3 mm, latón C37, juntas FKM, **sin aceite de fábrica** ("desengrase y lavado de las piezas en contacto con el fluido", pág. 35), fuga ≤ 10⁻⁶ Pa·m³/s, 0–0,6 MPa, bobina de 24 V CC con cable (código A, tensión estándar), 4,5 W. **En plaza:** Seler (distribuidor exclusivo de SMC), por cotización. **Confirmar con Seler:** precio y plazo. [catálogo SMC VX21/22/23](https://static.smc.eu/pdf/VX21-22-23-D_EU.pdf), págs. 3, 10 y 11; copia en `datasheets/SMC_VX21-22-23_catalogo.pdf` | A cotizar | 1–4 semanas (Seler; si no hay stock, importación de SMC) | Se consigue en plaza y tiene hoja completa. Su C = 1,05 dm³/(s·bar) y b = 0,68 (pág. 10): en serie con el oído de 1,70 mm, la línea entrega como mucho 0,1 % menos que en el banco (D-059, `fase8_esquema_neumatico.md` 2.1). Los 0,6 MPa cubren el regulador (2,5 bar) y, si el regulador falla abierto, la red del hospital (4,5 bar). La bobina de 24 V se alimenta de PS103 (24 V ± 1 %, 4.1). "Sin aceite" no es "limpia para O2": se inspecciona y, si hace falta, se limpia con PL-O2-01 (`fase8_esquema_neumatico.md` 3.3 y 4). **El catálogo no lista el O2 entre los fluidos aplicables** ("Air, Water, Oil, Steam" y vacío medio, pág. 1). El uso con hasta 100 % de O2 es un **supuesto** apoyado en los materiales (latón y FKM) y en PL-O2-01. **Preguntar a Seler** si SMC tiene una versión para O2 | **Bürkert 6013, versión analítica de 24 V CC, art. 137828**: G1/8, 2,5 mm, 0–10 bar, latón y FKM, sin aceite ni grasa (DS6013, pág. 20); kv 0,16, pierde hasta 3,9 %. Su bobina es de **8 W** (DS6013, pág. 20), no de 4,5 W: con el E/P también en PS103 (26/11), dos abiertas a la vez llevan PS103 al 85 % y las tres, al 116 %, por encima de su corriente nominal. Si se usara, PS103 pasaría a la SD-50A-24. En el presupuesto, 0,85 × 8 / 0,75 = 9,1 W, apenas más que la cota de 8,8 W (4.2 y 4.3; R8-16). Declara "neutral gases", no O2. El conector se pide aparte (tipo 2518). En plaza por Temac, por cotización; afuera por [Bürkert USA](https://www.burkert-usa.com/en/type/6013). [Hoja DS6013](https://www.burkert.com/en/Media/plm/DTS/DS/ds6013-standard-us-en.pdf). **Preguntar a Temac:** precio y plazo de la 137828 y del conector 2518 | **Sí** |
| Y203 (V_INSP) | Solenoide 2/2 NC de acción directa, 24 V CC, paso mayor que el orificio equivalente | **SMC VX214FAA**: misma versión, G1/4, orificio de 5 mm, latón C37, FKM, sin aceite de fábrica, 0–0,2 MPa, 24 V CC con cable (código A), 4,5 W. **En plaza:** Seler, por cotización. **Confirmar con Seler:** precio y plazo. [catálogo SMC VX21/22/23](https://static.smc.eu/pdf/VX21-22-23-D_EU.pdf), págs. 3, 10 y 11 | A cotizar | 1–4 semanas (Seler; si no hay stock, importación de SMC) | Es de acción directa: abre con 0 bar de diferencia. Su C = 2,20 dm³/(s·bar) y b = 0,39 (pág. 10) dejan pasar 226 L/min solos; el conjunto se completa con una restricción OR3 de 2,85 mm (D-053). Los 0,2 MPa casi duplican los 1,033 bar del reservorio en la peor falla (línea trabada y RV1 en +5 %, D-063; hasta el 20/11, 0,975 bar). Usa la misma bobina (tamaño 1) que Y201 e Y202: un solo repuesto. La VX224 de 4 mm también sirve, pero gasta 7 W | **Bürkert 6013, versión analítica de 24 V CC, art. 137832**: G1/4, 4 mm, 0–1,5 bar, latón y FKM, sin aceite ni grasa (DS6013, pág. 20); kv 0,30, con OR3 de 3,35 mm. Bobina de 8 W (ver Y201). Conector aparte (tipo 2518). En plaza por Temac, por cotización; afuera por Bürkert USA. **Preguntar a Temac:** precio y plazo de la 137832 y del conector 2518 | **Sí** |
| U203 | Regulador electrónico de presión con lazo interno, mando 0–10 V | **Marsh Bellofram MD3100** (línea médica de la familia T3110), a [Marsh Medical](https://marsh-medical.com) (Newell, Virginia Occidental, EE. UU.) por cotización: customerRFQ@marshbellofram.com. Código según la tabla del T3110: **1 0 T E 0 W 040 D 0 0 00** + **versión de falla hacia abajo** (especial, se pide aparte). [Ficha MD3100](https://damapi.marshbellofram.com/uploads/MD_3100_Medical_Battle_Card_8_26_24_f65485ae9a.pdf) y [hoja T3110/T3120](https://zoro.com/static/cms/enhanced_pdf/Bellofram%20Corp%20dba%20Marsh%20Bellofram%20ATC%20Diversified_T3110xxT3120xxSpecxxSheetxxdd54761076xx79f910.pdf), copias en `datasheets/MarshBellofram_MD3100.pdf` y `datasheets/MarshBellofram_T3110_T3120.pdf` | A cotizar | 4–8 semanas (versión especial de fábrica: falla hacia abajo) | En Digi-Key no hay ninguno de rango bajo. Desde el 26/11 se pide en la versión estándar de 15–24 V CC y se alimenta de +V_VALV (PS103 en 23,5 V), sin fuente extra; hasta entonces se pedía con la opción de 12 V CC, alimentada del bus. Su entrada de 10 kΩ es la que supone el circuito. Con 0–40 inH2O, la orden 255 sigue dando 75 cmH2O sin tocar la ganancia. Con la versión de falla hacia abajo, un corte total ventea el piloto. Exactitud ±0,5 % FS, con llenado y venteo de 35 L/min. Es de línea médica y se puede pedir limpio para O2 | Clippard Cordis CPC-CFE-BB-AP0.00P2.00 ([clippard.com](https://www.clippard.com/link/cordis); ±0,9 cmH2O y 15–24 V, que +V_VALV ahora da, pero necesita un venteo aparte); SMC ITV0010 por Seler (12–15 V, pero ±10 cmH2O) | **Sí** |

El código sale de la tabla de pedido del T3110 (la ficha del MD3100 no trae tabla, así que Marsh tiene que confirmarlo):
- **1** (un lazo) **0** **T** (salida lógica TTL) **E** (mando 0–10 V);
- **0 W 040**: de 0 a 40 pulgadas de columna de agua, es decir 0–101,6 cmH2O;
- **D** (bandeja DIN) **0** (1/8 NPT) **0** (conector) **00** (sin opciones: alimentación estándar de 15–24 V CC; hasta el 25/11 se pedía **14**, la opción de 12 V CC);
- versión de falla hacia abajo: la hoja dice que las unidades estándar mantienen la presión sin energía y que hay versiones especiales que fallan hacia arriba o hacia abajo. No le da código.

No publica precio ni plazo. El T3110 de 0–5 psig figura como discontinuado en Zoro, así que la compra es por cotización.

#### 12.4 Lo que implica el MD3100

**Ya resuelto en el esquema (19/11):**
- **Valor y nota** de U203 en la hoja de control.
- **Masa única.** El MD3100 tiene un solo borne de masa para la alimentación y el mando. El borne COM del símbolo pasó de GND a GNDPWR, así que los dos van a GNDPWR, con un cable propio hasta la estrella. El mando queda referido a esa masa. El error es la caída en ese cable: 250 mA × ~36 mΩ (1 m de 0,5 mm², **supuesto**) ≈ 9 mV → 0,09 cmH2O.
- **Escala.** Con 0–40 inH2O no cambia la ganancia: G = 1,50 sigue llevando 255 a ~75 cmH2O.
- **Consumo.** Hasta el 25/11, 3,45 W como máximo del bus, dentro de los ≤ 4 W del presupuesto.
- **Alimentación (26/11, a pedido de Santiago).** Versión estándar de 15–24 V CC, desde +V_VALV, con PS103 ajustada a 23,5 V (4.1). Toma hasta 7,8 W del bus a través de PS103: el presupuesto pasa a ≤ 8 W (4.2) y la autonomía se rehízo en 4.3.

**Va en el esquema neumático:**
- **Presión de entrada ≤ 20 psig (1,4 bar)** para salidas de hasta 5 psig (tabla de la hoja). La alimentación del piloto, desde la línea de aire, necesita un reductor a ~1 bar.
- **Estado sin energía.** Con la versión de falla hacia abajo no hace falta un venteo aparte. Si Marsh no la ofreciera para este rango, haría falta una solenoide 2/2 normalmente abierta o un orificio de purga en la línea piloto.

**A confirmar con Marsh Medical:**
1. Si el ±0,5 % es del rango calibrado (±0,5 cmH2O) o del sensor. Con un sensor de 5 psig serían ±1,8 cmH2O.
2. El tiempo de respuesta, que la hoja no da (**supuesto**: ≤ 30 ms, como modela el banco).
3. Si los 250 mA máximos valen también con 23,5 V, porque la hoja no dice con qué tensión (**supuesto**). Hasta el 25/11 este punto era si la opción de 12 V admitía el bus de 9,5 a 13,8 V; con la versión estándar en +V_VALV, ese supuesto ya no hace falta.
4. El código de la versión de falla hacia abajo, el precio, el plazo y la versión limpia para O2.

#### 12.5 Protecciones, conectores y pasivos

| Ref. | Componente | Se compra | Precio 19/11 | Plazo | Crítico |
|---|---|---|---|---|
| J101 + F101 | Entrada IEC C14 con portafusible 5×20 e interruptor (10 A 250 V CA), fusible T 2 A 250 V | Conector PAC405, [electronica.uy](https://www.electronica.uy/producto/componentes/cables-y-conectores/conector-chasis-c14-panel/). La tienda local solo muestra fusibles rápidos, así que el fusible T 2 A se compra en [Digi-Key](https://www.digikey.com/en/products/result?keywords=fuse%205x20%202A%20time%20lag) | $180 | 1–3 días (el fusible T, 2–3 semanas) | No |
| F102 | Fusible automotriz 7,5 A y portafusible | [Digi-Key](https://www.digikey.com/en/products/result?keywords=ATO%207.5A%20fuse) (no se encontró en las tres tiendas) | A cotizar | 2–3 semanas | No |
| F103, F104 | Fusibles 5×20: 3,15 A lento (F103, delante de PS103) y 4 A lento (F104, delante de PS102). Lentos por la corriente de arranque de los convertidores, que la hoja SD-25 no da (**supuesto**) | Portafusible de chasis MF-528, [electronica.uy](https://www.electronica.uy/producto/componentes/elementos-de-proteccion/fusibles/portafusible-chasis-5x20mm-mf-528/). Fusibles en [Digi-Key](https://www.digikey.com/en/products/result?keywords=fuse%205x20%203.15A%20slow) (la tienda local no muestra 3,15 A ni lentos) | A cotizar | 2–3 semanas | No |
| SW101 | Interruptor de encendido **DPST de señal** (dos polos; corta ~5 mA y 0,13 mA a ≤ 14 V CC). Desde el 20/11 ya no lleva la corriente del bus (7.7) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=DPST%20toggle%20switch%20panel) | A cotizar | 2–3 semanas | No |
| FB301, FB302 | Ferrita 600 Ω a 100 MHz | [Digi-Key](https://www.digikey.com/en/products/result?keywords=ferrite%20bead%20600%20ohm%20100MHz) | A cotizar | 2–3 semanas | No |
| J301–J303 | Jack de 3,5 mm, plug y cable apantallado de 3 conductores | Jack y plug en la [categoría jack de electronica.uy](https://www.electronica.uy/categoria-producto/componentes/cables-y-conectores/jack/); los que aparecieron son aéreos, falta uno de panel. Cable en [Digi-Key](https://www.digikey.com/en/products/result?keywords=shielded%20cable%203%20conductor) | A cotizar | 1–3 días (el cable, 2–3 semanas) | No |
| R2181, R2182, C206 | Divisor de +V_VALV a D12: 100 kΩ 1 %, 22 kΩ 1 %, 100 nF X7R (7.6) | Igual que los demás pasivos | A cotizar | 1–3 días | No |
| C105 | Arranque suave de Q101: 2,2 µF, **film de poliéster, ≥ 50 V** (no cerámico X7R: pierde capacidad con 14 V de continua) (7.7) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=2.2uF%2063V%20film%20capacitor). Agregado el 20/11; no se buscó en plaza | A cotizar | 2–3 semanas | No: sin él, el equipo enciende igual, pero con un pico que puede disparar la protección de la PSC-100A |
| R101–R104, C104 | Apagado suave: 100 kΩ, 4,7 kΩ, 1 kΩ y 1 MΩ al 1 %, 1 µF X7R (7.7) | Igual que los demás pasivos | A cotizar | 1–3 días | No |
| R2191, R2192, C207 | Entrada de SW101 a D11: 1 kΩ, 10 kΩ, 100 nF X7R (7.7) | Igual que los demás pasivos | A cotizar | 1–3 días | No |
| Pasivos | R al 1 % donde se indica, C cerámicos X7R | [Resistivos de electronica.uy](https://www.electronica.uy/categoria-producto/componentes/resistivos/); lo que falte, Digi-Key | A cotizar | 1–3 días | No |

**Fuera de esta lista.** La RPi 4 y su pantalla van en la lista del módulo de procesamiento. La neumática de las líneas (reductores, filtros, antirretorno, oídos, reservorio) va en la lista del esquema neumático.

---

