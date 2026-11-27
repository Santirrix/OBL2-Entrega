# Fase 8 — Esquema neumático, materiales y limpieza para oxígeno

*Borrador del 19/11/2026, carril de diseño y documentación. Cubre la parte (b) de la fase 8: el esquema neumático con simbología ISO 1219-1, los materiales y su compatibilidad con oxígeno, el procedimiento de limpieza para servicio con O2 y la lista de materiales neumáticos. Santiago eligió el 19/11 la herramienta (KiCad 9), la alimentación del piloto por selectora aire/O2 y el orden trampa → coalescente. Las decisiones nuevas van de D-050 a D-059 en `Diseño/registro_decisiones_ia.md`, en estado **Propuesta**. Revisado el 19/11 con la hoja DS6013 de Bürkert, y el 20/11 al pasar a las **SMC VX214 de plaza** (Seler) como válvulas principales, a pedido de Santiago: C y b del catálogo SMC, OR3 inicial de 2,85 mm (D-053) y pérdida de las válvulas de mezcla (D-059). La Bürkert 6013 queda como alternativa. El 20/11 se aplicaron las correcciones de la revisión crítica `Diseño/revision_fase8.md` (R8-01 a R8-04, R8-08, R8-09, R8-12, R8-16, R8-17 y R8-20); D-053 y D-057 quedan revisadas.*

**Alcance.** El respirador no se construye. El esquema se verifica contra la topología del banco (manual, figura 2), contra las cifras de la fase 1 y con cálculos (`Diseño/neumatica_calculos.py`). Nada se compra, se limpia ni se mide. Donde una cifra depende de una medición, queda el procedimiento.

Lo marcado como **supuesto** no surge de una hoja de datos, de la consigna, del manual del banco, de RMVS001 ni de una norma o guía citada.

**Abreviaturas de las fuentes.**
- [C]: consigna, páginas 5 a 12.
- [M]: manual del banco, RE-MDB-001 v1.1.
- [S]: RMVS001 v4.0.
- [A12]: AIGA 012/19, *Cleaning of Equipment for Oxygen Service*. Su portada declara que el contenido técnico es idéntico al de CGA G-4.1 y al de EIGA (Doc 33).
- [A21]: AIGA 021/20, *Oxygen Pipeline and Piping Systems*.
- [N09]: S. Smith, "Effect of Oxygen Concentration on Autogenous Ignition Temperature and Pneumatic Impact Ignitability of Nonmetallic Materials", *Journal of ASTM International*, 2009 (manuscrito en NTRS de la NASA, 20090001157). La tabla 1 reproduce los valores mínimos de ASTM Manual 36, 2.ª ed., tabla 3-12.

Copias en `Diseño/datasheets/`.

---

## 1. Archivos

| Archivo | Qué es |
|---|---|
| `OBL2 - Entrega/informe/esquema_neumatico/esquema_neumatico.kicad_sch` y `.kicad_pro` | Esquema en KiCad 9, una hoja A3 |
| `neumatica_iso1219.kicad_sym`, `sym-lib-table` | Biblioteca propia con 20 símbolos ISO 1219-1. KiCad no trae símbolos de neumática |
| `esquema_neumatico.pdf`, `esquema_neumatico.svg` | Exportación con kicad-cli |
| `Diseño/kicad_scripts/gen_esquema_neumatico.py`, `lib_neumatica.py` | Generador de la versión inicial y de la biblioteca. Igual que en el esquema eléctrico: si se edita a mano el `.kicad_sch`, esa pasa a ser la fuente. El generador no escribe sobre un esquema existente sin `--forzar`; con `--exportar` solo vuelve a exportar PDF y SVG |
| `conexiones_previstas.json`, `Diseño/kicad_scripts/verificar_neumatico.py` | Conexiones de gas que el esquema pretende y su verificador (agregados el 20/11, R8-01). El verificador exporta el netlist y el ERC a una carpeta temporal, compara red por red y separa los errores del ERC esperables de los que no. No escribe en la entrega. Uso: `python verificar_neumatico.py` |
| `Diseño/neumatica_calculos.py` | Cálculos nuevos de este documento (secciones A a I; G y H: válvulas SMC VX214 con la conductancia sónica C y la relación crítica b del catálogo, ISO 6358, y comparación con la Bürkert 6013; I: ventana de aceptación del procedimiento 5.3). Reutiliza las ecuaciones de `dimensionado.py`, que son las del banco. Uso: `python neumatica_calculos.py` |

**Convenciones del dibujo.**
- Línea llena: línea de trabajo, por donde pasa el gas.
- Línea a trazos: pilotaje o medición (tubos a los sensores y al piloto).
- Recuadro a trazos: lo que el banco no modela.
- Recuadro de trazo y punto: conjunto físico (gabinete, placa de control).
- Las referencias Y201–Y203, U203 y U302–U304 son las mismas del esquema eléctrico.

**ERC y conectividad.** Los "pines" de los símbolos son los puertos de gas, así que el ERC de KiCad da errores esperables:
- los puertos a los que llega una línea a trazos (tubos a los sensores y al piloto: T1:5, U302, U303, U304, FS1:3 y 4, U203:2 y V1:2);
- el cable de muestra de la leyenda;
- los puntos fuera de la grilla de 1,27 mm.

Pero también detecta un puerto que quedó suelto de verdad. Hasta el 20/11 las entradas de CV1 y CV2 estaban sin conexión en el netlist: la toma del piloto caía en medio de un único cable, con extremos fuera de la grilla, y KiCad dejaba suelto el segundo tramo (R8-01). Se partió cada cable en la toma (edición a mano de dos cables, sin regenerar), se corrigió el generador para que no lo repita y se agregó `verificar_neumatico.py`, que compara el netlist con `conexiones_previstas.json` y acepta solo esos errores esperables. Resultado del 20/11: 24 redes de gas, idénticas a las previstas; ERC con los 9 puertos de líneas a trazos, el cable de la leyenda y 79 puntos fuera de grilla, nada más.

---

## 2. Componentes, en el orden del gas

Las cifras son las vigentes (`equipo.json`, D-008 a D-030, D-044). Las nuevas tienen su decisión D-05x.

### 2.1 Entradas y líneas de gas (× 2: O2 y aire)

| Ref. (O2 / aire) | Componente | Función | Números | Fuente |
|---|---|---|---|---|
| Z1 / Z2 | Entrada de gas | Toma del hospital o, en el banco, la red simulada | Hospital: O2 3,7–4,5 bar. Banco: 3,5 bar | [S] Gas 1b; [M] §3.1 |
| — | Manguera y conector de entrada | Une la toma con el equipo | RMVS pide mangueras ISO 5359 y conexión a la toma por sonda BS 5682 o NIST. En Uruguay el tipo de toma depende del hospital (**supuesto**: se confirma con el hospital) | [S] Gas 1a, 1b, 1e; D-055 |
| F1 / F3 | Trampa de agua (filtro separador de 5 µm con purga manual) | Retiene el agua líquida y las partículas. Cumple el filtro de ≤ 100 µm por puerto que pide RMVS | 5 µm | [C] p. 8 (mínimo obligatorio); [S] (filtro ≤ 100 µm); D-054 |
| F2 / F4 | Filtro coalescente con purga manual | Retiene niebla de aceite y aerosoles finos | 0,3 µm (99,9 %) | [C] p. 8; hoja SMC AFM; D-054 |
| PR1 / PR2 | Regulador de presión | Fija la presión de trabajo | 2,5 bar, ajustado en PG1/PG2 con caudal (D-051) | D-019; D-051 |
| CV1 / CV2 | Antirretorno | Impide el contraflujo y el cruce entre gases, y que entre O2 a la línea de aire | RMVS pide fuga inversa y cruzada < 100 mL/min, en condición normal y de falla simple | [S] *Pressurised gas input*; D-055 |
| PG1 / PG2 | Manómetro en la entrada del oído | Punto de ajuste del regulador | 0–4 bar (**supuesto** de rango) | D-051 |
| OR1 / OR2 | Oído de garrafa agrandado a 1,70 mm | Restricción fija: fija el caudal de la línea | Banco: O2 71,4 L/min, aire 75,0 L/min, estrangulado hasta 0,8 bar en el reservorio. Con V_O2/V_AIRE en serie, como mucho 0,1 % menos (D-059) | D-016; fase 1, 2.2; D-059 |
| Y201 / Y202 | V_O2 / V_AIRE | Válvulas on-off del mezclador | **SMC VX214BAA**: acción directa, N.C., G1/8, Ø 3 mm, latón C37, FKM, sin aceite de fábrica, 0–0,6 MPa, 24 V CC (D-040), 4,5 W. **C = 1,05 dm³/(s·bar), b = 0,68, Cv 0,41**. Uso con O2: **supuesto**, el catálogo no lo lista entre sus fluidos (3.3). Es la variante «For Medium Vacuum» del catálogo (VX2□4, pág. 10): se elige por su cuerpo de latón C37 (D-055); la VX210, la variante para aire, tiene cuerpo de aluminio o de resina. El aire figura entre los fluidos de la VX2□4 (nota *2 del catálogo) | `fase8_esquema_electrico.md` 12.3; catálogo SMC VX21/22/23, págs. 3, 10 y 11; D-059 |

**Por qué el antirretorno no depende de la firmware.** La salida de V_AIRE ve el gas del reservorio, que puede tener hasta 100 % de O2 a 0,8 bar. Si V_AIRE se traba abierta y la red de aire cae por debajo del reservorio, el O2 pasaría a la red de aire. CV2 lo impide sin depender de la firmware. Por eso todo lo que está aguas abajo de CV1 y CV2 se trata como servicio con O2 (sección 3).

**Presión real en la entrada del oído (D-051).** El regulador se ajusta mirando PG1/PG2, no su propio manómetro, y con la línea abierta (con caudal). Los números son de `neumatica_calculos.py`, sección A:

- El caudal de la línea es proporcional a la presión absoluta en la entrada del oído: **1 % de caudal cada 0,035 bar**.
- Con el reservorio en 0,8 bar, el flujo deja de estar estrangulado por debajo de 2,42 bar en el oído: el margen es de solo 0,08 bar. Pero perder el estrangulamiento casi no pesa. Con 2,30 bar, el caudal cambia 0,08 % entre 0,6 y 0,8 bar de reservorio, y con 2,20 bar, 0,29 %. **Lo que sí pesa** es la caída de caudal, proporcional a la presión: con 2,2 bar, 68,4 L/min de aire en lugar de 75,0 (−9 %).
- Esa caída achica los márgenes de la esquina (D-017). La calibración por velocidad de llenado mide el caudal real, pero no lo recupera.

