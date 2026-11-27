"""Bloqueo en tick50 del Uno físico, con una sola apertura USB y receptor UART3."""
import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import re
import time

from preparar_uno import PARAMETROS, CASOS
from receptor_pc import Receptor, abrir_uart

VERSION = "0.12.4-vol"


def protocolo_usb(repo):
    ruta = Path(repo)/"banco_pruebas_estudiantes/banco_pruebas/banco_lib/protocolo.py"
    spec = importlib.util.spec_from_file_location("protocolo_usb_original", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Usb:
    def __init__(self, serie, salida, parsear, reloj=time.monotonic, dormir=time.sleep):
        self.serie, self.parsear = serie, parsear
        self.reloj, self.dormir = reloj, dormir
        self.inicio = reloj()
        self.buffer = bytearray()
        self.tramas, self.ruido = [], []
        salida = Path(salida)
        salida.mkdir(parents=True, exist_ok=False)
        self.rx = open(salida/"rx.bin", "wb")
        self.tx = open(salida/"tx.bin", "wb")
        self.log = open(salida/"tramas.jsonl", "w", encoding="utf-8")

    def escribir(self, raw):
        self.log.write(json.dumps(dict(accion="tx_intento", hex=raw.hex(),
                                       t_pc_s=self.reloj()-self.inicio))+"\n")
        self.log.flush()
        n = self.serie.write(raw)
        self.tx.write(raw[:n])
        self.tx.flush()
        if n != len(raw):
            raise IOError("Escritura USB parcial; no reenviar automáticamente")

    def esperar(self, condicion, plazo, fase, ruido_boot=False, rechazar_a=False):
        limite = self.reloj()+plazo
        while self.reloj() < limite:
            if b"\n" not in self.buffer:
                datos = self.serie.read(min(max(self.serie.in_waiting, 1), 4096))
                self.rx.write(datos)
                self.rx.flush()
                self.buffer.extend(datos)
                if len(self.buffer) > 4096:
                    raise ValueError("RX USB sin fin de línea o bloque excesivo; evidencia conservada")
                if not datos:
                    self.dormir(.001)
                if b"\n" not in self.buffer:
                    continue
            linea, _, resto = self.buffer.partition(b"\n")
            self.buffer = bytearray(resto)
            linea = bytes(linea).rstrip(b"\r")
            if not linea:
                continue
            prefix = b""
            # Solo se toleran <=8 bytes ANTES de una H válida en las dos ventanas
            # de arranque. No reparar XOR, tramas partidas ni ruido en marcha.
            if ruido_boot and not linea.startswith(b"$") and b"$H," in linea:
                prefijo, _, candidata = linea.partition(b"$H,")
                if len(prefijo) <= 8 and b"$" not in prefijo:
                    prefix, linea = prefijo, b"$H,"+candidata
            try:
                tipo, campos = self.parsear(linea.decode("ascii"))
            except Exception as exc:
                raise ValueError(f"USB inválida en {fase}: {linea.hex()} ({exc})") from exc
            if prefix:
                if tipo != "H":
                    raise ValueError("Ruido fuera de presentación H")
                self.ruido.append(dict(fase=fase, hex=prefix.hex()))
            fila = dict(t_pc_s=round(self.reloj()-self.inicio, 6), fase=fase,
                        tipo=tipo, campos=campos)
            self.tramas.append(fila)
            self.log.write(json.dumps(fila)+"\n")
            self.log.flush()
            if rechazar_a and tipo == "A":
                raise ValueError("A inesperada durante espera de reinicio/sesión")
            if tipo == "E" and campos["codigo"] in ("TRAMA_INVALIDA", "SENSOR_FALLA"):
                raise ValueError("Evento de error USB/sensores: "+str(campos))
            if condicion(tipo, campos):
                return tipo, campos
        raise TimeoutError("Sin respuesta esperada en "+fase+"; conservar RX/TX y revisar perfil/placa")

    def cerrar(self):
        for f in (self.rx, self.tx, self.log):
            f.close()


def comprobar_perfil(repo):
    fw = Path(repo)/"firmware/firmware_base"
    h = (fw/"configuracion.h").read_text(encoding="utf-8-sig")
    for nombre, valor in dict(MODO_INGENIERIA=1, ENSAYO_WOKWI_TX_USB=0,
                              ENSAYO_UART_SOFTWARE=1, ENSAYO_EQUIPO=0,
                              ENSAYO_TIEMPOS_MCU=0).items():
        if not re.search(r"^#define "+nombre+" "+str(valor)+r"[ \t]*$", h, re.M):
            raise ValueError("Preparar perfil watchdog físico: "+nombre)
    if not re.search(r"ENSAYO_BLOQUEO_WATCHDOG\s*=\s*true;", h):
        raise ValueError("Falta ENSAYO_BLOQUEO_WATCHDOG=true")
    if f'#define VERSION_CLINICA "{VERSION}"' not in h:
        raise ValueError("Se requiere firmware "+VERSION)
    cpp = (fw/"configuracion.cpp").read_text(encoding="utf-8-sig")
    valores = [int(re.search(r"^int "+n+r"\s*=\s*(\d+)\s*;", cpp, re.M)[1]) for n in PARAMETROS]
    if valores != list(CASOS["sano"]):
        raise ValueError("Watchdog requiere parámetros sano")
    return fw


def muestra_cero(fw):
    texto = (fw/"calibracion_sensores.h").read_text(encoding="utf-8-sig")
    ox = (fw/"calibracion_o2_adc.h").read_text(encoding="utf-8-sig")
    if '"prueba02"' not in texto or '"prueba02"' not in ox:
        raise ValueError("Se requieren constantes prueba02 activas")
    def constante(s, n):
        return float(re.search(r"\b"+n+r"\s*=\s*([-+\d.eE]+)f", s)[1])
    uv = round((20.95-constante(ox, "O2_ADC_OFFSET"))/constante(ox, "O2_ADC_GANANCIA")
               *5/1023/63.76*1e6)
    return (round(constante(texto, "DP_CERO_PA")*60),
            round(constante(texto, "PAW_CERO_MV")),
            round(constante(texto, "PRES_CERO_MV")), uv, 1)


def esperar_peer(peer, desde, watchdog, reloj=time.monotonic, dormir=time.sleep):
    limite = reloj()+7
    while reloj() < limite:
        e = peer.estado()
        if e["error"] or e["invalidas"]:
            raise ValueError("UART3 falló: "+str(e))
        recientes = [c for t, c in e["ultimos_s"] if t >= desde]
        if len({c["id"] for c in recientes}) >= 3:
            c = recientes[-1]
            if bool(c["equipo"] & 1) != watchdog:
                raise ValueError("Bit watchdog inesperado; iniciar con encendido limpio y HEX correcto")
            if not c["alarmas"] & (1 << 10) and not c["equipo"] & 0xfe and e["edad_s"] < .75:
                return c
        dormir(.01)
    raise TimeoutError("UART no confirmó estado reciente sin COM_FALLA; revisar D8/D9 y receptor")


def ensayar(usb, peer, armar_usb, muestra, espera_reinicio=12,
            reloj=time.monotonic, dormir=time.sleep):
    def sesion(boot=False):
        inicial = not any(r["tipo"] == "H" for r in usb.tramas)
        _, h = usb.esperar(lambda t, c: t == "H", espera_reinicio if boot else 12,
                           "H tras bloqueo" if boot else "presentación H",
                           ruido_boot=boot or inicial, rechazar_a=True)
        if h["fw"] != VERSION or h["proto"] != 1:
            raise ValueError("HEX/protocolo incorrecto: "+str(h))
        usb.escribir(armar_usb("K", 1, 10, 60))
        _, p = usb.esperar(lambda t, c: t in ("P", "H"), 2, "K enviada; esperando P")
        if [p.get(n) for n in PARAMETROS] != list(CASOS["sano"]):
            raise ValueError("P no coincide con sano o hubo reinicio durante K")

    def medir(tick, buzzer):
        inicio = reloj()
        usb.escribir(armar_usb("S", tick, *muestra))
        tipo, a = usb.esperar(lambda t, c: t in ("A", "H"), 1, "S"+str(tick)+" esperando A")
        if tipo != "A" or a["tick"] != tick or a["buzzer"] != buzzer:
            raise ValueError("Tick/buzzer/reinicio incorrecto: "+str(a))
        if reloj()-inicio < .01:
            dormir(.01-(reloj()-inicio))

    sesion()
    esperar_peer(peer, reloj(), False, reloj, dormir)
    for tick in range(51):
        medir(tick, 0)
    a50 = reloj()
    print("A50 confirmada; esperando reinicio automático sin reabrir el COM...", flush=True)
    sesion(boot=True)
    demora = reloj()-a50
    esperar_peer(peer, reloj(), True, reloj, dormir)
    for tick in range(10):
        medir(tick, 1)
    usb.escribir(armar_usb("X", 9, "FIN"))
    sesion()
    esperar_peer(peer, reloj(), True, reloj, dormir)
    for tick in range(10):
        medir(tick, 1)
    usb.escribir(armar_usb("X", 9, "FIN"))
    usb.esperar(lambda t, c: t == "H", 2, "cierre final", rechazar_a=True)
    eventos = [r["campos"] for r in usb.tramas if r["tipo"] == "E"]
    wd = [r for r in eventos if r["codigo"] == "WATCHDOG"]
    if len(wd) != 1:
        raise ValueError("Se requiere exactamente un evento WATCHDOG; observados "+str(len(wd)))
    if any(r["tipo"] == "L" and r["campos"]["codigo"] == "COM_FALLA" and
           r["campos"]["estado"] for r in usb.tramas):
        raise ValueError("COM_FALLA durante el ensayo; buzzer no aislado de la falla de enlace")
    cuentas = Counter(r["tipo"] for r in usb.tramas)
    if cuentas["A"] != 71 or cuentas["P"] != 3 or cuentas["H"] != 4:
        raise ValueError("Número de A/P inesperado: "+str(cuentas))
    return dict(ok_automatico=True, firmware=VERSION, apertura_usb=1,
                reinicio_automatico=True, watchdog_uart_persistente=True,
                eventos_watchdog=1, sesiones_buzzer_persistente=2,
                muestras_buzzer0=51, muestras_buzzer1=20,
                demora_pc_a50_hasta_p_post_reinicio_s=round(demora, 4),
                nota_tiempo="Incluye USB, arranque y K/P; no es tiempo exacto del watchdog MCU",
                ruido_boot=usb.ruido, sonido_fisico="PENDIENTE DE OBSERVACION DEL OPERADOR",
                plazos_banco="No evaluados por este ensayo", errores=[])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--puerto", required=True, help="COM USB del Uno")
    p.add_argument("--uart", required=True, help="COM del adaptador USB-UART en D8/D9")
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--espera-reinicio", type=float, default=12)
    a = p.parse_args()
    if a.puerto.casefold() == a.uart.casefold() or "://" in a.puerto:
        p.error("Usar dos COM físicos distintos: Uno USB y adaptador UART")
    if a.espera_reinicio <= 0:
        p.error("La espera de reinicio debe ser positiva")
    if a.salida.exists():
        p.error("Elegir una carpeta nueva; no sobrescribir intentos")
    usb = peer = ser = uart = None
    resultado = dict(ok_automatico=False, firmware=VERSION, errores=[])
    a.salida.mkdir(parents=True)
    try:
        fw = comprobar_perfil(a.repo)
        muestra = muestra_cero(fw)
        proto = protocolo_usb(a.repo)
        uart = abrir_uart(a.uart)
        peer = Receptor(uart, a.salida/"uart")
        peer.iniciar_hilo()
        import serial
        # Esta es la única apertura del USB del Uno. Puede causar el reset inicial
        # por DTR; tras A50 no se toca DTR/RTS ni se vuelve a abrir el puerto.
        ser = serial.Serial(a.puerto, baudrate=250000, timeout=.01, write_timeout=.3)
        usb = Usb(ser, a.salida/"usb", proto.parsear)
        resultado = ensayar(usb, peer, proto.armar, muestra, a.espera_reinicio)
    except KeyboardInterrupt:
        resultado["errores"].append("Interrumpido por el operador; ensayo incompleto")
    except Exception as exc:
        resultado["errores"].append(str(exc))
    finally:
        if peer:
            try:
                pr = peer.cerrar()
                resultado["receptor"] = pr
                if pr["error"] or pr["invalidas"]:
                    raise ValueError("Error/CRC UART en receptor")
            except Exception as exc:
                resultado["ok_automatico"] = False
                resultado["errores"].append(str(exc))
        if usb:
            usb.cerrar()
        for puerto in (ser, uart):
            if puerto:
                puerto.close()
        (a.salida/"verificacion_watchdog_fisico.json").write_text(
            json.dumps(resultado, indent=2)+"\n", encoding="utf-8")
        estado = "APROBADO AUTOMATICO" if resultado["ok_automatico"] else "INCOMPLETA/FALLIDA"
        (a.salida/"LEER_RESULTADO.txt").write_text(
            estado+"\n"+json.dumps(resultado, indent=2)+"\n"
            "Escuchar/comprobar D7: la prueba automática no mide sonido ni el nivel eléctrico del pin.\n"
            "Restaurar perfil banco, compilar y cargar antes de ejecutar el banco original.\n", encoding="utf-8")
        print(estado, "->", a.salida, flush=True)
        if resultado["errores"]:
            print("Errores:", resultado["errores"], flush=True)
    return 0 if resultado["ok_automatico"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
