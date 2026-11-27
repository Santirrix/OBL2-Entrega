"""Mismos perfiles PC/Wokwi; solo cambia el bit0, con A neumaticas comparadas."""
import json
from verificar_fio2 import constantes
from verificar_gases import constantes as constantes_gas
from verificar_alimentacion import verificar

CASOS=("falla_recuperacion","arranque","rebotes","rebotes_recuperacion","bits","simultaneas","coincidente")
DURACIONES=dict(falla_recuperacion=2000,arranque=1000,rebotes=1200,rebotes_recuperacion=1400,bits=1600,simultaneas=2000,coincidente=1400)
FIRMAS={"falla_recuperacion":[(510,1),(1000,0)],"arranque":[(10,1),(350,0)],"rebotes":[],
        "rebotes_recuperacion":[(110,1),(560,0)],"bits":[(310,1),(700,0)],"simultaneas":[(410,1),(1000,0)],"coincidente":[(599,1),(899,0)]}


def perfil(caso,k):
    paw=0 if caso=="simultaneas" and 400<=k<900 else 15
    falla=(caso=="falla_recuperacion" and 500<=k<900 or caso=="arranque" and k<250 or
           caso=="rebotes" and 500<=k<509 or caso=="rebotes_recuperacion" and (100<=k<400 or 450<=k<460) or
           caso=="bits" and 300<=k<600 or caso=="simultaneas" and 400<=k<900 or caso=="coincidente" and 589<=k<799)
    return paw,(2 if falla else 255) if caso=="bits" else int(not falla)


def probar(e,armar,fw,salida,caso,terminar,watchdog=False,referencia=False):
    salida.mkdir(parents=True,exist_ok=True);cs,cg=constantes(fw),constantes_gas(fw)
    e.hasta(lambda t,c:t=="H",20);e.escribir(armar("K",1,10,60));p=e.hasta(lambda t,c:t=="P")
    if [p[n] for n in ("vt_ml","fr_x10","ie_x10","peep_x10","plim_x10","fio2_pct")] != [400,200,20,150,350,100]:
        raise RuntimeError("Se requiere configuracion normal [400,200,20,150,350,100]: "+str(p))
    for k in range(DURACIONES[caso]):
        paw,din=perfil(caso,k)
        if referencia:din|=1
        s=[round(cs["DP_CERO_PA"]*60),round(cs["PAW_CERO_MV"]+paw*44.129925),round(cg["PRES_CERO_MV"]+.81*4500),
           round((100*(1+paw*98.0665/101325)-cs["O2_OFFSET"])/cs["O2_GANANCIA"]),din]
        e.escribir(armar("S",k,*s));a=e.hasta(lambda t,c:t in ("A","H"))
        if a.get("tick")!=k:raise AssertionError(("A fuera de orden/reinicio",a))
        e.rows.append({"tipo":"muestra","k":k,"s":s,"a":[a[n] for n in ("vo2","vaire","vinsp","piloto","buzzer")]})
    e.escribir(armar("X",DURACIONES[caso]-1,"FIN"));terminar(e)
    e.rows.append({"tipo":"fin","motivo":"FIN"})
    cap=salida/"captura_alimentacion.jsonl";cap.write_text("\n".join(json.dumps(r) for r in e.rows)+"\n",encoding="utf-8")
    ultimo=None;tam=maximo=0;ram=[];us=[]
    import re
    for l in e.raw.splitlines(keepends=True):
        assert l.endswith(b"\n") and len(l)<=64,l
        t,c=e.parsear(l.decode("ascii"))
        if t=="A":maximo=max(maximo,tam);tam=0;ultimo=c["tick"]
        tam+=len(l)
        if t=="L":assert ultimo==c["tick"],"L debe seguir A del mismo tick"
        if t=="D":
            m=re.search(r"ram=(-?\d+) control_us=(\d+)",c["texto"])
            if m:ram.append(int(m[1]));us.append(int(m[2]))
    maximo=max(maximo,tam);assert maximo<=250,maximo
    r=verificar(cap,watchdog);r.update(caso=caso,referencia=referencia,max_bytes_tick=maximo,
                                      ram_min_bytes=min(ram) if ram else None,control_us_max=max(us) if us else None)
    firma=[(c["tick"],c["estado"]) for c in r["observadas"]]
    if firma!=([] if referencia else FIRMAS[caso]) or r["activa_final"]:
        r["ok"]=False;r["errores"].append("No demuestra activacion/recuperacion o rechazo de rebotes")
    if caso=="simultaneas":
        paw=[r["campos"]["estado"] for r in e.rows if r["tipo"]=="rx" and r["trama"]=="L" and r["campos"]["codigo"]=="PAW_BAJA"]
        if paw!=[1,0]:r["ok"]=False;r["errores"].append("Falta PAW_BAJA simultanea y recuperacion")
    (salida/"verificacion_alimentacion.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
    print("ALIM",caso,"referencia" if referencia else "falla","OK" if r["ok"] else "FALLO",firma,r["errores"],flush=True)
    assert r["ok"],r
    return r


def comparar(falla,referencia):
    def datos(cap):
        with open(cap,encoding="utf-8") as f:rows=[json.loads(l) for l in f]
        return [r for r in rows if r["tipo"]=="muestra"]
    a,b=datos(falla["captura"]),datos(referencia["captura"])
    assert len(a)==len(b)
    for x,y in zip(a,b):
        assert x["s"][:4]==y["s"][:4] and x["a"][:4]==y["a"][:4],("Cambio neumatico por ALIM",x["k"])
    assert any(r["a"][2] for r in a),"No hubo entrega inspiratoria en el ensayo"
    return {"ok":True,"ticks_neumaticos_identicos":len(a)}