Pérdida de carga entre el regulador y el oído (sección B; Darcy en tubo liso, a 75 L/min y 3,5 bar absolutos):

| Tubo | mbar por metro |
|---|---|
| PTFE 6×4 mm | 106 |
| Cobre 1/4" ACR (DI 4,83 mm, **supuesto**) | 44 |
| PTFE 8×6 mm | 16 |
| Cobre 3/8" ACR (DI 7,9 mm, **supuesto**) | 4 |

**Consecuencia:** el tramo regulador → antirretorno → oído se hace en cobre de 3/8" o en PTFE de 8×6, de 1 m como máximo. A eso se suma la caída del antirretorno, que no se pudo leer de ninguna hoja (sección 6). Ajustando en PG1/PG2 con caudal, la caída del antirretorno queda incluida.

**La válvula de mezcla en serie con el oído (D-059).** El banco modela V_O2 y V_AIRE como ideales [M §3.1]. El catálogo de SMC (pág. 10) da para la VX214 de 3 mm los datos de caudal de gas de ISO 6358, medidos con aire: **conductancia sónica C = 1,05 dm³/(s·bar)** y **relación crítica b = 0,68**, además de Cv 0,41. Con C y b el caudal es (catálogo pág. 36, fórmulas de ISO 6358:1989):
- estrangulado (p₂/p₁ ≤ b): Q* = C·p₁·√(293/T₁), en volumen de la atmósfera de referencia de ISO 8778 (100 kPa, 20 °C, 65 % de humedad);
- subsónico: Q = Q*·√(1 − ((p₂/p₁ − b)/(1 − b))²).

Para el O2 se escala por √(M_aire/M_O2), como hace el banco con los oídos (**supuesto**: mismo γ). Como control, la cuenta se repite tomando el Cv como kv (kv = 0,865·Cv) con la conversión a orificio que se usaba con la Bürkert, Cd·A = kv/3600/√(2·10⁵/1000). Que el kv medido con agua valga para el gas es un **supuesto** (VDI/VDE 2173 usa el mismo kv para gases); C y b, en cambio, son datos de gas de la hoja.

La válvula está aguas abajo del oído, en el orden de la consigna. Entre los dos se forma una presión intermedia. Los números salen de `neumatica_calculos.py` G, que busca esa presión con las ecuaciones del banco para el oído y con C y b para la válvula:

| Reservorio | Aire: real / banco | O2: real / banco | Diferencia | Presión entre oído y válvula |
|---|---|---|---|---|
| 0 bar | 75,0 / 75,0 L/min | 71,4 / 71,4 L/min | 0,0 % | 0,27 bar |
| 0,48 bar | 75,0 / 75,0 L/min | 71,4 / 71,4 L/min | 0,0 % | 0,65 bar |
| 0,80 bar | 74,9 / 75,0 L/min | 71,3 / 71,4 L/min | −0,1 % | 0,93 bar |

Con el Cv como kv da lo mismo, de 0 a −0,1 %. En 0,8 bar el oído queda apenas fuera del estrangulamiento (1,93/3,51 = 0,55 > 0,528), pero eso no pesa, como ya se vio en D-051.

Comparación con las otras válvulas (misma cuenta, toda la banda de 0 a 0,8 bar, aire y O2):

| Válvula | Datos de la hoja | Diferencia con el banco |
|---|---|---|
| **SMC VX214, 3 mm** (elegida) | C 1,05; b 0,68; Cv 0,41 | **0 a −0,1 %** |
| SMC VX214, 2 mm | C 0,63; b 0,63; Cv 0,23 | −0,4 a −2,7 % |
| Bürkert 6013, 2,5 mm (art. 228954; en 24 V, 137828, bobina de 8 W: DS6013, pág. 20) | kv 0,16 | −0,5 a −3,9 % |

**Presión máxima.** La VX214 de 3 mm admite 0–0,6 MPa de diferencia (pág. 10). Con la válvula cerrada ve la presión del regulador, 2,5 bar, y si el regulador falla abierto, la de la red: 3,5 bar en el banco y hasta 4,5 bar en el hospital ([S] Gas 1b). Los 6 bar cubren los dos casos. La de 2 mm admite 1,0 MPa, pero pierde hasta 2,7 %.

**La esquina.** Con un oído equivalente de 1,698 mm (el −0,1 % redondeado hacia abajo, en toda la banda):
- `dimensionado.py --oido 1.698 --orificio 2.75` da una pausa de **57 ms ≥ 50 ms** (58 ms sin la válvula).
- Sumada a la cota baja de OR3 (2.3), `--oido 1.698 --orificio 2.731` da **53 ms ≥ 50 ms**, el caso más ajustado del esquema.
- Pasan todos los chequeos. Cada línea entrega 74,9 L/min de aire y 71,2 de O2, frente a 22,3 L/min de volumen minuto de diseño.

La FiO2 no cambia: los dos gases pierden el mismo porcentaje con la misma presión de reservorio, y el lazo de la celda de O2 corrige lo que quede.

- **La calibración del caudal por línea (fase 3) mide el caudal real**, con la válvula incluida, siempre que en el equipo real corrija el calentamiento del gas al llenar el reservorio (5.3, R8-03). En el banco el reservorio es isotérmico [M §3.1] y no hace falta corregir.

### 2.2 Reservorio

| Ref. | Componente | Números | Fuente |
|---|---|---|---|
| T1 | Termo de acero inoxidable, tapón modificado | 1,0 L nominal; banda de 0,6–0,8 bar, repuesto siempre que esté bajo 0,8 bar | D-008, D-015, D-022 |
| — | Prueba hidrostática | 1,6 bar con agua (hasta el 20/11, 1,5) | D-066 |
| RV1 | Alivio del reservorio | **0,865 bar nominal ±5 %: 0,822–0,908 bar**; tiene que abrir entre 0,82 y 0,91 bar (D-052). Hasta el 20/11, 0,85 nominal | D-063; `neumatica_calculos.py` D |
| U303 | MPX5100DP, en la placa, con tubo desde el reservorio | Satura a 1,039 bar con el peor error de cero | fase 1, 2.1; `fase8_diseno.md` 3 |

**Ventana del alivio (D-052).**
- **Límite inferior:** tiene que quedar por encima de la presión máxima del reservorio en servicio normal, 0,818 bar según el simulador (fase 1, 2.4). Si abre antes, ventea gas en cada llenado y falsea la calibración por velocidad de llenado.
- **Límite superior:** con una línea de aire trabada abierta, el reservorio queda en el punto donde el caudal de la línea iguala al del alivio. Con apertura en 0,85 bar ese punto es 0,975 bar, como en la fase 1; con 0,865, 0,990 bar. Con apertura en 0,914 bar llega a 1,039 bar y satura el MPX5100DP.
- **Con una válvula de ±5 % (D-063):** sobre 0,85 daría 0,808–0,893 bar, y el extremo bajo queda fuera. Sobre **0,865** da **0,822–0,908 bar**, dentro de la ventana; con 0,908 y una línea trabada el reservorio llega a 1,033 bar. En el simulador del banco, con 0,865, el reservorio no pasó de 0,817 bar en 378 corridas (`verificacion_banco.py`, 20/11): quedan 5 mbar de margen.

**La válvula de alivio comercial que se consigue limpia para O2 no cumple esa ventana.** La Swagelok RL3 cubre 0,7–15,5 bar y se pide limpia según ASTM G93 nivel C (sufijo -SC11). Pero su hoja da una repetibilidad de la presión de apertura de ±0,20 bar (o ±5 %, la mayor) entre 15 y 26 °C, y de ±0,40 bar fuera de ese rango (Swagelok MS-01-141). Queda descartada.

**Candidata (D-063, 20/11): Generant VRV de latón**, preajustada a 12,5 psig, con la opción *Cleaned & packed for Oxygen Service*. Generant da ±5 % "on increasing pressure" entre 2 y 150 psig (±10 % por debajo de 2) y un sello Quad ring. **Alternativa: Circle Seal serie 500** de latón con asiento de Viton, con ±5 % en su catálogo (para más de 1 psi); el catálogo no ofrece una versión limpia para O2, y avisa que la primera apertura después de mucho tiempo sin actuar puede ser más alta (sin cifra para la serie 500; hasta 125 % para la serie 5100 entre 5 y 19 psi). Por eso el procedimiento 5.2 mide también la primera apertura.

*Hasta el 20/11 la candidata era la **Circle Seal L500**: latón o inoxidable 316, asiento de FKM, apertura regulable de 0,2 a 15 psig, con preajuste de fábrica opcional. Ni su hoja ni el catálogo completo de Circle Seal dan su tolerancia ("accurate cracking pressure"), así que no se puede demostrar que cumpla la ventana. Queda como alternativa, ajustada en un banco (5.2).*

**Tapón (supuesto).** El tapón plástico original del termo no se usa. Se reemplaza por un disco de latón o de acero inoxidable mecanizado, con pasamuros G1/4 para las dos entradas, la salida, el alivio y la toma del transductor, y una junta de silicona o FKM. D-008 ya decía que el tapón es el punto débil, y la prueba hidrostática (D-066) se hace con el tapón definitivo montado.

### 2.3 Salida, válvula inspiratoria y circuito del paciente

