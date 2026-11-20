"""Verifica flujo y O2 emitidos por 0.8 con las constantes del juego indicado."""
import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import re
from calibrar import leer_log
from ajustar_flujo import plan_jeringa

def registros_validados(ruta, juego, modo):
    leer_log(ruta, juego, modo)
    with ruta.open(encoding="utf-8-sig") as archivo:
        registros = [json.loads(l) for l in archivo]
    versiones = [r.get("fw") for r in registros if r.get("tipo") == "presentacion"]
    if versiones not in (["0.8-medicion"], ["0.9-medicion"]):
        raise ValueError(f"{ruta.name}: se esperaba modo de medicion, se recibió {versiones}.")
    etiquetas = [r.get("campos", {}).get("texto") for r in registros if r.get("trama") == "D"]
    if "juego=" + juego not in etiquetas:
        raise ValueError(f"{ruta.name}: el firmware no identifica las constantes de {juego}.")
    fin = next(r for r in reversed(registros) if r.get("tipo") == "fin")
    if fin.get("reinicios", 0):
        raise ValueError(f"{ruta.name}: hubo reinicios durante la verificación.")
    return registros

def validar(juego, flujo_path, o2_path, tolerancia_vol, tolerancia_o2):
    flujo = registros_validados(flujo_path, juego, "jeringa")
    oxigeno = registros_validados(o2_path, juego, "calibracion_o2")
    telemetria = sorted((r["campos"]["tick"], r["campos"]["vol_ml"])
                        for r in flujo if r.get("trama") == "T")
    if [t for t, _ in telemetria] != list(range(0, 7200, 4)):
        raise ValueError("Faltan tramas T o hay ticks repetidos en la jeringa.")
    if any(v is None or not math.isfinite(v) for _,v in telemetria):
        raise ValueError("Hay volúmenes no disponibles en T.")
    tiempos = [t for t, _ in telemetria]
    def volumen(tick):
        return telemetria[bisect_right(tiempos, tick)-1][1]
    emboladas = []
    for n, (inicio, dur, _, sentido) in enumerate(plan_jeringa(), 1):
        delta = volumen(round((inicio+dur+.5)*100)) - volumen(round(inicio*100)-1)
        error = abs(sentido*delta-1000)/10
        emboladas.append({"numero": n, "volumen_ml": delta, "error_pct": error})
    if max(e["error_pct"] for e in emboladas) > tolerancia_vol:
        raise ValueError("Una embolada supera la tolerancia de volumen.")
    muestras = []
    for r in oxigeno:
        c = r.get("campos", {})
        if r.get("trama") == "D":
            m = re.search(r"(?:^| )o2_x100=(-?\d+)(?: |$)", c.get("texto", ""))
            if m: muestras.append((c["tick"]*.01, int(m[1])/100))
    mesetas = []
    for inicio, fin, referencia in ((40,60,20.95),(130,150,100),(190,210,20.95)):
        valores = [v for t,v in muestras if inicio<=t<fin]
        if len(valores) != 20:
            raise ValueError(f"Faltan muestras O2 en {inicio}-{fin} s.")
        error = max(abs(v-referencia) for v in valores)
        if error > tolerancia_o2:
            raise ValueError("Una meseta supera la tolerancia de O2.")
        mesetas.append({"inicio_s":inicio,"fin_s":fin,"media_pct":sum(valores)/len(valores),
                        "error_max_pp":error})
    incidencias = sum(1 for r in flujo+oxigeno if r.get("trama")=="E" and
                      r.get("campos",{}).get("codigo")=="TRAMA_INVALIDA")
    return {"juego":juego,"tolerancia_vol_pct":tolerancia_vol,"tolerancia_o2_pp":tolerancia_o2,
            "emboladas":emboladas,"mesetas":mesetas,"eventos_entrada_invalida":incidencias,
            "resultado":"mediciones dentro de tolerancia"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--juego",required=True)
    p.add_argument("--flujo",type=Path,required=True)
    p.add_argument("--o2",type=Path,required=True)
    p.add_argument("--salida",type=Path,required=True)
    p.add_argument("--tolerancia-vol-pct",type=float,default=3)
    p.add_argument("--tolerancia-o2-pp",type=float,default=3)
    args=p.parse_args()
    if args.tolerancia_vol_pct<=0 or args.tolerancia_o2_pp<=0:
        p.error("Las tolerancias deben ser positivas.")
    try:
        resultado=validar(args.juego,args.flujo,args.o2,args.tolerancia_vol_pct,args.tolerancia_o2_pp)
    except (ValueError,KeyError,OSError) as e:
        p.exit(1,f"Verificacion fallida: {e}\n")
    args.salida.parent.mkdir(parents=True,exist_ok=True)
    args.salida.write_text(json.dumps(resultado,indent=2),encoding="utf-8")
    print(f"OK {args.juego}: 18 emboladas y tres mesetas cumplen las tolerancias.")
    print(f"Eventos de entrada inválida a revisar: {resultado['eventos_entrada_invalida']}")

if __name__=="__main__":
    main()
