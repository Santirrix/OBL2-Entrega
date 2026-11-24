# Protocolo Uno ↔ RPi (fase 6): propuesta para discutir

De Mateo (procesamiento) para Agustina (firmware). Nada de esto está implementado todavía de ningún lado: es para cerrarlo juntos.

## Lo que ya está fijo

- **Enlace:** D8 (RX) / D9 (TX) del Uno ↔ GPIO14/15 de la RPi, con el conversor BSS138 del esquema.
- **Trama:** el mismo formato que con el banco: `$TIPO,campo1,...*CC\n`, checksum XOR, 64 caracteres como máximo, y campo vacío = «no disponible».

## Propuesta

**Capa física:** AltSoftSerial (lo pide el PDF de Santiago) a **38400 baudios 8N1**. Se necesita ~1000 B/s y 38400 da ~3800 B/s.

**Control → RPi:** las mismas tramas que van al banco, **H, P, T, R, L y E**. Sin las A, que son para el banco.

**RPi → control:** tramas nuevas, con letras que el banco no usa:

| Trama | Campos | Para qué | Respuesta del control |
|---|---|---|---|
| `V` | ninguno | Latido, cada 1 s | Ninguna. Si pasan **3 s sin V**: alarma COM_FALLA, que se resuelve cuando vuelve |
| `Q` | ninguno | "Mandame el estado": la RPi arrancó o se reconectó | Reenvía **H y P** |
| `C` | `vt_ml,fr_x10,ie_x10,peep_x10,plim_x10,fio2_pct` (como P, sin tick) | Pedido de cambio de parámetros | Si lo acepta: **P** con los valores aplicados. Si no: **E** `OTRO` con texto `RECHAZO <campo>` y P sin cambios |
| `Z` | `codigo` | El operador silencia una alarma | **L** de esa alarma con estado 2 (silenciada) |
| `F` | ninguno | FIN_VENTILACION confirmado y log cerrado: la RPi está lista para el corte | Suelta la retención (D13) |

**Apagado suave:** cuando abren el interruptor con ventilación en curso, el control manda **E** `OTRO` con texto `APAGADO`. La RPi lo muestra como alarma, pide confirmación al operador, cierra el log, manda `F` y apaga Linux. Si `F` no llega, el control corta a los ~30 s, como dice el PDF.

## Para decidir juntos

1. ¿Te sirven las letras V, Q, C, Z y F, o preferís otras?
2. ¿3 s sin latido para COM_FALLA, o otro tiempo?
3. ¿El rechazo va en una E, o preferís una trama propia?
4. ¿Silenciar lo decide el control (como acá) o la RPi?
5. ¿Para cuándo calculás tener AltSoftSerial y la recepción en D8?