| Ref. | Componente | Números | Fuente |
|---|---|---|---|
| OR3 + Y203 | Orificio inspiratorio equivalente = restricción + V_INSP | **Ø equivalente 2,75 mm** (D-017). V_INSP: **SMC VX214FAA**, acción directa, N.C., G1/4, Ø 5 mm, latón C37, FKM, sin aceite de fábrica, 0–0,2 MPa, 24 V CC (D-040), 4,5 W; **C = 2,20 dm³/(s·bar), b = 0,39, Cv 0,62**. **OR3 inicial: Ø 2,85 mm**, ajustado por medición (5.3). Uso con O2: **supuesto** (3.3). Misma variante «For Medium Vacuum», por el cuerpo de latón (ver Y201) | D-017; `fase8_esquema_electrico.md` 12.3; catálogo SMC VX21/22/23, págs. 3, 10 y 11; D-053 |
| RV2 | Alivio mecánico del circuito | **Circle Seal serie 500 (D500-2M), latón y Viton, 76 cmH2O ±5 %: abre entre 72,2 y 79,8 cmH2O**. Sin requisito de caudal (RMVS no lo pide); la falla de V_INSP la cubre D-065. Hasta el 20/11: 78 cmH2O y ≥ 60 L/min (D-057) | D-064; [S] Vent 3d y App. B |
| B1 | Celda de O2 SGX-VOX en una T de la rama inspiratoria | Ve el gas que sale del reservorio | D-033; [M] figura 2 |
| F5 | Filtro antibacteriano/viral (HMEF), provisto aparte | Se intercala entre la máquina y el paciente, como pide RMVS. En un circuito de una rama con la válvula espiratoria junto al paciente, el gas espirado no vuelve por F5: ahí actúa solo como filtro bacteriano/viral, sin intercambio de calor ni de humedad (el gas llega seco; sección 7). Resistencia típica de ~2 cmH2O a 30 L/min según RMVS | [S] *Infection control* 4 |
| — | Salida de la máquina | Conector macho de 22 mm (ISO 5356-1), rígido y no plástico | [S] Gas 3d |
| — | Circuito de una rama, descartable | Tubo de 22 mm con válvula espiratoria activa junto al paciente y línea de control (piloto) | [C] p. 6; D-058 |
| V1 | Válvula espiratoria tipo hongo | Cierra mientras Paw no supera el piloto; R ≈ 5 cmH2O/(L/s) en el banco | [M] §3.1 |
| FS1 | Sensor de flujo Hamilton 281637 (adulto/pediátrico, de un solo uso, tubos de 188 cm) | 0–180 L/min (260 L/min por poco tiempo); resistencia < 0,03 cmH2O/(L/min); espacio muerto < 11 mL | Hoja Hamilton 689568/03 |
| U304 / U302 | SDP810-500Pa y MPX5010DP, en la placa, con tubos | Paw desde la toma del lado del paciente | D-039; `fase8_diseno.md` 4 |
| FUGA | Fuga o desconexión (evento del banco) | Conductancia a la atmósfera **entre el sensor de flujo y el paciente** | [M] §3.1 |

**Orificio equivalente (D-053).** El banco modela V_INSP como un orificio de 2,75 mm [M §3.1]. En el equipo real esa restricción la forman OR3 y el paso propio de la válvula, en serie.

**Por qué la VX214 de 5 mm.** Es del mismo tamaño de bobina que V_O2 y V_AIRE (tamaño 1, 4,5 W): las tres válvulas usan la misma bobina y un solo repuesto. Admite 0–0,2 MPa de diferencia (pág. 10), casi el doble de los 1,033 bar que alcanza el reservorio con una línea trabada abierta y RV1 en +5 % (D-063); la Bürkert 125305 admitía 1,5 bar. La VX224 de 4 mm (C 1,90; b 0,52; 0–1,0 MPa) también sirve, pero gasta 7 W. Si además fallara el alivio del reservorio (doble falla), por encima de 2 bar la válvula podría no abrir: es N.C., así que no deja pasar gas al paciente, y la alarma de Paw baja y de apnea lo detectan.

La válvula sola pasa mucho más que el banco, así que OR3 hace falta. Los números salen de `neumatica_calculos.py` H, con las dos restricciones compresibles en serie y la válvula modelada de dos maneras: con C y b (ISO 6358) y con el Cv como kv (2.1):
- **Solo la válvula:** 226 L/min con el reservorio en 0,8 bar y Paw en 20 cmH2O, frente a 101 del banco. Satura el SDP810.
- **OR3 de 2,75 mm:** 97,5 L/min, como un orificio de ~2,70 mm. La pausa de la esquina no se cumpliría.
- **Un OR3 que iguale al banco en un solo punto no alcanza.** El conjunto en serie no tiene la misma curva que un orificio único, y la diferencia cambia con la presión del reservorio.

El OR3 se elige mirando dos cosas a la vez dentro de la banda de servicio (reservorio de 0,45 a 0,8 bar, Paw de 0 a 70 cmH2O, aire y O2):
- que el conjunto no entregue mucho menos que el banco, porque eso acorta la pausa;
- que la prueba ocluida, **calculada con el conjunto en serie**, quede por debajo del margen propio de 79 cmH2O (D-021). *Con el alivio en 76 (D-064, 20/11) este criterio deja de pesar: la tabla se recalculó con 76.*

| OR3 | Diferencia mínima con el banco (C y b / Cv) | Diferencia máxima (C y b / Cv) | Prueba ocluida, peor caso (C y b / Cv) |
|---|---|---|---|
| 2,75 mm | −7,1 % / −6,2 % | −3,1 % / −2,6 % | 77,277 / 77,283 cmH2O |
| 2,80 mm | −4,2 % / −3,2 % | +0,1 % / +0,7 % | 77,325 / 77,332 cmH2O |
| **2,85 mm** | **−1,4 % / −0,2 %** (reservorio 0,45 bar, Paw 70) | **+3,3 % / +3,9 %** (reservorio 0,8 bar, Paw 0) | **77,373 / 77,382 cmH2O** |
| 2,90 mm | +1,5 % / +2,7 % | +6,5 % / +7,2 % | 77,422 / 77,431 cmH2O |
| 2,95 mm | +4,3 % / +5,7 % | +9,7 % / +10,5 % | 77,470 / 77,481 cmH2O |

El banco, con 2,75 mm, da 77,311 cmH2O. El peor caso de la ocluida es aire con el reservorio en 1,033 bar (línea trabada y RV1 en +5 %, D-063). *Hasta el 20/11, con el alivio en 78 y el reservorio en 0,975 bar, la columna iba de 78,89 a 79,09 cmH2O.*

Se elige **2,85 mm**, y `dimensionado.py --orificio` se usa como cota en los dos extremos de la envolvente de los dos modelos:
- **Pico:** el +3,9 % equivale a un orificio de 2,803 mm y da un pico de **100,7 L/min ≤ 103,9** (D-014).
- **Pausa:** el −1,4 % equivale a un orificio de 2,731 mm y da una pausa de **53 ms ≥ 50** (D-013); con la pérdida de la válvula de mezcla (2.1), también 53 ms.
- **Prueba ocluida:** 77,382 cmH2O en el peor modelo, por debajo de 79 y de los 80 de RMVS.

Con 2,80 mm el −4,2 % equivale a 2,692 mm y la pausa cae a 42 ms, por debajo de 50. La ocluida casi no depende de OR3: entre 2,75 y 2,95 mm cambia menos de 0,2 cmH2O, porque el alivio del banco absorbe el exceso con 1 cmH2O/(L/s). Por eso, en el equipo construido, la presión de la falla la deciden la válvula espiratoria y D-065 (ver abajo), no OR3. La ventana de ajuste de 5.3 (d_eq medido de 2,77 a 2,82 mm, R8-02) lleva la ocluida del banco a 77,33–77,39 cmH2O.

La cuenta es un modelo (**supuesto**: C y b medidos por SMC con aire, escalados para el O2), así que OR3 se ajusta **midiendo el conjunto** con el procedimiento de 5.3, empezando por 2,85 mm.

**Alivio del circuito (D-064; antes D-057).** *Revisado el 20/11, a pedido de Santiago: hasta ese día se especificaba RV2 por caudal (≥ 60 L/min con ≤ 1 cmH2O sobre la apertura, R8-04) y no había ningún modelo comercial que lo cumpliera.*

**Qué pide RMVS001** (leído en el PDF, v4.0):
- **Vent 3d** (p. 5): "There must be a mechanical failsafe valve that opens at 80 cmH2O". No fija un caudal.
- **App. B, *Pressure Relief Tests*** (p. 24): se hace **con el ventilador funcionando**: límite en 70, extremo del paciente ocluido, "pressure in system does not exceed 80 cmH2O and that alarm is activated". La cumplen el corte predictivo (D-026: Paw ≤ Plím + 0,3) y `PAW_ALTA` (D-029). RV2 no llega a abrir.

**RV2: Circle Seal serie 500, popoff de 1/4" con deflector (D500-2M), latón, asiento de Viton, preajustada a 1,08 psig (76 cmH2O).** El catálogo da ±5 % por encima de 1 psi, así que abre entre **72,2 y 79,8 cmH2O**: a 80 o menos (Vent 3d) y por encima del Plím máximo de 70. Por eso `alivio_circuito_cmh2o` pasa de 78 a 76: con ±5 %, 78 podría abrir en 81,9.

**El banco** modela el alivio ideal (1 cmH2O/(L/s)). Con 76, la prueba con el firmware caído (V_INSP abierta y piloto en 255, como hace el banco si no llegan tramas A) queda en **77,05 cmH2O** con el simulador (`verificacion_banco.py`, 20/11). Es el modelo del banco, con un alivio ideal que no representa a la D500-2M: **no es evidencia de Vent 3d** (ver abajo; RF-08 de `revision_final.md`). `neumatica_calculos.py` C da:

| Reservorio | Gas | Paw | Q por V_INSP | Por la válvula espiratoria | Por el alivio ideal |
|---|---|---|---|---|---|
| 1,033 bar (línea trabada, RV1 en +5 %) | aire | 77,31 cmH2O | 106,4 L/min | 27,7 L/min | 78,7 L/min |
| 0,80 bar | aire | 77,13 cmH2O | 93,2 L/min | 25,5 L/min | 67,7 L/min |
| 0,48 bar | aire | 76,81 cmH2O | 70,4 L/min | 21,7 L/min | 48,6 L/min |

**El equipo real, con V_INSP trabada abierta.** Una válvula de resorte casi no descarga cerca de su apertura: según el catálogo, la D500-2M a 1 psig deja pasar 0,30 SCFM con 10 % de sobrepresión. Con esa curva, el conjunto OR3 + VX214 y la espiratoria modelada como en el banco (**supuesto**), `neumatica_calculos.py` C da, con aire:

| Caso | Alivio ideal | D500-2M en 76 | D500-2M en 79,8 | Sin alivio | Con D-065 (piloto en 0) |
|---|---|---|---|---|---|
| Falla simple: V_INSP trabada, reservorio regulado en 0,8 bar | 77,15 | **82,28** (7,0 L/min por el alivio) | 82,61 | 82,86 | **8,6** |
| Doble falla: además una línea trabada (1,033 bar) | 77,37 | 83,48 | 83,82 | 84,17 | 9,9 |

