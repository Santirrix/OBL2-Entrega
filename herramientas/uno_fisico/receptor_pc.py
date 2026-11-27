"""Receptor UART3 del Uno: registra todo el RX y responde solo con B (heartbeat)."""
import argparse
from collections import Counter, deque
from datetime import datetime, timezone
import json
from pathlib import Path
import threading
import time

from uart3 import ALARMAS, Decodificador, armar


class Receptor:
    def __init__(self, serie, salida, pausas=(), reloj=time.monotonic):
        self.serie = serie
        self.salida = Path(salida)
        self.salida.mkdir(parents=True, exist_ok=False)
        self.reloj = reloj
        self.inicio = reloj()
        self.pausas = list(pausas)
        self.origen_pausa = None
        self.decoder = Decodificador()
        self.contadores = Counter()
        self.ids = deque(maxlen=256)
        self.ultimo_id = None
        self.ultimo_s = None
        self.ultimo_t = None
        self.ultimos_s = deque(maxlen=32)
        self.ultimas_alarmas = {}
        self.lock = threading.Lock()
        self.parar = threading.Event()
        self.error = None
        self.hilo = None
        self.archivos = [open(self.salida / n, modo) for n, modo in
                         (("rx.bin", "wb"), ("tx.bin", "wb"), ("tramas.jsonl", "w"))]
        self.rx, self.tx, self.log = self.archivos
        self._registro("inicio", puerto=getattr(serie, "port", None),
                       baudios=19200, utc=datetime.now(timezone.utc).isoformat(),
                       pausas_hb=pausas)

    def _registro(self, accion, **campos):
        self.log.write(json.dumps(dict(t_pc_s=round(self.reloj() - self.inicio, 6),
                                       accion=accion, **campos), ensure_ascii=True) + "\n")

    def _pausado(self, ahora):
        if self.origen_pausa is None:
            return False
        t = ahora - self.origen_pausa
        return any(desde <= t < desde + duracion for desde, duracion in self.pausas)

    def procesar(self, datos):
        # Guardar bytes originales, incluso ruido y CRC inválidos.
        self.rx.write(datos)
        for trama in self.decoder.recibir(datos):
            ahora = self.reloj()
            c = trama.campos
            self._registro("rx", tipo=trama.tipo, campos=c)
            with self.lock:
                self.contadores[trama.tipo] += 1
                if trama.tipo == "S":
                    ident = c["id"]
                    # Un retroceso de secuencia indica nueva época del MCU.
                    # El rollover uint32 sigue contando como avance.
                    if self.ultimo_id is not None and ident != self.ultimo_id:
                        delta = (ident - self.ultimo_id) & 0xffffffff
                        if delta >= 0x80000000:
                            self.ids.clear()
                            self.contadores["cambios_epoca"] += 1
                            self._registro("nueva_epoca", id_anterior=self.ultimo_id, id=ident)
                    self.ultimo_id = ident
                    self.ultimo_s = (ahora, dict(c))
                    self.ultimos_s.append((ahora, dict(c)))
                    self.ultimas_alarmas = {a: bool(c["alarmas"] & (1 << i))
                                           for i, a in enumerate(ALARMAS)}
                    if self.origen_pausa is None:
                        self.origen_pausa = ahora
                    if ident in self.ids:
                        self.contadores["S_duplicadas"] += 1
                    else:
                        self.ids.append(ident)
                        if self._pausado(ahora):
                            self.contadores["B_omitidas_ensayo"] += 1
                            self._registro("heartbeat_omitido", id=ident)
                        else:
                            raw = armar("B", ident, trama.crc)
                            self._registro("tx_intento", tipo="B", hex=raw.hex())
                            escritos = self.serie.write(raw)
                            self.tx.write(raw[:escritos])
                            if escritos != len(raw):
                                raise IOError("Escritura parcial del heartbeat")
                            self.contadores["B"] += 1
                            self._registro("tx", tipo="B", id=ident, eco_crc=trama.crc,
                                           hex=raw.hex())
                elif trama.tipo == "T":
                    self.ultimo_t = ahora
                elif trama.tipo == "L":
                    self.ultimas_alarmas[c["codigo"]] = bool(c["estado"])
        # Flush por bloque de lectura, sin imprimir cada T en la consola.
        for archivo in self.archivos:
            archivo.flush()

    def paso(self):
        datos = self.serie.read(min(max(self.serie.in_waiting, 1), 4096))
        if datos:
            self.procesar(datos)

    def estado(self):
        with self.lock:
            return dict(contadores=dict(self.contadores),
                        ultimo_s=self.ultimo_s, ultimos_s=list(self.ultimos_s),
                        alarmas=dict(self.ultimas_alarmas),
                        edad_s=None if self.ultimo_s is None else self.reloj()-self.ultimo_s[0],
                        edad_t=None if self.ultimo_t is None else self.reloj()-self.ultimo_t,
                        invalidas=self.decoder.invalidas, ruido_bytes=self.decoder.ruido,
                        parcial_bytes=len(self.decoder.buffer), error=self.error)

    def iniciar_hilo(self):
        def trabajo():
            try:
                while not self.parar.is_set():
                    self.paso()
            except Exception as exc:
                self.error = str(exc)
                self.parar.set()
        self.hilo = threading.Thread(target=trabajo, name="UART3", daemon=True)
        self.hilo.start()

    def cerrar(self):
        self.parar.set()
        if self.hilo:
            self.hilo.join(timeout=2)
            if self.hilo.is_alive():
                raise RuntimeError("La lectura UART no se detuvo; conservar evidencia")
        estado = self.estado()
        operativo = (estado["contadores"].get("B", 0) >= 3 and
                     not estado["error"] and not estado["invalidas"])
        r = dict(recepcion_operativa=operativo,
                 estado="RECEPCION OPERATIVA" if operativo else "INCOMPLETA/FALLIDA",
                 captura_hasta_limite_de_trama=estado["parcial_bytes"] == 0,
                 alcance="CRC y heartbeat emitido; no certifica plazos ni recepción de B en MCU",
                 **estado)
        (self.salida / "resumen_receptor.json").write_text(
            json.dumps(r, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        (self.salida / "LEER_RESULTADO.txt").write_text(
            f"{r['estado']}\nS={estado['contadores'].get('S',0)}; "
            f"B={estado['contadores'].get('B',0)}; T={estado['contadores'].get('T',0)}; "
            f"CRC/marcos invalidos={estado['invalidas']}; ruido={estado['ruido_bytes']} bytes.\n"
            "Revisar también COM_FALLA/estado equipo, rx.bin y el informe del banco.\n"
            "Los tiempos son del PC; este resultado no aprueba el enlace completo ni el banco.\n",
            encoding="utf-8")
        for archivo in self.archivos:
            archivo.close()
        return r


def abrir_uart(puerto):
    if "://" in puerto:
        raise ValueError("Indicar COM físico o /dev/tty..., no una URL de Wokwi")
    import serial
    ser = serial.Serial(port=None, baudrate=19200, timeout=.02, write_timeout=.3)
    ser.dtr = False
    ser.rts = False
    ser.port = puerto
    ser.open()
    return ser


def pausa_arg(texto):
    try:
        desde, duracion = map(float, texto.split(":"))
        if desde < 0 or duracion <= 0:
            raise ValueError()
        return desde, duracion
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Usar segundos_desde_primera_S:duracion, ej. 10:4") from exc


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--puerto", required=True)
    p.add_argument("--salida", required=True, type=Path)
    p.add_argument("--duracion", type=float, default=0, help="0: terminar con Ctrl+C")
    p.add_argument("--pausa-hb", action="append", type=pausa_arg, default=[])
    a = p.parse_args()
    if a.duracion < 0:
        p.error("Duracion debe ser >=0")
    if a.salida.exists():
        p.error("Elegir una carpeta nueva para conservar las evidencias")
    r = None
    ser = None
    resultado = None
    try:
        ser = abrir_uart(a.puerto)
        r = Receptor(ser, a.salida, a.pausa_hb)
        print("UART3: solo heartbeat B; Ctrl+C guarda y cierra. No abre el COM USB del banco.", flush=True)
        proximo = time.monotonic() + 5
        while not a.duracion or time.monotonic()-r.inicio < a.duracion:
            r.paso()
            if time.monotonic() >= proximo:
                s = r.estado()
                print("S/B/T", *(s["contadores"].get(x, 0) for x in ("S", "B", "T")),
                      "invalidas", s["invalidas"], "edad S/T", s["edad_s"], s["edad_t"], flush=True)
                proximo = time.monotonic() + 5
    except KeyboardInterrupt:
        print("Cerrando receptor y guardando evidencia...", flush=True)
    except Exception as exc:
        if r:
            r.error = str(exc)
        print("INCOMPLETA:", exc, flush=True)
    finally:
        if r:
            resultado = r.cerrar()
        if ser:
            ser.close()
    if resultado:
        print(resultado["estado"], "->", a.salida, flush=True)
    return 0 if resultado and resultado["recepcion_operativa"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
