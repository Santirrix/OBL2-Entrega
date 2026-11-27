"""Banco con transporte Windows ajustado; mismos modelos, control y tick de10ms."""
import argparse
import csv
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

from pc_tiempos_base import Traza, clases_observadas, validar_perfil, CASOS, PARAMETROS
from pc_usb_runtime import TransporteUSB, RegistroAsync, PrioridadProceso


def verificar_fuentes(repo):
    base = repo/"banco_pruebas_estudiantes/banco_pruebas"
    referencia = json.loads(Path(__file__).with_name("pc_banco_fuentes.json").read_text(encoding="utf-8"))
    errores = []
    for n, esperado in referencia.items():
        f = base/n
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != esperado:
            errores.append(n)
    if errores:
        raise ValueError("Banco distinto de la referencia probada: "+", ".join(errores))
    return {str(base/n): h for n, h in referencia.items()}


def construir_clases(BasePrueba, parsear, registro, salida, escenario, puertos, pruebas,
                      serial_factory=None, espera_factory=None, dormir=None):
    class TransporteLocal(TransporteUSB):
        def __init__(self, puerto, baudios=250000):
            kw = dict(parsear=parsear, registro=registro, salida=salida)
            for n, v in (("serial_factory", serial_factory), ("espera_factory", espera_factory), ("dormir", dormir)):
                if v is not None:
                    kw[n] = v
            super().__init__(puerto, baudios, **kw)
            puertos.append(self)

        def escribir(self, datos):
            if datos.startswith(b"$S,") and (not pruebas or not pruebas[0].res.parametros):
                raise ValueError("No se recibió P: no iniciar S con parámetros desconocidos")
            return super().escribir(datos)

    class PruebaLocal(BasePrueba):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            self.log = registro.envolver(self.log)
            self.csv_archivo = registro.envolver(self.csv_archivo)
            self.csv = csv.writer(self.csv_archivo)
            self._h_verificada = False
            pruebas.append(self)

        def _leer_hasta(self, limite, parar_si=None):
            previo = self.tr.limite_lectura
            self.tr.limite_lectura = limite
            try:
                return super()._leer_hasta(limite, parar_si)
            finally:
                self.tr.limite_lectura = previo

        def _procesar(self, linea):
            n = len(self.res.parametros)
            super()._procesar(linea)
            if self.presentacion and not self._h_verificada:
                if self.presentacion["fw"] != "0.12.4-vol" or self.presentacion["proto"] != 1:
                    raise ValueError("El Uno no presentó 0.12.4-vol / USB1")
                if self.presentacion["grupo"] != self.res.equipo.grupo:
                    raise ValueError("El grupo del Uno difiere de equipo.json")
                self._h_verificada = True
            if len(self.res.parametros) != n:
                p = self.res.parametros[-1][1]
                if [p[k] for k in PARAMETROS] != list(CASOS[escenario]):
                    raise ValueError("La P del Uno no coincide con "+escenario+"; revisar el sketch cargado")

        def ejecutar(self):
            previo = gc.isenabled()
            gc.disable()
            try:
                return super().ejecutar()
            finally:
                if previo:
                    gc.enable()
    return PruebaLocal, TransporteLocal