En la falla, el que limita la presión es la válvula espiratoria, no RV2. Por eso **D-065**: si Paw supera Plím + 2 con V_INSP mandada a cerrar, el firmware pone el piloto en 0 y corta la reposición, y la presión baja a menos de 10 cmH2O. Con el firmware colgado actúa el watchdog: con el Uno en reset, V_INSP cierra por el pull-down (D-041) y el piloto queda en 0 (D-044). Sin esa reacción quedan 82–84 cmH2O: es una limitación declarada (sección 7).

**Estado frente a Vent 3d** (20/11, RF-08). La **apertura** de RV2 cumple: 72,2–79,8 cmH2O ≤ 80. Como ***failsafe*** ante una falla simple (V_INSP trabada abierta) RV2 sola no alcanza: la presión queda en 82,3 cmH2O hasta que actúan D-065 o el reset del Uno. En la matriz va **Parcial**. Además, el catálogo de Circle Seal advierte que la tolerancia "will be greater than ±5% if set pressure is ≤ 1 psi" (pág. 3): 1,08 psig está a un 8 % de ese umbral. También avisa que la primera apertura después de mucho tiempo sin actuar puede ser más alta. El ensayo 5.4 mide la primera apertura.

Otros modelos buscados el 20/11 en EE. UU., sin uno que cumpla el requisito anterior de caudal: la L500 (a 1,2 psig, 0,72 SCFM con 10 % de sobrepresión); la Generant VRV de 1/2" (50 SCFH a caudal pleno, con ±10 % por debajo de 2 psig); la McMaster 4277T52 de nylon que usa el PVP1 (sin dato de caudal); la válvula armada a mano del OP-Vent (60 cmH2O); la Straval RVI20-P de membrana (el sitio respondió 403 y el buscador no dio su Cv).

### 2.4 Línea piloto (D-044, D-050)

| Ref. | Componente | Números | Fuente |
|---|---|---|---|
| PR3 | Reductor desde la línea de aire, tomado entre PR2 y CV2 | 1,2 bar | D-050 |
| PR4 | Reductor desde la línea de O2, tomado entre PR1 y CV1 | 0,6 bar | D-050 |
| V2 | Válvula selectora (función O) | Sale la entrada de mayor presión | D-050 |
| U203 | Regulador E/P Marsh Bellofram MD3100 | 0–40 inH2O (0–101,6 cmH2O); mando 0–10 V desde D3; la orden 0–255 da 0–75 cmH2O; entrada ≤ 20 psig (1,4 bar) para salidas de hasta 5 psig; versión que falla hacia abajo; puertos 1/8 NPT; partes mojadas: aluminio, aleaciones de cobre, níquel, buna-N, silicona e inoxidable 316; "minimal air consumption at steady state"; se ofrece limpio para O2. **El aluminio y el buna-N contradicen la regla de D-055 para la línea de O2**: es una excepción declarada (D-050, 3.3 y 7; RF-11) | Hoja MD3100; D-020; D-044 |
| — | Línea piloto hasta V1 | Tubo de la línea de control del circuito descartable. En el banco: τ = 30 ms | [M] §3.1 |

**Por qué la selectora (D-050).**
- **Antes:** el MD3100 se alimentaba solo del aire. Si caía el aire, el piloto quedaba en 0, V1 abría con cualquier Paw y el flujo inspiratorio se escapaba. El paciente dejaba de ventilarse aunque la firmware pasara a O2 (D-028). El banco no lo muestra, porque modela el piloto aparte de las líneas de gas [M §3.1].
- **Ahora:** con el aire a 1,2 bar y el O2 a 0,6 bar, la selectora deja pasar el aire, y el O2 solo si el aire cae por debajo de 0,6 bar.
- **Elección de las presiones** (`neumatica_calculos.py` E):
  - Las dos quedan por debajo de los 1,4 bar que admite el MD3100.
  - La más baja, 0,6 bar, supera en 0,53 bar a la salida máxima, 75 cmH2O = 0,074 bar.
  - Los 0,6 bar entre las dos dejan margen para la tolerancia de los reductores.
  - En la pregunta del 19/11 se habló de 1,2 / 1,0 bar. Se bajó la de O2 a 0,6 bar para que la prioridad del aire no dependa de dos reductores ajustados a 0,2 bar de distancia.
- **O2 venteado con el aire caído:** solo en los cambios de presión, ~2,2 mL por respiración. Con un volumen piloto de 30 mL (**supuesto**: línea y cámara de V1) son 44–65 mL/min a 20–30 rpm, menos del 1 % de los 6 L/min de RMVS Gas 1d.
- No cambia el esquema eléctrico.

**Falla de un reductor del piloto.** Si PR3 o PR4 fallan abiertos, el MD3100 recibe 2,5 bar, más que los 1,4 bar que admite. Queda como limitación (sección 7), con una mitigación posible: un alivio a ~1,3 bar después de la selectora (**supuesto**, no incluido).

**Roscas.** Las válvulas SMC se piden con rosca G (BSPP, opción A del código); el MD3100 es 1/8 NPT. Se resuelve con adaptadores de latón G–NPT y con sellado en la cara (sección 4, paso 9). Los reguladores de soldadura tienen salida 9/16"-18 UNF (rosca de oxígeno) y los antirretornos ISO 5175-2 de soplete usan esa misma rosca, así que se unen sin adaptador (**supuesto**: es la rosca habitual de los equipos de oxicorte; la hoja WITT no la trae, y se confirma con los modelos comprados). Después, adaptador 9/16-18 UNF a 3/8" (cobre o PTFE).

### 2.5 Lo que el banco modela y lo que no

| El banco modela [M §3.1] | El banco no modela |
|---|---|
| Red, reguladores ideales, oídos (Cd 0,8), V_O2 y V_AIRE ideales, reservorio isotérmico con alivio, V_INSP como orificio, nodo Paw con 1,5 mL/cmH2O, válvula espiratoria, piloto con τ = 30 ms, alivio del circuito opcional, fuga o desconexión entre el sensor y el paciente | Filtros, trampas, antirretornos, pérdidas en tubos, la alimentación del piloto (selectora y reductores), el HMEF, la resistencia del sensor de flujo, el retardo de los tubos a los sensores, el paso real de V_INSP en serie con OR3 (D-053) y el de V_O2/V_AIRE en serie con los oídos (D-059), el contraflujo de V_INSP cerrada cuando Paw supera al reservorio (catálogo SMC, pág. 10: con más presión en el puerto 2 que en el 1, la válvula no bloquea) y la temperatura del gas del reservorio (casi adiabático en un llenado o vaciado rápido, 5.3) |

---

## 3. Materiales y compatibilidad con oxígeno

### 3.1 Criterio

**Dónde se exige.** AIGA 012 exige limpieza para O2 en toda superficie en contacto con gas de más de 23,5 % de O2 [A12 §2.1].
- Aguas abajo de CV1 y CV2, todo puede ver hasta 100 % de O2 (2.1).
- Aguas arriba, la línea de O2 ve O2 puro, y la de aire solo aire.
- Por eso la línea de aire, hasta CV2, puede usar piezas industriales para aire. **Igual se limpian** (sección 4), porque el gas es respirable.

**Metales [A21].**
- Cobre, latones, bronces y cobre-níquel tienen un "historial sobresaliente" en O2, y su presión de exención es de 20,68 MPa (Ap. B), muy por encima de los 0,45 MPa del equipo. Se evita el bronce de aluminio con más de 2,5 % de Al [A21 3.2.3].
- **El aluminio no se usa en tuberías de O2 gaseoso fuera de la caja fría** [A21 4.3]. Esta regla, escrita para instalaciones industriales, se adopta como criterio de diseño (**supuesto** de aplicabilidad a baja presión): nada de aluminio en contacto con O2, salvo dentro de un componente que el fabricante ofrece limpio para O2 (MD3100).
- **Inoxidable 304/316:** su exención con espesores ≥ 3,18 mm es de 1,38 MPa. Por debajo de 0,21 MPa, la experiencia permite inoxidable de pared fina sin límite de velocidad, evaluando caso por caso [A21 4.4]. El termo trabaja a ≤ 0,0975 MPa y entra en ese caso.

**No metales [A21 4.5].**
- Usar la menor cantidad posible.
- Preferir los de temperatura de autoignición (AIT) alta y calor de combustión bajo.
- No ponerlos en la corriente de gas.
- Los de mejor compatibilidad son los fluoropolímeros (PTFE, FEP, PCTFE) y los fluoroelastómeros (FKM/Viton).

### 3.2 Datos por material

| Material | Dónde va | Índice de oxígeno | AIT | Fuente | Uso |
|---|---|---|---|---|---|
| Latón, cobre | Cuerpos de reguladores, antirretornos, válvulas SMC VX214, oídos, racores, caño ACR | — | Exención 20,68 MPa | [A21] 3.2.3 y Ap. B | Preferido en las dos líneas |
| Inoxidable 304/316 | Termo (304 interior), filtros de la línea de O2, alivios | — | Exención 1,38 MPa con ≥ 3,18 mm; pared fina < 0,21 MPa | [A21] 4.4 y Ap. B | Sí |
| Aluminio | Cuerpo de los filtros SMC (fundición, hoja SMC AC-A) | — | — | [A21] 4.3 | **Solo en la línea de aire, antes de CV2** |
| PTFE (y PFA) | Tubos, asientos, cinta de roscas para O2 | 95 % | > 425 °C (mínimo de MNL36); 439 °C medido en 100 % de O2 a 10,3 MPa | [N09] tablas 1 y 2 | Preferido en tubos |
| FKM (Viton A) | Juntas de las válvulas SMC VX214, asiento del alivio, juntas tóricas | 32 % | 155 °C (mínimo de MNL36); 293 °C medido en 100 % de O2 | [N09] | Sí, en juntas |
| Silicona | Tubos a los sensores, juntas del tapón, MD3100 | 21 % | 262 °C (mín.); 302 °C medido | [N09] | Solo a baja presión, fuera de la corriente principal |
| Buna-N (NBR) | MD3100, selectora V2, juntas de los filtros SMC | 22 % | 142 °C (mín.); 385 °C medido | [N09] | Se tolera solo en la rama piloto (≤ 1,2 bar, caudal casi nulo) y en la línea de aire |
| Poliamida (Zytel 42) | — | 30 % | 183 °C (mín.); **203 °C medido en 100 % de O2**, el más bajo del ensayo | [N09] | **No** en contacto con O2. Alternativa solo para la línea de aire antes de CV2 |
| PVC | Tubos del sensor Hamilton (hoja Hamilton) | — | — | [S] *Biological Safety* 1D | No se elige. Viene en un descartable médico, en tubos de medición sin flujo al paciente: se declara |
| Policarbonato | Vaso estándar de los filtros SMC | — | — | — | No: se pide vaso metálico |

