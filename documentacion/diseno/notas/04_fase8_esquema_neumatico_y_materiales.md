# Fase 8 (b) — Esquema neumático y lista de materiales (18 al 26 nov)

## Esquema neumático

### Lo que exigen los documentos

**Circuito del paciente** [C p.6]:
- una sola rama
- válvula espiratoria activa junto al paciente, comandada por línea piloto (cerrada en la inspiración, con la presión de PEEP en la espiración)
- sensor de flujo y toma de presión proximales

**Mezclador** [C p.7]:
- Cada gas entra por una línea con **reductor de presión, restricción fija y válvula on-off**.
- Las dos líneas descargan en un **reservorio rígido con transductor de presión**.
- Como restricción se sugiere un **oído de quemador de garrafa común, nuevo y libre de grasa**. Su diámetro se elige según la presión de trabajo, el flujo requerido y el régimen de flujo por el orificio.

**Reservorio** [C p.7]:
- rígido, **metálico**, **compatible con oxígeno** y apto para la presión de trabajo
- **con válvula de alivio**
- volumen sugerido: al menos 1 L; por ejemplo un **termo de acero inoxidable** con el tapón modificado para montar los conectores

**Entradas de gas** [C p.7-8]:
- mínimo obligatorio: **reductores de presión, filtros coalescentes y trampas de agua**, además de los transductores necesarios
- sugerido: **válvulas antirretorno** en cada entrada y materiales compatibles con O2

### Orden de componentes que propone el roadmap [R]

Hay que dibujarlo con simbología normalizada:

1. Por cada gas: entrada → filtro coalescente → trampa de agua → regulador → antirretorno → oído → válvula on-off. *(20/11: D-054 invirtió el orden de los filtros, trampa de 5 µm → coalescente de 0,3 µm; el esquema y `Diseño/fase8_esquema_neumatico.md` siguen D-054.)*
2. Reservorio con transductor (MPX5100DP) y alivio.
3. Válvula inspiratoria (V_INSP).
4. Celda de O2 en la rama inspiratoria.
5. Rama única → sensor de flujo (Hamilton + SDP810) y toma de presión (MPX5010DP) proximales → paciente.
6. Válvula espiratoria (tipo hongo) con su línea piloto, comandada por una válvula piloto con PWM.
7. Opcional: alivio mecánico del circuito, que es el `alivio_circuito_cmh2o` de `equipo.json`.

**Anotar en el esquema** las presiones de trabajo, los diámetros y los flujos de la fase 1 [R].

El modelo simulado está en la Figura 2 del manual [M §2, p.5]. Sirve de referencia de topología, aunque el esquema del grupo tiene que agregar filtros, trampas y antirretorno, que el banco no modela.

### Detalles del modelo que conviene reflejar o comentar [M §3.1]

- La fuga o desconexión se modela **entre el sensor de flujo y el paciente** [M §3.1], así que el sensor ve el flujo que se escapa.
- **(derivado)** La celda de O2 está en la rama inspiratoria y ve la composición del gas que sale del reservorio, con el retardo de mezcla de unos 50 mL de rama [B].
- La válvula espiratoria es "tipo hongo" y abre en proporción a Paw − Ppiloto.

## Lista de materiales [C p.7-8; R]

### Columnas obligatorias

- componente
- **proveedor**
- **precio**
- **plazo de entrega**
- **alternativa para cada componente crítico**

Agregados del roadmap: **compatibilidad con O2** (reservorio, válvulas, mangueras y oídos nuevos y sin grasa) y origen (plaza o exterior).

### Criterios

- Componentes preferentemente **en plaza**. Proveedores del exterior solo para lo que no se consiga localmente [C p.7].
- Contexto de pandemia con las cadenas de suministro interrumpidas [C p.5]: el plazo y la alternativa son parte de la justificación.

### Componentes que aparecen en los documentos (para no olvidar ninguno)

| Grupo | Componentes |
|---|---|
| Control y procesamiento | Arduino Uno; Raspberry Pi con pantalla táctil; buzzer del control; buzzer de alarmas clínicas del procesamiento; adaptador de niveles 5 V ↔ 3,3 V |
| Sensores | Sensor de flujo proximal de orificio variable tipo Hamilton; SDP810-500Pa; MPX5010DP; MPX5100DP; celda de O2 galvánica con conector plug de audio (o potenciómetro como reemplazo) |
| Acondicionamiento | Componentes del amplificador de la celda (amplificador operacional, resistencias, capacitores); filtros |
| Neumática por línea (× 2) | Reductor de presión; filtro coalescente; trampa de agua; antirretorno (sugerido); oído de garrafa; válvula on-off (solenoide) |
| Reservorio y circuito | Reservorio metálico (termo inoxidable) con tapón y conectores; válvula de alivio del reservorio; válvula inspiratoria on-off; válvula piloto proporcional (PWM); válvula espiratoria tipo hongo; circuito de una rama; pieza en Y; alivio del circuito (si se usa) |
| Potencia y alimentación | Drivers de válvulas; fuente; alimentación de respaldo; detección de red presente |
| Varios | Mangueras y conectores compatibles con O2 |
