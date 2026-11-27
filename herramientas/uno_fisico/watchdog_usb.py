"""Watchdog de 0.12.4 por USB: sin receptor UART ni cambios en las protecciones."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

from preparar_uno import CASOS, PARAMETROS
from watchdog_fisico import Usb, VERSION, comprobar_perfil, muestra_cero, protocolo_usb

PENDIENTES = [
    "Sonido real y nivel eléctrico de D7: observación del operador",
    "Aislar el buzzer de COM_FALLA sin receptor de heartbeat",
    "Bit watchdog de estado UART y enlace eléctrico RX/TX D8/D9",
    "Recepción UART simultánea, heartbeat y recuperación del enlace",
    "Plazos oficiales y control: ejecutar después el banco original",
]


def ensayar_usb(usb, armar, muestra, espera_reinicio=12,
                reloj=time.monotonic, dormir=time.sleep):
    def sesion(boot=False):
        inicial = not any(r["tipo"] == "H" for r in usb.tramas)
        _, h = usb.esperar(lambda t, c: t == "H", espera_reinicio if boot else 12,
                           "H tras bloqueo" if boot else "presentación H",
                           ruido_boot=boot or inicial, rechazar_a=True)
        if h["fw"] != VERSION or h["proto"] != 1:
            raise ValueError("HEX/protocolo incorrecto: "+str(h))
        indice_h = len(usb.tramas)-1
        usb.escribir(armar("K", 1, 10, 60))
        _, p = usb.esperar(lambda t, c: t in ("P", "H"), 2, "K enviada; esperando P")
        if [p.get(n) for n in PARAMETROS] != list(CASOS["sano"]):
            raise ValueError("P no coincide con sano o hubo otro reinicio durante K")
        return indice_h

    def medir(tick, exigir_buzzer=None):
        inicio = reloj()
        usb.escribir(armar("S", tick, *muestra))
        tipo, a = usb.esperar(lambda t, c: t in ("A", "H"), 1, "S"+str(tick)+" esperando A")
        if tipo != "A" or a["tick"] != tick:
            raise ValueError("Tick/reinicio inesperado: "+str(a))
        if exigir_buzzer is not None and a["buzzer"] != exigir_buzzer:
            raise ValueError("Buzzer de A no persistente tras watchdog: "+str(a))
        if reloj()-inicio < .01:
            dormir(.01-(reloj()-inicio))
        return a["buzzer"]

    sesion()
    # COM_FALLA es esperable: no esperar heartbeat, no simularlo por USB y no
    # desactivar su protección. El buzzer previo puede ser 0 o 1.
    antes = [medir(tick) for tick in range(51)]
    eventos_previos = [r["campos"] for r in usb.tramas if r["tipo"] == "E"]
    if any(e["codigo"] == "WATCHDOG" for e in eventos_previos):
        raise ValueError("WATCHDOG ya estaba presente antes del bloqueo; iniciar con encendido limpio")
    if sum(e["codigo"] == "REINICIO" for e in eventos_previos) != 1:
        raise ValueError("Falta REINICIO inicial único; no se confirmó un arranque limpio")

    a50 = reloj()
    print("A50 confirmada; esperando reinicio automático sin reabrir el COM...", flush=True)
    indice_h_reinicio = sesion(boot=True)
    demora = reloj()-a50
    for tick in range(10):
        medir(tick, 1)
    fin_primera_post = len(usb.tramas)
    # La causa debe aparecer EN EL ARRANQUE POSTERIOR al bloqueo, no ser un
    # WATCHDOG viejo ni una simple H producida por X o un reset normal.
    wd_post = [r for r in usb.tramas[indice_h_reinicio+1:fin_primera_post]
               if r["tipo"] == "E" and r["campos"]["codigo"] == "WATCHDOG"]
    if len(wd_post) != 1:
        raise ValueError("Falta evento WATCHDOG único después del bloqueo: "+str(len(wd_post)))
    usb.escribir(armar("X", 9, "FIN"))
    sesion()
    for tick in range(10):
        medir(tick, 1)
    usb.escribir(armar("X", 9, "FIN"))
    usb.esperar(lambda t, c: t == "H", 2, "cierre final", rechazar_a=True)

    cuentas = Counter(r["tipo"] for r in usb.tramas)
    if cuentas["A"] != 71 or cuentas["P"] != 3 or cuentas["H"] != 4:
        raise ValueError("Número de A/P/H inesperado: "+str(cuentas))
    eventos = [r["campos"] for r in usb.tramas if r["tipo"] == "E"]
    if sum(e["codigo"] == "WATCHDOG" for e in eventos) != 1:
        raise ValueError("Evento WATCHDOG ausente o duplicado")
    if sum(e["codigo"] == "REINICIO" for e in eventos) != 1:
        raise ValueError("Reinicio normal adicional; no corresponde al ensayo esperado")
    com = [r for r in usb.tramas if r["tipo"] == "L" and r["campos"]["codigo"] == "COM_FALLA"]
    return dict(ok_usb=True, alcance="Watchdog USB sin receptor UART; aceptación parcial",
                firmware=VERSION, apertura_usb=1, reinicio_automatico=True,
                eventos_watchdog=1, muestras_antes=51,
                buzzer_antes=dict(Counter(str(v) for v in antes)),
                muestras_buzzer1_despues=20, sesiones_buzzer_persistente=2,
                com_falla_esperable=True, com_falla_observada=com,
                causalidad_exclusiva_buzzer_watchdog="NO EVALUADA: COM_FALLA puede activar el buzzer",
                watchdog_uart_persistente=None,
                demora_pc_a50_hasta_p_post_reinicio_s=round(demora, 4),
                nota_tiempo="Incluye USB, bootloader y K/P; no mide tiempo exacto del watchdog MCU",
                ruido_boot=usb.ruido, pendientes=list(PENDIENTES), errores=[])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--puerto", required=True, help="Único COM: USB del Uno")
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--espera-reinicio", type=float, default=12)
    a = p.parse_args(argv)
    if "://" in a.puerto:
        p.error("Indicar COM físico o /dev/tty..., no una URL de Wokwi")
    if a.espera_reinicio <= 0:
        p.error("La espera de reinicio debe ser positiva")
    if a.salida.exists():
        p.error("Elegir una carpeta nueva para conservar evidencias")
    a.salida.mkdir(parents=True)
    resultado = dict(ok_usb=False, firmware=VERSION, alcance="Watchdog USB sin receptor UART",
                     pendientes=list(PENDIENTES), errores=[])
    usb = ser = None
    try:
        fw = comprobar_perfil(a.repo)
        muestra = muestra_cero(fw)
        proto = protocolo_usb(a.repo)
        resultado["configuracion_sha256"] = {
            n: hashlib.sha256((fw/n).read_bytes()).hexdigest()
            for n in ("configuracion.h", "configuracion.cpp", "calibracion_sensores.h", "calibracion_o2_adc.h")}
        # Guardar la configuración del ensayo; no modificar firmware ni constantes.
        for n in ("configuracion.h", "configuracion.cpp"):
            (a.salida/n).write_bytes((fw/n).read_bytes())
        import serial
        # Única apertura. El DTR de apertura puede producir el reset inicial.
        # Tras A50 no se reabre el puerto ni se cambia DTR/RTS.
        ser = serial.Serial(a.puerto, baudrate=250000, timeout=.01, write_timeout=.3)
        usb = Usb(ser, a.salida/"usb", proto.parsear)
        resultado.update(ensayar_usb(usb, proto.armar, muestra, a.espera_reinicio))
    except KeyboardInterrupt:
        resultado["errores"].append("Interrumpido por el operador; ensayo incompleto")
    except Exception as exc:
        resultado["errores"].append(str(exc))
    finally:
        for recurso in (usb, ser):
            if recurso:
                try:
                    recurso.cerrar() if recurso is usb else recurso.close()
                except Exception as exc:
                    resultado["ok_usb"] = False
                    resultado["errores"].append("Error al cerrar: "+str(exc))
        estado = "APROBADO USB (PARCIAL)" if resultado["ok_usb"] else "INCOMPLETA/FALLIDA"
        (a.salida/"verificacion_watchdog_usb.json").write_text(
            json.dumps(resultado, indent=2)+"\n", encoding="utf-8")
        (a.salida/"LEER_RESULTADO.txt").write_text(
            estado+"\n"+json.dumps(resultado, indent=2)+"\n"
            "COM_FALLA es esperable sin receptor. No se desactivó ninguna protección.\n"
            "Observar el sonido de D7; el campo A no demuestra sonido ni causa exclusiva.\n"
            "Retirar el bloqueo: preparar perfil banco, COMPILAR y CARGAR nuevamente.\n",
            encoding="utf-8")
        print(estado, "->", a.salida, flush=True)
        if resultado["errores"]:
            print("Errores:", resultado["errores"], flush=True)
    return 0 if resultado["ok_usb"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