Los AIT medidos a 10,3 MPa son peores que los de baja presión: el índice de oxígeno baja cuando sube la presión [A21 4.5.1]. Aquí sirven para **ordenar** materiales, no para predecir la ignición a 0,45 MPa.

### 3.3 Material y fuente de cada pieza

| Pieza | Material elegido | Por qué es compatible | Dónde se consigue (fuente sugerida) | Limpieza |
|---|---|---|---|---|
| Reguladores PR1 y PR2 | Regulador de oxígeno para soldadura (ISO 2503), latón | Diseñado y armado para O2, sin grasa | Casas de soldadura y oxicorte | Viene limpio para O2: no se desarma. Inspección y rotulado (paso 6) |
| Antirretornos CV1 y CV2 | Antirretorno de gas ISO 5175-2, latón, rosca 9/16 UNF | Existen modelos de latón "diseñados para O2 según EIGA 13" y "limpiados según EIGA 33 / CGA G-4.1" (hoja WITT) | Casas de soldadura | Viene limpio: inspección |
| Trampa y coalescente, línea de O2 | Inoxidable 316, juntas FKM, purga manual (serie inoxidable de Parker/Watts) | Sin aluminio ni policarbonato; FKM | Exterior (no se encontró en plaza) | Completa (sección 4) |
| Trampa y coalescente, línea de aire | SMC AF20 + AFM20 con vaso metálico | Aire solamente, antes de CV2. Cuerpo de aluminio y juntas NBR: aceptable solo aquí | Seler (SMC) | Desengrase neutro (el aluminio no tolera lo alcalino) y quitar la grasa de las juntas |
| Oídos OR1 y OR2 | Oído de garrafa de latón, nuevo, agrandado a 1,7 mm | Latón [A21] | Ferreterías y casas de gas envasado | Completa, con desbarbado y ultrasonido (D-016) |
| Tubos entre el regulador y el reservorio | Cobre ACR 3/8" con racores flare de latón, o PTFE 8×6 con racores de latón | Cobre y PTFE [A21], [N09]. El caño ACR (ASTM B280) se vende limpio, deshidratado y tapado (**supuesto**: dato habitual de la norma, no verificado), pero **no** está limpio para O2 | Casas de refrigeración (cobre); Seler o Temac (PTFE) | Completa |
| Reservorio T1 | Termo de acero inoxidable 304, nuevo, con tapón metálico propio | Inoxidable de pared fina a < 0,21 MPa [A21] | Plaza (bazar, Mercado Libre) | Completa; prueba hidrostática después (D-066) |
| Alivio RV1 | Generant VRV, latón, sello de FKM (Viton) (D-063) | Latón y FKM [A21] | Exterior; Generant la vende *Cleaned & packed for Oxygen Service* | Comprarla limpia para O2; si no, completa |
| Alivio RV2 | Circle Seal serie 500 (D500-2M), latón, asiento de Viton (D-064) | Latón y FKM [A21]; ve la mezcla inspirada a ≤ 80 cmH2O | Exterior | Completa (PL-O2-01) |
| Válvulas Y201–Y203 (SMC VX214) | Cuerpo de latón C37, juntas FKM (catálogo SMC, págs. 10 y 11) | Latón y FKM [A21]. La versión VX214 trae de serie FKM, "sin aceite" ("desengrase y lavado de las piezas en contacto con el fluido", catálogo pág. 35) y fuga ≤ 10⁻⁶ Pa·m³/s. **"Sin aceite" no es "limpia para O2"**: SMC no declara un nivel de limpieza ni CGA G-4.1. **Además, el catálogo no lista el O2 entre los fluidos aplicables**: "Air, Water, Oil, Steam" y vacío medio (pág. 1), y "Material depends on fluid. Select optimal models for the fluid" (pág. 44). El uso con hasta 100 % de O2 es un **supuesto** apoyado en los materiales (latón y FKM, [A21]) y en PL-O2-01; se consulta a Seler si SMC ofrece una versión para O2 | Seler (SMC) | Inspección (paso 7) en el envase; si se ve grasa o residuo, limpieza completa del cuerpo, el tubo guía y el émbolo, desarmando la bobina, que no está en contacto con el gas. Alternativa: Bürkert 6013 por Temac, versión analítica de 24 V CC sin aceite ni grasa (137828 y 137832, DS6013 pág. 20), que tampoco declara O2 ("neutral gases"); la versión "Oxygen Fat/Oil Free" de la 228954 (12 V; ficha de Tameson vista por buscador, IA-017; por cotización) sí lo declara |
| Tubos de medición | Silicona (MPX) y los tubos del sensor Hamilton | Baja presión, sin flujo | Plaza (silicona); distribuidor médico (Hamilton) | Silicona: lavado y secado; Hamilton: descartable estéril |
| Selectora V2 | Latón, juntas NBR (SMC VR1210F; material del cuerpo sin confirmar, 8.3) | Latón; NBR en una rama de ≤ 1,2 bar. **Excepción a D-055** (el NBR no es FKM ni PTFE): ve O2 solo con falla de aire, a 0,6 bar (sección 7) | Seler (SMC) | Completa |
| Regulador E/P U203 (MD3100) | Partes mojadas: aluminio, aleaciones de cobre, níquel, buna-N, silicona e inoxidable 316 (hoja MD3100) | **Excepción a D-055** (aluminio y buna-N). Se acepta porque recibe O2 solo con falla de aire, a 0,6 bar (PR4), ventea 44–65 mL/min y no está en el camino del gas del paciente: su salida es la línea de control de V1. Se pide en la versión limpia para O2 que ofrece la hoja (D-050; RF-11) | Exterior (Marsh Bellofram), por cotización | Viene limpio para O2: inspección |
| Sellado de roscas | G: juntas planas de FKM o cobre. NPT: cinta de PTFE especificada para O2 | [A21] 5.2.3.7 (PTFE "según sus especificaciones, incluida la limpieza") | Exterior, o de plaza si su hoja dice "apta para oxígeno" | Nueva, del envase |

---

## 4. Procedimiento de limpieza para servicio con oxígeno (PL-O2-01)

Es un procedimiento propio, basado en AIGA 012/19 [A12], cuyo contenido técnico es idéntico al de CGA G-4.1 y al de EIGA Doc 33 (portada de [A12]).

**Lo que se verificó de cada documento:**
- **AIGA 012/19:** se leyó el texto completo. De ahí salen los pasos y los criterios de aceptación.
- **ASTM G93/G93M-25:** solo el alcance publicado. Es una *guía* que describe métodos de limpieza, de inspección y de preservación, pero **no fija** un nivel de limpieza para cada aplicación: da ejemplos (resumen en ASTM y ANSI). AIGA 012 cita G93 como su referencia de métodos [A12 4.3.4].
- **ISO 15001:2010** (equipos de anestesia y respiratorios, compatibilidad con O2): solo el alcance publicado. Cubre la limpieza, la resistencia a la ignición y la toxicidad de los productos de combustión para piezas que pueden estar en contacto con O2 a más de 50 kPa, en condición normal o de falla simple. **No se pudo leer el texto:** iso.org rechazó la descarga y el catálogo de iTeh no mostró el contenido. Un límite de 550 mg/m² que aparece en un resumen de terceros **no se usa**.

Por eso el criterio de aceptación es el de AIGA 012, el único verificado.

**Alcance.** Toda pieza aguas abajo de CV1 y CV2, toda la línea de O2 desde F1, la rama piloto y la línea de aire desde F3. En la línea de aire se aplica igual, porque el gas es respirable.

**Responsable.** Una persona capacitada supervisa y decide si una pieza está limpia [A12 4.2].

**Antes de empezar** [A12 4.1]:
- **Evaluación de riesgos** de los agentes de limpieza.
- **Ropa limpia** y guantes de nitrilo sin talco ni pelusa.
- Nada que se haya usado en mecánica automotriz.
- Hoja de seguridad de cada producto a mano.

### 4.1 Pasos

1. **Recepción y clasificación.**
   - Las piezas que vienen limpias para O2 de fábrica se inspeccionan en su envase y **no se desarman**: reguladores ISO 2503, antirretornos ISO 5175-2, MD3100 limpio para O2, válvula de alivio pedida limpia.
   - Las válvulas SMC VX214 vienen "sin aceite" de fábrica, pero no limpias para O2: se inspeccionan (paso 7) sin desarmar y, si no pasan, se limpian completas.
   - Si el envase está abierto o dañado, o el rótulo no se lee, se reinspeccionan y, si hace falta, se limpian [A12 §10].
2. **Desarme y separación** [A12 §5].
   - Se sacan las partes no metálicas que el agente de limpieza pueda dañar. Se limpian aparte o se cambian por repuestos nuevos.
   - En los filtros SMC de la línea de aire se quita la grasa de fábrica de las juntas: la hoja dice que vienen "ligeramente lubricadas".
3. **Limpieza mecánica previa** [A12 6.1].
   - Desbarbado de los oídos agrandados y de toda pieza mecanizada (tapón, pasamuros).
   - Soplado con aire seco libre de aceite o nitrógeno, o aspirado de la viruta [A12 6.1.4].
   - Cualquier partícula en una línea de O2 es una fuente de ignición (D-016).
4. **Desengrase acuoso** [A12 6.2.4].
   - **Agente:** detergente alcalino de baja espuma, que se enjuague fácil y deje poco residuo. Se prepara con agua caliente a la temperatura que indique el fabricante. Con aluminio (filtros SMC de aire) se usa un detergente neutro: los alcalinos atacan el aluminio (**supuesto**: dato químico general, no de [A12]). **Con latón, nada que contenga amoníaco**: el amoníaco produce fisuras por corrosión bajo tensión en el latón (el catálogo SMC, pág. 43, advierte que los gases corrosivos producen fisuras por corrosión bajo tensión; que el amoníaco sea uno de ellos para el latón es dato químico general, **supuesto**).
   - **Método:** por **inmersión** para las piezas con cavidades angostas (oídos, racores, cuerpos de válvula). El rociado no sirve para ellas [A12 6.2.4.3]. Se ayuda con agitación o ultrasonido y se gira la pieza para sacar el aire atrapado.
   - **Alternativa con solvente** para piezas que no toleran el agua: alcohol isopropílico. AIGA 012 lo nombra entre los solventes usados para O2 [A12 6.3.1]. Es inflamable: solo por inmersión, en un lugar ventilado, y después se deja evaporar del todo antes de cualquier contacto con O2 [A12 4.3.1.2].