def evaluar(resultado, resumen, filas, puertos, ciclos, duracion, escenario):
    incidencias, observaciones = [], []
    if resultado is None:
        return dict(incidencias=["No hay resultado del banco"], observaciones=[], limpio=False)
    if resultado.motivo_fin != "FIN" or len(resultado.ticks) != duracion*100:
        incidencias.append("Corrida incompleta")
    if not resumen.get("conteos_coinciden"):
        incidencias.append("No coinciden trazas y contadores del banco")
    if resultado.tramas_invalidas or resultado.reinicios:
        incidencias.append("Tramas inválidas o reinicio inesperado durante la sesión")
    porcentaje = 100*resultado.plazos_vencidos/max(1,len(resultado.ticks))
    if porcentaje>5:
        incidencias.append("Plazos vencidos superan5%")
    if duracion<=30 and resultado.plazos_vencidos:
        incidencias.append("Objetivo de esta verificación corta: cero órdenes retenidas")
    llegada_tardia = []
    sin_marca = []
    llegadas = puertos[0].a_llegadas if puertos else {}
    for f in filas:
        k = f["tick"]
        if not f["recibida_segun_banco"]:
            continue
        marca = llegadas.get(k)
        if marca is None:
            sin_marca.append(k)
            continue
        # Las dos marcas son del mismo perf_counter PC. No aceptar como puntual
        # una A cuya lectura completa terminó después del límite original.
        limite = puertos[0]._traza.esperas[k][0]
        if marca["pc"]>limite:
            llegada_tardia.append(dict(tick=k,demora_ms=1000*(marca["pc"]-limite)))
    if llegada_tardia or sin_marca:
        incidencias.append("A aplicada sin constancia de recepción completa dentro del plazo")
    for tr in puertos:
        if tr.fallos_cierre or tr.buzon.error or tr.duplicadas:
            incidencias.append("Error RX/cierre o A duplicada")
    eventos = [c for _, t, c in resultado.tramas if t=="E"]
    if any(c["codigo"] in ("TRAMA_INVALIDA", "SENSOR_FALLA", "WATCHDOG") for c in eventos):
        incidencias.append("El firmware informó rechazo de entrada/fallo sensor/watchdog")
    activas = [c for _, t, c in resultado.tramas if t=="L" and c["estado"]==1 and c["codigo"]!="COM_FALLA"]
    for a in activas:
        if escenario=="sano" and a["codigo"]=="PAW_BAJA" and a["tick"]<1500:
            observaciones.append("PAW_BAJA de arranque sigue por justificar (O01): "+str(a))
        else:
            incidencias.append("Alarma sin falla programada: "+str(a))
    pico = max((m["paw"] for m in resultado.ticks),default=0)
    limite = CASOS[escenario][4]/10
    if pico>limite:
        incidencias.append("Presión pico real supera Plim")
    evaluados = [c for c in ciclos if int(c["n"])>5]
    vt_malos = [dict(ciclo=int(c["n"]),vt_ml=float(c["vt_real_ml"]),
                    error_ml=float(c["vt_real_ml"])-float(c["vt_ajustado"]))
                for c in evaluados if abs(float(c["vt_real_ml"])-float(c["vt_ajustado"]))>10]
    if vt_malos:
        incidencias.append("VT fuera de +/-10mL después de cinco ciclos")
    if duracion>=300 and not evaluados:
        incidencias.append("Faltan ciclos evaluables")
    hz = sum(t=="T" for _, t, _ in resultado.tramas)/max(.01,len(resultado.ticks)*.01)
    if hz<24:
        incidencias.append("Telemetría menor a24Hz")
    if duracion<=30:
        observaciones.append("Ensayo corto de transporte; no cierra las pruebas de300s ni las alarmas pendientes")
    return dict(limpio=not incidencias, incidencias=incidencias, observaciones=observaciones,
                porcentaje_vencidos=porcentaje, pico_real_max_cmh2o=pico, plim_cmh2o=limite,
                ciclos_evaluados=len(evaluados), vt_fuera_tolerancia=vt_malos, telemetria_hz=hz,
                a_aplicadas_con_llegada_pc_tardia=llegada_tardia, a_aplicadas_sin_marca_rx=sin_marca,
                alarmas_no_com=activas, eventos=eventos)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--puerto", required=True)
    p.add_argument("--escenario", choices=CASOS, default="epoc")
    p.add_argument("--duracion", type=int, default=30)
    p.add_argument("--semilla", type=int, default=3)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args(argv)
    if sys.platform!="win32":
        p.error("Este ajuste usa esperas nativas de Windows")
    if not 5<=a.duracion<=300:
        p.error("Duración admitida:5..300 segundos")
    if "://" in a.puerto:
        p.error("Usar un COM físico")
    if a.salida.exists():
        p.error("Elegir una carpeta nueva para conservar todos los intentos")
    a.salida.mkdir(parents=True)
    repo = a.repo.resolve()
    registro = None
    puertos, pruebas = [], []
    traza = Traza()
    fuentes = {}
    errores = []
    codigo_banco = None
    gc_previo = gc.isenabled()
    prioridad_meta = {}
    prioridad_obj = None
    try:
        validar_perfil(repo,a.escenario)
        fuentes = verificar_fuentes(repo)
        contexto = [repo/"equipo.json"]
        contexto.extend(f for f in (repo/"firmware/firmware_base").iterdir()
                        if f.suffix in (".h", ".cpp", ".ino", ".inc"))
        for f in contexto:
            fuentes[str(f)] = hashlib.sha256(f.read_bytes()).hexdigest()
        banco_dir = repo/"banco_pruebas_estudiantes/banco_pruebas"
        sys.path.insert(0,str(banco_dir))
        spec = importlib.util.spec_from_file_location("banco_pc_usb_r1",banco_dir/"banco.py")
        banco = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(banco)
        from banco_lib.protocolo import parsear, armar
        registro = RegistroAsync()
        Prueba, Transporte = construir_clases(banco.Prueba,parsear,registro,a.salida,a.escenario,puertos,pruebas)
        banco.Prueba, banco.TransporteSerie = clases_observadas(Prueba,Transporte,traza)
        print("PC AJUSTADO r1: arranque limpio, RX dedicado y tick10ms original; sin modo rápido.",flush=True)
        prioridad_obj = PrioridadProceso()
        with prioridad_obj as prioridad:
            prioridad_meta = dict(previa=prioridad.anterior,durante=0x8000,restaurada=False)
            codigo_banco = banco.main(["--puerto",a.puerto,"--equipo",str(repo/"equipo.json"),
                "--escenario",a.escenario,"--modo","prueba","--sensores","prueba02",
                "--semilla",str(a.semilla),"--duracion",str(a.duracion),
                "--sin-procesamiento","--salida",str(a.salida)])
        prioridad_meta["restaurada"] = True
    except (Exception, SystemExit, KeyboardInterrupt) as exc:
        errores.append(str(exc) or type(exc).__name__)
        if pruebas and getattr(pruebas[0],"en_curso",False):
            try:
                pruebas[0].tr.escribir(armar("X",pruebas[0].k,"ABORTO"))
            except Exception as cierre:
                errores.append("X al abortar: "+str(cierre))
    finally:
        if prioridad_obj is not None and hasattr(prioridad_obj,"anterior"):
            prioridad_meta = dict(previa=prioridad_obj.anterior,durante=0x8000,
                                 restaurada=prioridad_obj.restaurada)
        for tr in puertos:
            tr.cerrar()
        if registro:
            try:
                registro.close()
            except Exception as exc:
                errores.append(str(exc))
        for n,digest in fuentes.items():
            try:
                if hashlib.sha256(Path(n).read_bytes()).hexdigest()!=digest:
                    errores.append("Fuente modificada durante ensayo: "+n)
            except OSError as exc:
                errores.append(str(exc))
        if gc.isenabled()!=gc_previo:
            errores.append("No se restauró GC al estado inicial")
        resumen, filas = traza.resumir()
        for tr in puertos:
            tr._traza = traza
        ciclos = []
        if pruebas and pruebas[0].ruta_ciclos.is_file():
            with pruebas[0].ruta_ciclos.open(encoding="utf-8-sig",newline="") as f:
                ciclos = list(csv.DictReader(f))
        evaluacion = evaluar(traza.resultado,resumen,filas,puertos,ciclos,a.duracion,a.escenario)
        completo = codigo_banco==0 and not errores and resumen.get("conteos_coinciden",False)
        codigo = 1 if not completo else (0 if evaluacion["limpio"] else 2)
        estado = ("VERIFICACION CORTA LIMPIA" if a.duracion<=30 else "BLOQUE EVALUADO CUMPLE") if codigo==0 else (
                  "CON INCIDENCIAS; NO CERRAR" if codigo==2 else "INCOMPLETO/FALLIDO")
        resumen.update(estado=estado,codigo_ajuste=codigo,codigo_banco=codigo_banco,errores=errores,
            escenario=a.escenario,duracion_s=a.duracion,ajuste_pc="r1",periodo_ms=10,
            modo_rapido=False,fuentes_sha256=fuentes,prioridad=prioridad_meta,
            gc_restaurado=gc.isenabled()==gc_previo,arranque=[tr.arranque for tr in puertos],
            evaluacion=evaluacion,nota="Ensayo con transporte PC adaptado. No es el transporte de referencia sin cambios. Se conservan núcleo, modelos, protocolo y plazos; no cierra hardware/UART ni observaciones pendientes.")
        (a.salida/"verificacion_ajuste_pc.json").write_text(json.dumps(resumen,indent=2)+"\n",encoding="utf-8")
        with (a.salida/"ticks_pc.csv").open("w",encoding="utf-8",newline="") as f:
            w = csv.DictWriter(f,fieldnames=list(filas[0]) if filas else ["tick"])
            w.writeheader();w.writerows(filas)
        with (a.salida/"a_llegadas_pc.jsonl").open("w",encoding="utf-8") as f:
            for tr in puertos:
                for k,v in sorted(tr.a_llegadas.items()):
                    f.write(json.dumps(dict(tick=k,**v))+"\n")
        with (a.salida/"lecturas_pc.csv").open("w",encoding="utf-8",newline="") as f:
            w = csv.writer(f)
            w.writerow(["inicio_perf_s", "fin_perf_s", "espera_s", "bytes"])
            w.writerows(traza.lecturas)
        corto = dict(estado=estado,codigo=codigo,errores=errores,
            plazos_vencidos=resumen.get("banco",{}).get("plazos_vencidos"),
            a_atrasadas=resumen.get("banco",{}).get("a_atrasadas"),
            a_aplicadas_con_llegada_pc_tardia=len(evaluacion.get("a_aplicadas_con_llegada_pc_tardia",[])),
            invalidas=resumen.get("banco",{}).get("invalidas"),
            reinicios=resumen.get("banco",{}).get("reinicios"),
            pico_max_cmh2o=evaluacion.get("pico_real_max_cmh2o"),
            ciclos_evaluados=evaluacion.get("ciclos_evaluados"),
            vt_fuera=evaluacion.get("vt_fuera_tolerancia"),
            incidencias=evaluacion["incidencias"],observaciones=evaluacion["observaciones"])
        texto = json.dumps(corto,indent=2)+"\n"
        (a.salida/"LEER_RESULTADO.txt").write_text(texto,encoding="utf-8")
        print(texto,flush=True)
    return codigo


if __name__=="__main__":
    raise SystemExit(main())
