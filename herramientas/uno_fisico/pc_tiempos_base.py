"""Observa tiempos de PC ejecutando el banco original: no cambia su plazo de 10 ms."""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time

PARAMETROS = ("vt_ml", "fr_x10", "ie_x10", "peep_x10", "plim_x10", "fio2_pct")
CASOS = dict(sano=(400, 200, 20, 150, 350, 100), sdra=(300, 200, 20, 100, 350, 60),
             epoc=(400, 120, 30, 50, 350, 40))


def estadistica(valores):
    if not valores:
        return None
    v = sorted(valores)
    return dict(n=len(v), minimo=min(v), mediana=v[len(v)//2],
                p95=v[min(len(v)-1, int(.95*len(v)))], maximo=max(v))


class Traza:
    def __init__(self, reloj=time.perf_counter):
        self.reloj = reloj
        self.envios = {}
        self.esperas = {}
        self.respuestas = []
        self.lecturas = []
        self.resultado = None

    def resumir(self, periodo=.01):
        primeras = {}
        for a in self.respuestas:
            if not a["invalidas_nuevas"]:
                primeras.setdefault(a["tick"], a)
        filas = []
        for k, envio in sorted(self.envios.items()):
            espera = self.esperas.get(k)
            if espera is None:
                continue
            limite, entrada, salida, recibida = espera
            respuesta = primeras.get(k)
            filas.append(dict(
                tick=k, retraso_envio_ms=1000*(envio[0]-(limite-periodo)),
                escritura_ms=1000*(envio[1]-envio[0]),
                margen_tras_escribir_ms=1000*(limite-envio[1]),
                margen_al_esperar_ms=1000*(limite-entrada),
                espera_ms=1000*(salida-entrada), recibida_segun_banco=int(recibida),
                a_observada_pc=int(respuesta is not None),
                tick_pc_al_observar_a=None if respuesta is None else respuesta["k_pc"],
                a_hasta_procesar_ms=None if respuesta is None else 1000*(respuesta["pc"]-envio[0]),
                a_despues_marca_ms=None if respuesta is None else 1000*(respuesta["pc"]-limite),
                a_aceptada=None if respuesta is None else int(respuesta["aceptada"])))
        incumplidas = [r for r in filas if not r["recibida_segun_banco"]]
        disponibles = [r["a_hasta_procesar_ms"] for r in filas if r["a_hasta_procesar_ms"] is not None]
        sobrelecturas = [1000*(fin-inicio-espera) for inicio, fin, espera, n in self.lecturas]
        r = dict(ticks_con_traza=len(filas),
                 plazos_vencidos_observados=len(incumplidas),
                 s_solicitadas_con_plazo_ya_vencido=sum(f["retraso_envio_ms"]>=periodo*1000 for f in filas),
                 s_escritas_con_plazo_ya_vencido=sum(f["margen_tras_escribir_ms"]<=0 for f in filas),
                 esperas_iniciadas_sin_margen=sum(f["margen_al_esperar_ms"]<=0 for f in filas),
                 plazos_vencidos_sin_margen_al_esperar=sum(f["margen_al_esperar_ms"]<=0 for f in incumplidas),
                 a_aceptadas_observadas_mas_1ms_tras_marca=sum(
                     f["a_aceptada"] == 1 and f["a_despues_marca_ms"] > 1
                     for f in filas if f["a_despues_marca_ms"] is not None),
                 retraso_solicitud_envio_ms=estadistica([f["retraso_envio_ms"] for f in filas]),
                 duracion_escritura_api_ms=estadistica([f["escritura_ms"] for f in filas]),
                 margen_tras_escribir_ms=estadistica([f["margen_tras_escribir_ms"] for f in filas]),
                 s_hasta_procesar_a_pc_ms=estadistica(disponibles),
                 exceso_espera_lectura_pc_ms=estadistica(sobrelecturas),
                 llamadas_lectura_sobre_espera_mas_1ms=sum(x>1 for x in sobrelecturas),
                 nota="Reloj único perf_counter del PC. La solicitud write no es el instante del bit en el cable; procesar A tampoco es el instante de llegada al driver. No mide CPU del MCU.")
        if self.resultado is not None:
            b = self.resultado
            r["banco"] = dict(fin=b.motivo_fin, ticks=len(b.ticks), plazos_vencidos=b.plazos_vencidos,
                              a_atrasadas=b.a_atrasadas, invalidas=b.tramas_invalidas, reinicios=b.reinicios)
            r["conteos_coinciden"] = (len(filas) == len(b.ticks) and
                                       len(incumplidas) == b.plazos_vencidos)
        return r, filas


def clases_observadas(BasePrueba, BaseTransporte, traza):
    class TransporteObservado(BaseTransporte):
        def escribir(self, datos):
            if not datos.startswith(b"$S,"):
                return super().escribir(datos)
            tick = int(datos.split(b",", 2)[1])
            inicio = traza.reloj()
            try:
                return super().escribir(datos)
            finally:
                traza.envios[tick] = (inicio, traza.reloj())

        def leer(self, espera):
            inicio = traza.reloj()
            datos = super().leer(espera)
            fin = traza.reloj()
            traza.lecturas.append((inicio, fin, espera, len(datos)))
            return datos

    class PruebaObservada(BasePrueba):
        def _leer_hasta(self, limite, parar_si=None):
            medir = getattr(self, "en_curso", False) and parar_si is not None and self.k in traza.envios
            inicio = traza.reloj() if medir else None
            try:
                return super()._leer_hasta(limite, parar_si)
            finally:
                if medir:
                    traza.esperas[self.k] = (limite, inicio, traza.reloj(), self.a_tick == self.k)

        def _procesar(self, linea):
            inicio = traza.reloj()
            tick = None
            if linea.startswith("$A,"):
                try:
                    tick = int(linea.split(",", 2)[1])
                except ValueError:
                    pass
            previo = self.a_tick
            invalidas = self.res.tramas_invalidas
            r = super()._procesar(linea)
            if tick is not None:
                delta = self.res.tramas_invalidas-invalidas
                traza.respuestas.append(dict(tick=tick, k_pc=self.k, pc=inicio,
                    aceptada=not delta and tick == self.k and previo != tick and self.a_tick == tick,
                    invalidas_nuevas=delta, linea=linea))
            return r

        def ejecutar(self):
            resultado = super().ejecutar()
            traza.resultado = resultado
            return resultado
    return PruebaObservada, TransporteObservado


def validar_perfil(repo, escenario):
    fw = repo/"firmware/firmware_base"
    h = (fw/"configuracion.h").read_text(encoding="utf-8-sig")
    for n, v in dict(MODO_INGENIERIA=1, ENSAYO_WOKWI_TX_USB=0, ENSAYO_UART_SOFTWARE=1).items():
        if not re.search(r"^#define "+n+" "+str(v)+r"[ \t]*$", h, re.M):
            raise ValueError("Perfil físico incompatible: "+n)
    if 'VERSION_CLINICA "0.12.4-vol"' not in h or not re.search(r"ENSAYO_BLOQUEO_WATCHDOG\s*=\s*false;", h):
        raise ValueError("Requiere 0.12.4 normal, sin bloqueo watchdog")
    cpp = (fw/"configuracion.cpp").read_text(encoding="utf-8-sig")
    valores = [int(re.search(r"^int "+n+r"\s*=\s*(\d+)\s*;", cpp, re.M)[1]) for n in PARAMETROS]
    if valores != list(CASOS[escenario]):
        raise ValueError("Las consignas del archivo no coinciden con "+escenario+": "+str(valores))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--puerto", required=True)
    p.add_argument("--escenario", choices=CASOS, default="epoc")
    p.add_argument("--duracion", type=int, default=30)
    p.add_argument("--semilla", type=int, default=3)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args(argv)
    if not 5 <= a.duracion <= 60:
        p.error("Diagnóstico acotado a 5..60 segundos")
    if a.salida.exists():
        p.error("Usar una salida nueva; conservar cada intento")
    a.salida.mkdir(parents=True)
    repo = a.repo.resolve()
    banco_dir = repo/"banco_pruebas_estudiantes/banco_pruebas"
    traza = Traza()
    codigo = 1
    errores = []
    fuentes = {}
    resumen, filas = {}, []
    try:
        validar_perfil(repo, a.escenario)
        nombres = [banco_dir/"banco.py", banco_dir/"banco_lib/nucleo.py",
                   banco_dir/"banco_lib/transporte.py", banco_dir/"banco_lib/protocolo.py",
                   repo/"firmware/firmware_base/configuracion.h", repo/"firmware/firmware_base/configuracion.cpp"]
        fuentes = {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in nombres}
        import sys
        sys.path.insert(0, str(banco_dir))
        spec = importlib.util.spec_from_file_location("banco_observado_pc", banco_dir/"banco.py")
        banco = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(banco)
        originales = banco.Prueba, banco.TransporteSerie
        banco.Prueba, banco.TransporteSerie = clases_observadas(*originales, traza)
        print("DIAGNOSTICO PC: banco original instrumentado; plazos de 10 ms conservados. No es una aprobación clínica.", flush=True)
        try:
            codigo = banco.main(["--puerto", a.puerto, "--equipo", str(repo/"equipo.json"),
                "--escenario", a.escenario, "--modo", "prueba", "--sensores", "prueba02",
                "--semilla", str(a.semilla), "--duracion", str(a.duracion),
                "--sin-procesamiento", "--salida", str(a.salida)])
        finally:
            banco.Prueba, banco.TransporteSerie = originales
    except (Exception, SystemExit, KeyboardInterrupt) as exc:
        errores.append(str(exc) or type(exc).__name__)
    finally:
        resumen, filas = traza.resumir()
        for nombre, digest in fuentes.items():
            try:
                if hashlib.sha256(Path(nombre).read_bytes()).hexdigest() != digest:
                    errores.append("Archivo cambiado durante diagnóstico: "+nombre)
            except OSError as exc:
                errores.append("No se pudo revisar archivo al cerrar: "+str(exc))
        completo = (codigo == 0 and not errores and resumen.get("conteos_coinciden", False)
                    and resumen["banco"]["fin"] == "FIN" and len(filas) == a.duracion*100)
        if not completo and not errores:
            errores.append("No completó FIN y/o no coinciden todos los ticks y contadores del banco")
        resumen.update(diagnostico_completo=completo, errores=errores, codigo_banco=codigo,
                       escenario=a.escenario, duracion_s=a.duracion, fuentes_sha256=fuentes,
                       advertencia="Ejecución instrumentada, con overhead de observación; conservar separada de las corridas originales. No prueba tiempos locales del MCU ni llegada eléctrica de bytes.")
        (a.salida/"diagnostico_pc.json").write_text(json.dumps(resumen, indent=2)+"\n", encoding="utf-8")
        with (a.salida/"ticks_pc.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0]) if filas else ["tick"])
            w.writeheader(); w.writerows(filas)
        with (a.salida/"lecturas_pc.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f); w.writerow(["inicio_perf_s", "fin_perf_s", "espera_s", "bytes"])
            w.writerows(traza.lecturas)
        with (a.salida/"a_recibidas_pc.jsonl").open("w", encoding="utf-8") as f:
            for respuesta in traza.respuestas:
                f.write(json.dumps(respuesta)+"\n")
        estado = "DIAGNOSTICO COMPLETO" if completo else "DIAGNOSTICO INCOMPLETO"
        texto = (estado+"\nNo es una aprobación de presión, volumen ni UART.\n"
                 +json.dumps({k:resumen[k] for k in ("ticks_con_traza", "plazos_vencidos_observados",
                    "s_solicitadas_con_plazo_ya_vencido", "s_escritas_con_plazo_ya_vencido",
                    "plazos_vencidos_sin_margen_al_esperar", "s_hasta_procesar_a_pc_ms",
                    "llamadas_lectura_sobre_espera_mas_1ms", "errores")}, indent=2)+"\n")
        (a.salida/"LEER_DIAGNOSTICO.txt").write_text(texto, encoding="utf-8")
        print(texto, flush=True)
    return 0 if completo else 1


if __name__ == "__main__":
    raise SystemExit(main())