5. **Enjuague** [A12 7.1].
   - **Enseguida**, sin dejar que la pieza se seque entre la limpieza y el enjuague.
   - Primero con agua potable. El enjuague final, con agua destilada o desionizada (**supuesto**: AIGA admite agua de mejor calidad para mantener la limpieza).
   - Se enjuaga hasta que el pH del agua de salida quede a ±0,2 del pH del agua de entrada [A12 7.1].
6. **Secado** [A12 7.2].
   - Se escurre y se sopla con **aire seco libre de aceite o nitrógeno**: punto de rocío ≤ −40 °C y ≤ 5 mg/m³ de aceite [A12 3.2.3]. El aire del compresor del taller **no** sirve.
   - En el contexto del proyecto, la fuente es un tubo de nitrógeno industrial (**supuesto**). Con nitrógeno hay riesgo de asfixia: se trabaja con ventilación [A12 4.1].
   - Se considera seca con un punto de rocío de −30 °C o menos [A12 7.2]. Si se usa estufa, la temperatura no debe dañar los no metálicos (**supuesto**: ≤ 60 °C).
7. **Inspección** [A12 §8]. Se usan los métodos en este orden, porque ninguno solo alcanza para demostrar el límite (tabla 4 de [A12]):
   1. **Luz blanca intensa**, sin aumento: sin aceite, grasa, pintura, marcas, residuos del agente de limpieza, partículas, pelusa, restos de soldadura ni humedad. Detecta partículas de más de 50 µm, pero el aceite recién por encima de ~500 mg/m².
   2. **Luz ultravioleta** de 250–400 nm, más de 800 µW/cm² sobre la superficie: sin fluorescencia de hidrocarburos ni de residuos. Se usa solo después de que pase la luz blanca. Con protección para los ojos y la piel.
   3. **Prueba de frotado** con un paño blanco sin pelusa, en las zonas que no se ven.
   4. **Prueba de ruptura de agua** en superficies metálicas lisas: la película de agua no se corta durante al menos 5 s. Detecta 30–60 mg/m². Alternativa: tintas o marcadores de prueba de 50 mg/m². La tinta se borra después.
   5. **Extracción con solvente** en las piezas que no se pueden mirar por dentro (oídos, tubos, racores), con alcohol isopropílico y pesando el residuo con la fórmula de [A12 8.1.5.1]. Detecta menos de 10 mg/m². Hace falta una balanza analítica de 0,1 mg (**supuesto**: la de un laboratorio de la universidad).
   6. **Prueba de olor**, obligatoria en aplicaciones médicas [A12 8.1.6]. Si huele a solvente, se vuelve a purgar; si huele a detergente, se vuelve a enjuagar y secar.

   **Criterio de aceptación** [A12 9.1]:
   - Contaminantes no volátiles < **220 mg/m²**.
   - Partículas de 500–1000 µm: ≤ 22 por m².
   - Ninguna partícula mayor de 1000 µm.
   - Partículas en total: ≤ 110 mg/m² o ≤ 825 por m².
   - Fibras sueltas de pelusa de ≤ 2000 µm, sin acumulación.

   Si una pieza falla, se vuelve a limpiar. Si falla de nuevo, se revisa el método [A12 8.1].
8. **Embolsado** [A12 §10].
   - Enseguida, en un lugar limpio: bolsas plásticas nuevas y limpias, cerradas, y tapones en todas las aberturas.
   - **Sin adhesivos** sobre superficies que vayan a estar en contacto con O2. **No** se usa cinta tipo *duct tape*: su adhesivo no es compatible con O2 y cuesta sacarlo.
   - El termo se puede cerrar con una leve presión de nitrógeno seco, rotulado con el gas y la presión.
   - Las piezas limpias se guardan **separadas** de las que no lo están.
9. **Rotulado** [A12 §11].
   - El rótulo va en la bolsa, nunca pegado a la pieza, y dice "LIMPIO PARA SERVICIO CON OXÍGENO".
   - Además: "Limpiado según PL-O2-01", la fecha, quién inspeccionó, la descripción y el número de pieza, "No abrir hasta el uso" y, si corresponde, el aviso de asfixia por nitrógeno.
10. **Montaje.**
    - Herramientas limpias y guantes limpios.
    - Antes de montar, se mira de nuevo cada pieza que se pueda ver [A12 §10].
    - **Roscas G:** junta plana (FKM, PTFE o cobre recocido) y **sin cinta**.
    - **Roscas NPT** (MD3100, adaptadores): cinta de PTFE especificada para O2, en la menor cantidad posible y sin cubrir el primer hilo, para que no se meta en la corriente [A21 5.2.3.7].
    - **Sin lubricantes.** Si una pieza lo necesitara, solo uno aprobado para O2: los listados de BAM, por lo general fluidos de clorotrifluoroetileno (CTFE) espesados con sílice [A21 5.5]. Mínimo y no visible desde afuera. Esos fluidos no van sobre aluminio sometido a torque o rozamiento [A21 5.5].
11. **Prueba de presión y de fugas** [A12 10.2].
    - Neumática con aire seco libre de aceite o nitrógeno. Hidráulica (el termo, D-066) solo con agua, y después secado y purga.
    - Las fugas se detectan por caída de presión, con el MPX5100DP en el reservorio. Si se usa un líquido detector, tiene que ser apto para O2 (**supuesto**) y se enjuaga después.
12. **Registro** [A12 12.1]. Planilla por lote: pieza, método, agente y su lote, resultados de cada inspección, quién y cuándo.

### 4.2 Lo que no se puede usar

- **Aceites y grasas comunes:** minerales, vaselina, grasa de silicona no aprobada para O2, lubricantes en aerosol (tipo WD-40), grasa de las juntas de fábrica. Arden en O2. Solo, y si hace falta, lubricantes aprobados para O2 [A21 5.5].
- **Cinta de teflón de plomería o de gas** que no esté especificada para O2, y selladores anaeróbicos comunes [A21 5.2.3.7].
- **Cinta adhesiva y etiquetas autoadhesivas** sobre superficies en contacto con O2 [A12 §10, §11].
- Marcadores, crayones o pintura sobre esas superficies [A12 §2.2].
- **Aire de compresor de taller** para soplar o secar: lleva aceite [A12 3.2.3].
- Trapos con pelusa, guantes con talco, ropa o herramientas usadas en mecánica o con combustibles [A12 4.1].
- En la línea de O2: aluminio, policarbonato y poliamida (sección 3).

---

## 5. Procedimientos de medición (no se ejecutan: no se construye)

### 5.1 Ajuste de PR1/PR2 y caída del antirretorno (D-051)

1. Con V_O2 (o V_AIRE) abierta y el reservorio venteado a la atmósfera, ajustar el regulador hasta que **PG1 (o PG2) marque 2,50 bar**.
2. Anotar la presión que marca el manómetro propio del regulador. La diferencia es la caída en el antirretorno y en el tubo a ese caudal.
3. **Criterio:** si la caída pasa de 0,1 bar (**supuesto**), revisar el diámetro del tubo o el antirretorno.
4. Confirmar el caudal de la línea con la calibración por velocidad de llenado (fase 3).

### 5.2 Verificación del alivio RV1 (D-052, D-063)

*Revisado el 20/11 (D-063): la válvula viene preajustada a 0,865 bar (12,5 psig) y se agrega la primera apertura.*
1. Montar RV1 en un recipiente de prueba con un manómetro de referencia de 0–1,6 bar, clase 0,6 o mejor (**supuesto**), alimentado con aire seco limpio para O2 por una aguja.
2. **Primera apertura:** con la válvula sin actuar desde hace al menos 24 h (**supuesto**), subir la presión despacio y anotar la primera indicación de flujo (burbujeo en la descarga o caída del ritmo de subida).
3. Hacer 5 aperturas más. **Criterio:** todas, incluida la primera, entre 0,82 y 0,91 bar (sección 2.2), y cierre por encima de 0,80 bar.
4. Si una apertura queda fuera y la válvula admite ajuste, llevarla a 0,865 ± 0,02 bar y repetir desde el paso 2. Si no, rechazarla.
5. Precintar el ajuste.

### 5.3 Orificio inspiratorio equivalente (D-053)

Es el mismo principio de la calibración por velocidad de llenado, pero vaciando el reservorio. *Revisado el 20/11 (R8-02 y R8-03): el criterio de aceptación pasó a la condición de medición y el caudal se corrige por la temperatura del gas.*

**Por qué hay que corregir la temperatura (R8-03).**
- El vaciado de 0,8 a 0,6 bar por ~2,75 mm saca ~0,2 L atm en ~0,12 s. En ese tiempo un termo metálico casi no intercambia calor con el gas, y el proceso es casi adiabático.
- Entonces dP/dt = k·(R·T/V)·ṅ, con k entre 1 (isotérmico) y γ = 1,4 (adiabático) para aire y O2. Calcular ṅ con la fórmula isotérmica sobreestimaría el caudal hasta un 40 %, y d_eq hasta un 18 %.
- El banco no lo muestra: su reservorio es isotérmico [M §3.1].
- k se mide en el mismo registro (pasos 4 y 5). *Es un argumento físico: el valor real de k depende del termo y solo se conoce midiendo.*

**Pasos.**
1. Con las líneas cerradas y el puerto del paciente abierto a la atmósfera, llenar el reservorio a 0,8 bar y esperar a que la presión quede estable (equilibrio térmico; ≥ 60 s, **supuesto**). Anotar P₀ y la temperatura ambiente T₀.
2. Abrir V_INSP y registrar la presión del MPX5100DP en cada tick.
3. Cerrar V_INSP cuando la presión baje de 0,58 bar. Anotar la última lectura con la válvula abierta, P_c.
4. Esperar a que la presión deje de subir (el gas se recalienta) y anotar P_eq.
5. Exponente: k = (P₀ − P_c)/(P₀ − P_eq). Tiene que quedar entre 1 y 1,4; si no, revisar fugas y el transductor.
6. Caudal molar a 0,7 y 0,6 bar (presiones absolutas): ṅ = V/(k·R·T₀)·(P₀/P)^((k−1)/k)·|dP/dt|, con el volumen medido del termo (D-008). El último factor corrige la densidad del gas enfriado (con k = 1,4 vale ~1,02 en 0,7 bar).
7. Comparar con la ecuación del orificio del banco para 2,75 mm y Cd 0,8 a esas presiones (`dimensionado.flujo_molar`), corregida por la temperatura del gas que pasa por el orificio: d_eq = 2,75 mm × √(ṅ_medido / (ṅ_modelo·(P₀/P)^((k−1)/(2k)))). Promediar los dos puntos.
8. **Criterio de aceptación: d_eq medido entre 2,77 y 2,82 mm.** Si queda abajo, agrandar OR3 un paso de mecha (0,05 mm); si queda arriba, rehacer OR3 en un niple nuevo con la mecha anterior.

**Por qué esa ventana y no 2,75 ± 0,05 mm (R8-02;** `neumatica_calculos.py` **I).** La medición se hace con Paw = 0 y el reservorio en 0,6–0,7 bar, pero el conjunto OR3 + V_INSP no tiene la curva de un orificio: en la banda de servicio (reservorio de 0,45 a 0,8 bar, Paw de 0 a 70 cmH2O, aire y O2) su d_eq queda entre 0,984 y 1,008 veces el medido. Para cumplir en toda la banda:
- **pausa ≥ 50 ms (D-013):** el d_eq mínimo en la banda tiene que ser ≥ 2,725 mm (`dimensionado.py --oido 1.698 --orificio 2.725`: 51 ms; con 2,72 da 50 ms y FALLA), así que el medido ≥ 2,725/0,984 = 2,77 mm;
- **pico ≤ 103,9 L/min (D-014):** el d_eq máximo tiene que ser ≤ 2,85 mm (con 2,86 da 104,6 L/min y FALLA), así que el medido ≤ 2,85/1,008 = 2,83 mm, que se redondea a 2,82.

La tolerancia anterior, 2,75 ± 0,05 mm, aceptaba conjuntos que no cumplen la pausa: medido en 2,70 mm, el conjunto queda en ~2,66 mm en la esquina de la banda, y `--orificio 2.70` ya da 45 ms.

Diámetro inicial de OR3: **2,85 mm**, calculado con C y b de la VX214 de 5 mm (catálogo SMC, 2.3). Según el modelo, el conjunto mide 2,773 mm (C y b) o 2,784 mm (Cv): dentro de la ventana. Lo que queda abierto en la cuenta es el paso de mecha: C y b medidos por SMC con aire y escalados para el O2.

**Prueba análoga para V_O2/V_AIRE (D-059).** Con PG1/PG2 en 2,50 bar y caudal, medir la velocidad de llenado del reservorio con 0,5 y con 0,8 bar, con la misma corrección:
- k = (P_c − P₀)/(P_eq − P₀) al cerrar la válvula: en el llenado el gas se calienta, y la presión baja después del cierre;
- ṅ con la fórmula del paso 6, sin la corrección del paso 7: el gas que pasa por el oído está a temperatura ambiente.

La cuenta da 0 % y 0,1 % menos que el banco; **criterio** (**supuesto**): ≤ 5 % en 0,8 bar. Si da más, se revisa la válvula (paso obstruido o mal armado tras la limpieza).

**La misma corrección vale para la calibración del caudal por línea de la fase 3** en el equipo real. En el banco, k = 1.

### 5.4 Alivio del circuito RV2 y prueba de alivio de RMVS (D-064, D-065)

*Revisado el 20/11 (D-064): se retira el ensayo de caudal de RV2 (≥ 60 L/min), que RMVS no pide, y se agrega la reacción ante V_INSP trabada (D-065).*
1. **Apertura de RV2:** en un recipiente con un manómetro de agua o uno de referencia de 0–100 cmH2O, medir la primera indicación de flujo, también después de 24 h sin actuar (**supuesto**). **Criterio:** entre 72,2 y 79,8 cmH2O (76 ± 5 %).
2. **Prueba de RMVS App. B, con el ventilador funcionando:** Vt de 250–300 mL, PEEP 10, f 10, límite y alarma en 35; comprimir el pulmón de prueba hasta la alarma y anotar el máximo. Después, límite en 70, sacar el pulmón y ocluir el extremo del paciente. **Criterio:** Paw ≤ 80 cmH2O y `PAW_ALTA` activa.
3. **V_INSP trabada (D-065):** con el extremo ocluido, forzar V_INSP abierta desde afuera (bobina alimentada aparte, **supuesto** de método) y medir Paw. **Criterio:** el firmware pone el piloto en 0 y Paw baja a menos de 15 cmH2O (**supuesto**; el cálculo da 8,6), con `PAW_ALTA`, buzzer de falla y trama `E`.
4. **Watchdog:** con el extremo ocluido, colgar el firmware (versión de prueba) y verificar que, al reiniciar el Uno, V_INSP cierra y Paw baja.

### 5.5 Fuga inversa y cruzada (RMVS)

1. Presurizar a 2,5 bar el lado de salida de CV1 y de CV2, con su entrada abierta a la atmósfera a través de un caudalímetro de burbuja.
2. **Criterio:** < 100 mL/min por cada antirretorno, nuevo y después de 100 ciclos de V_O2/V_AIRE (**supuesto** de cantidad de ciclos) [S].

### 5.6 Prioridad de la selectora V2 (D-050)

1. Con el aire en 1,2 bar y el O2 en 0,6 bar, la salida de V2 tiene que marcar 1,2 bar.
2. Cerrar el aire: la salida tiene que pasar a 0,6 bar sin bajar de 0,3 bar en el cambio (**supuesto**).
3. El MD3100 tiene que mantener 20 cmH2O de orden durante el cambio.

---

## 6. Datos que no se pudieron leer y bloqueos

| Qué | Problema | Qué se hizo |
|---|---|---|
| Hoja de la Bürkert 6013 (kv) | burkert.com respondió "Access Denied" a la descarga automática; tameson.com dio 429 (demasiados pedidos). Además, las hojas que se pidieron, DS8713 y DS8746, **no son de la 6013**: son de los controladores de caudal másico 8713 y 8746, que nombran a la 6013 solo como producto combinable. El error venía de la referencia 12 de `fase8_esquema_electrico.md` | Santiago bajó DS8713 y DS8746 (en `datasheets/`, no se usan). La hoja correcta, **DS6013** (edición 2023-05), se encontró con el buscador web como copia de un distribuidor y está en `datasheets/Burkert_DS6013_valvula_6013.pdf`. Da los kv (7.1) y la tabla de pedido; no trae los artículos de 12 V CC, que salen de las fichas de Tameson (228954 y 125305) |
| Catálogo SMC VX21/22/23 (válvulas Y201–Y203) | Pesa 16 MB y la lectura automática lo rechazó por tamaño | Se descargó entero el 20/11 desde smc.eu y se leyó con pymupdf; copia en `datasheets/SMC_VX21-22-23_catalogo.pdf`. La bobina de 12 V CC figura como **tensión especial** (pág. 3); desde el 20/11 las bobinas son de 24 V CC, tensión estándar (código A, pág. 11), con un convertidor en el esquema eléctrico (D-040) |
| Catálogo Parker 0300-2 (FRL de inoxidable) | parker.com respondió "Access Denied" | Los datos del modelo (316, FKM, purga manual, 0,3 µm) salen de un buscador y de la página de un distribuidor (MFCP). Pendiente de pedir a Santiago |
| Mercado Libre Uruguay | Las páginas de listado respondieron 403 a la lectura automática | Se buscó con el buscador web. Los precios son los que mostró el buscador el 19/11, no la página (lista de materiales) |
| Texto de ISO 15001 | iso.org respondió 403; el catálogo de iTeh no mostró el contenido | Se cita solo el alcance (sección 4) |
| Caída de presión de los antirretornos ISO 5175-2 de soplete a 75 L/min | Sin hoja de un modelo de plaza | Medición (5.1) |
| Tolerancia de apertura de la Circle Seal L500 | Ni su hoja ni el catálogo completo de Circle Seal la dan | Deja de ser la candidata (D-063); queda como alternativa ajustada en un banco (5.2) |
| Página de la Straval RVI20-P (alivio de membrana) | straval.com respondió 403 a la lectura automática | Se buscó con el buscador: solo apareció la versión RVi-20-EX, sin el Cv. No se usa |

---

## 7. Supuestos y limitaciones

**Supuestos** (además de los marcados en el texto):

| Supuesto | Dónde pesa | Qué lo confirmaría |
|---|---|---|
| C y b de SMC (medidos con aire, ISO 6358) valen para el O2 escalados por √(M_aire/M_O2); el Cv como kv sirve de control | Diámetro inicial de OR3 (2,85 mm) y pérdida de las válvulas de mezcla (−0,1 %) | Las mediciones de 5.3 |
| Volumen piloto de 30 mL | O2 venteado con el aire caído | El volumen de la línea de control del circuito elegido |
| Diámetros internos del caño ACR (paredes de 0,76 y 0,81 mm) | Pérdida de carga | La hoja del caño comprado |
| Tipo de toma de gas del hospital | Conector de entrada | El hospital |
| Agua destilada en el enjuague final, nitrógeno industrial para secar, balanza de laboratorio | Procedimiento de limpieza | Disponibilidad |
| La regla de AIGA 021 sobre el aluminio se aplica a baja presión | Exclusión del aluminio en la línea de O2 | Evaluación de riesgos (ASTM G63/G94, no leídas) |
| Las SMC VX214 (latón C37 y FKM) sirven con hasta 100 % de O2, aunque el catálogo no lista el O2 entre sus fluidos | Válvulas Y201–Y203; RMVS Gas 4 | Consulta a Seler/SMC antes de construir, o una válvula declarada para O2 (3.3). No se hace en este trabajo: el respirador no se construye |
| Exponente politrópico del reservorio entre 1 y 1,4; equilibrio térmico en ≥ 60 s | Procedimiento 5.3 y calibración por velocidad de llenado (fase 3) | La medición de k en el mismo registro (5.3) |
| Tolerancia de apertura de ±5 % de la Generant VRV (RV1) y la Circle Seal serie 500 (RV2), dato del fabricante; primera apertura dentro de la misma banda | Ventana de RV1 (2.2); apertura de RV2 ≤ 80 (2.3) | Procedimientos 5.2 y 5.4, con la primera apertura |
| La válvula espiratoria real descarga como la del banco (5 cmH2O/(L/s) sobre el piloto) | Presión con V_INSP trabada (2.3) | Ensayo 5.4, paso 3 |
| La curva de la D500-2M a 1,08 psig sale de interpolar las filas de 1 y 1,5 psig del catálogo | Presión con V_INSP trabada (2.3) | Ensayo 5.4 |

**Limitaciones:**
- **No se construye ni se limpia.** El procedimiento se basa en una guía verificada, pero no se ensayó. La compatibilidad con O2 se argumenta con datos de material; no hay ensayos de ignición del conjunto.
- **Falla de V_INSP trabada abierta sin la reacción del firmware** (D-064, D-065). La válvula de alivio real casi no descarga cerca de su apertura: sin D-065, con el extremo ocluido la presión llega a 82–84 cmH2O (2.3). Con D-065, a menos de 10. *Hasta el 20/11 esta limitación era "alivio del circuito sin modelo comercial verificado" (D-057).*
- **Válvulas con O2 fuera de los fluidos de su hoja.** El catálogo SMC no lista el O2 para la VX214 (3.3). Se usa por sus materiales y con PL-O2-01; va a la matriz RMVS (Gas 4) como cumplimiento parcial.
- **Excepción de materiales en la línea piloto** (D-050, D-055; 20/11, RF-11). El MD3100 tiene aluminio y buna-N entre sus partes mojadas, y la selectora V2 tiene juntas de NBR. D-055 excluye el aluminio de la línea de O2 y solo admite FKM y PTFE como no metales. Se aceptan porque reciben O2 solo con falla del aire, a 0,6 bar y con unas decenas de mL/min, fuera del camino del gas del paciente, y el MD3100 se pide limpio para O2. Va a la matriz RMVS (Gas 4) como cumplimiento parcial. Si no se acepta, la alternativa es alimentar el piloto solo con aire (D-050): con el aire caído, el piloto queda en 0 y no se ventila.
- **Compensación de PEEP con V_INSP** (RMVS App. B, aspiración cerrada; D-069, 23/11). No hay flujo de base: la PEEP se sostiene con pulsos de 10 ms de V_INSP en la pausa y la espiración (con el simulador del banco y la sonda emulada, paw mínima 6,72 cmH2O). Supone una válvula que responde en un tick (el catálogo de la VX214 no da el tiempo de respuesta) y, en el banco, junta respiraciones mientras compensa.
- **Contraflujo por V_INSP.** La VX214 no bloquea si la presión del puerto 2 supera a la del puerto 1 (catálogo SMC, pág. 10). Con una falla total de gas (reservorio por debajo de Paw), en la espiración vuelve gas del paciente al reservorio. Lo detectan `GAS_FALLA` y `PAW_BAJA`. El banco modela la válvula como ideal.
- **Sin humidificación.** El gas llega seco al paciente. F5, en un circuito de una rama con la válvula espiratoria junto al paciente, no recibe el gas espirado: es solo un filtro bacteriano/viral. El banco también supone gas seco [M §10.2].
- **Mediciones por velocidad de llenado o vaciado.** En el equipo real hay que corregir la temperatura del gas (5.3); el banco tiene un reservorio isotérmico.
- **Alivio del reservorio:** la ventana de 0,82–0,91 bar es estrecha para una válvula de resorte. Depende del ajuste individual (5.2).
- **Falla de un reductor del piloto:** el MD3100 recibiría 2,5 bar con una falla simple, más que sus 1,4 bar admisibles (2.4).
- **Mangueras de entrada.** La manguera de soldadura (ISO 3821) no cumple ISO 5359, que pide RMVS Gas 1a. Se acepta por la emergencia [C p. 5] y se declara; la alternativa es una manguera médica de los proveedores de gases medicinales.
- **Marcado "High-Flow Device"** (RMVS). Cada línea toma hasta 75 L/min cuando repone, entre 50 y 200 L/min: las entradas se rotulan con el gas, la presión nominal y "High-Flow Device". Va a la matriz RMVS.
- **PVC en los tubos del sensor Hamilton.** RMVS pide evitar PVC en el camino de gas del paciente. Son tubos de medición sin flujo hacia el paciente, de un descartable médico: se declara.
- **Biocompatibilidad (ISO 18562, citada por RMVS).** No se evalúa. Los materiales elegidos en el camino del gas son metales, fluoropolímeros y silicona; las partes en contacto con el paciente son descartables médicos.
- **El banco no modela** las pérdidas en tubos, filtros y antirretornos, la alimentación del piloto, el HMEF ni el retardo de los tubos a los sensores (2.5).

---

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

## 9. Decisiones

En `Diseño/registro_decisiones_ia.md`. Estado al 20/11/2026 (columna agregada por RF-22):

| Decisión | Tema | Estado |
|---|---|---|
| D-050 | Alimentación del piloto por selectora: aire a 1,2 bar y O2 a 0,6 bar (con la excepción de materiales del MD3100 y de V2, RF-11) | Vigente (confirmada el 23/11) |
| D-051 | Ajuste de la presión de trabajo en la entrada del oído, con caudal; tramo de 3/8" o 8×6 | Vigente (confirmada el 23/11) |
| D-052 | Ventana de apertura del alivio del reservorio: 0,82–0,91 bar; Swagelok RL3 descartada (la candidata la fija D-063) | Vigente en la ventana |
| D-053 | Orificio inspiratorio equivalente = OR3 + V_INSP (SMC VX214 de 5 mm); OR3 inicial de 2,85 mm con C y b del catálogo SMC, ajustado por medición (revisada el 20/11: d_eq medido de 2,77 a 2,82 mm, con corrección de temperatura) | Vigente (confirmada el 23/11) |
| D-054 | Orden de filtros: trampa de 5 µm → coalescente de 0,3 µm | Vigente (confirmada el 23/11) |
| D-055 | Materiales y fuentes: línea de O2 sin aluminio ni policarbonato; reguladores y antirretornos de soldadura para O2; mangueras de entrada | Vigente (confirmada el 23/11) |
| D-056 | Procedimiento de limpieza PL-O2-01, basado en AIGA 012/19 (= CGA G-4.1), con el límite de 220 mg/m² | Vigente (confirmada el 23/11) |
| D-057 | Alivio del circuito: requisito de caudal | Reemplazada por D-064 (20/11) |
| D-058 | Circuito del paciente descartable con válvula espiratoria y línea de control; sensor Hamilton 281637 | Vigente (confirmada el 23/11) |
| D-059 | V_O2/V_AIRE en serie con los oídos: SMC VX214 de 3 mm, pérdida de 0,1 % como máximo, sin cambiar el orden de la consigna | Vigente (confirmada el 23/11) |
| D-063 | Alivio del reservorio: 0,865 bar ±5 %, Generant VRV limpia para O2 (reemplaza el valor de D-015) | Vigente |
| D-064 | Alivio del circuito: 76 cmH2O ±5 %, Circle Seal serie 500; sin requisito de caudal (reemplaza el valor de D-021 y a D-057) | Vigente |
| D-065 | Firmware: con V_INSP trabada abierta, piloto en 0 y sin reposición | Vigente |
| D-066 | Prueba hidrostática del termo a 1,6 bar (reemplaza el valor de D-030) | Vigente |
| D-069 | Aspiración cerrada de RMVS App. B: compensación de PEEP con pulsos de V_INSP, sin hardware nuevo (23/11; antes, incumplimiento declarado) | Vigente |

## 10. Referencias

1. AIGA 012/19, *Cleaning of Equipment for Oxygen Service* (técnicamente idéntico a CGA G-4.1 y a EIGA Doc 33). Asia Industrial Gases Association, 2019.
2. AIGA 021/20, *Oxygen Pipeline and Piping Systems*. Asia Industrial Gases Association, 2020.
3. Smith S. *Effect of Oxygen Concentration on Autogenous Ignition Temperature and Pneumatic Impact Ignitability of Nonmetallic Materials*. Journal of ASTM International, 2009 (NASA NTRS 20090001157).
4. ASTM G93/G93M-25, *Standard Guide for Cleanliness Levels and Cleaning Methods for Materials and Equipment Used in Oxygen-Enriched Environments* (solo el alcance publicado).
5. ISO 15001:2010, *Anaesthetic and respiratory equipment — Compatibility with oxygen* (solo el alcance publicado).
6. ISO 1219-1:2012, *Fluid power systems and components — Graphical symbols and circuit diagrams — Part 1* (convenciones de los símbolos).
7. MHRA, RMVS001 v4.0: Gas 1, Gas 3, *Biological Safety*, *Pressurised gas input operated ventilators* y App. B.
8. Hojas: Swagelok MS-01-141 (válvulas de alivio R y RL), Circle Seal L500 y catálogo completo de válvulas de alivio de Circle Seal (series 500, L500 y 5100: tolerancias y tablas de caudal; `datasheets/CircleSeal_catalogo_valvulas_alivio.pdf`), página de la Generant VRV (generant.com, 20/11/2026), SMC AC-A (AF/AFM), Hamilton Medical 689568/03 (sensores de flujo), WITT Ultra 30 (antirretorno ISO 5175-2), Marsh Medical MD3100, Bürkert DS6013 (*Type 6013, Plunger valve 2/2-way direct-acting*, edición 2023-05: kv en 7.1 y tabla de pedido en 10.3).
9. Manual del banco RE-MDB-001 v1.1 (§2, figura 2, y §3.1) y `banco_lib/simulacion.py`.
10. Consigna del Obligatorio 2, Opción A (pp. 5–8).
11. Fichas de Tameson de las Bürkert 228954 y 125305 (12 V CC; Cv 0,35 de la 125305), vistas por buscador el 19/11/2026. Alternativa a las SMC.
12. VDI/VDE 2173, *Strömungstechnische Kenngrößen von Stellventilen* (definición del kv para gases; solo el criterio general, no leída).
13. SMC, *Direct Operated 2 Port Solenoid Valve Series VX21/22/23* (catálogo VX21-22-23-D, smc.eu, descargado el 20/11/2026): fluidos aplicables (pág. 1), especificaciones comunes y bobinas (pág. 3), caudal C, b y Cv para aire (pág. 5) y para vacío medio con presión (pág. 10), códigos de pedido (págs. 7 y 11), glosario ("oil-free", pág. 35), fórmulas de caudal de ISO 6358 (pág. 36) y precauciones (pág. 43); números de página impresos (el PDF suma 4). Copia en `datasheets/SMC_VX21-22-23_catalogo.pdf`.
