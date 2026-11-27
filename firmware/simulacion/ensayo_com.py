"""Prueba funcional del enlace real: peer de UART, fallas GPIO y reloj propio."""
import json,re
from verificar_fio2 import constantes
from verificar_gases import constantes as constantes_gas

CASOS=("perdida","crc","replay","snapshot","intermitente","alarmas","sin_ticks")


def perfil(caso,k):
    bits=0
    if 500<=k<1300:bits={"crc":4,"replay":8,"snapshot":16}.get(caso,2)
    if caso=="intermitente" and 1350<=k<1450:bits=2
    power=0 if caso=="alarmas" and 500<=k<1800 else 1
    paw=0 if caso=="alarmas" and 500<=k<1800 else 15
    return paw,power|bits


def verificar(captura,perfil_comunicacion=None):
    rows=[json.loads(l) for l in captura.read_text(encoding="utf-8").splitlines()]
    rx=[r for r in rows if r["tipo"]=="rx" and r.get("fase")!="sincronizacion"]
    muestras=[r for r in rows if r["tipo"]=="muestra"]
    cambios=[r["campos"] for r in rx if r["trama"]=="L" and r["campos"]["codigo"]=="COM_FALLA"]
    diagnosticos=[]
    for r in rx:
        if r["trama"]=="D":
            m=re.fullmatch(r"C=(\d+) h=(\d+) q=(\d+) s=(\d+) a=(\d+)",r["campos"]["texto"])
            if m:diagnosticos.append({"tick":r["campos"]["tick"],**dict(zip(("ms","hb","q","sync","activa"),map(int,m.groups())))})
    errores=[]
    if [x["estado"] for x in cambios]!=[1,0]:errores.append("Se requiere una perdida y recuperacion COM")
    for c in cambios:
        ds=[d for d in diagnosticos if d["tick"]==c["tick"] and d["activa"]==c["estado"]]
        if c["prioridad"]!="A" or c["limite"]!=1500 or not ds:errores.append("L COM o diagnostico temporal incorrecto");continue
        d=ds[0]
        if c["estado"] and ((d["ms"]-d["hb"])&0xffffffff)<1500:errores.append("Activacion antes de 1500ms sin heartbeat")
        if c["estado"] and c["valor"]<1500:errores.append("Valor de demora COM incorrecto")
        if not c["estado"] and (d["q"]!=3 or d["sync"]!=1 or c["valor"]!=0):errores.append("Recuperacion sin tres confirmaciones y snapshot actual")
    # Correlacion entre todas las respuestas A y las alarmas tecnicas vigentes.
    com=False;alim=False;estados={}
    for r in rx:
        if r["trama"]=="L":
            c=r["campos"]
            if c["codigo"]=="COM_FALLA":com=bool(c["estado"])
            if c["codigo"]=="ALIM_FALLA":alim=bool(c["estado"])
            estados.setdefault(c["tick"],[]).append((com,alim))
    com=alim=False
    for m in muestras:
        k=m["k"]
        permitidos={int(com or alim)}
        for com,alim in estados.get(k,[]):permitidos.add(int(com or alim))
        if m.get("a_recibida",True) and m["a"][4] not in permitidos:errores.append(f"Buzzer incorrecto en {k}")
        if not m.get("a_recibida",True) and perfil_comunicacion is None:errores.append(f"Falta respuesta A en {k}")
    if not diagnosticos:errores.append("Faltan diagnosticos del reloj independiente")
    if len(muestras)!=2800 or any(x["k"]!=i for i,x in enumerate(muestras)):errores.append("Captura incompleta")
    if any(r["trama"]=="E" and r["campos"]["codigo"] in ("WATCHDOG","TRAMA_INVALIDA") for r in rx):errores.append("Reinicio o trama invalida")
    extras={}
    if perfil_comunicacion is not None:
        from comunicacion_gases import evaluar
        finales=[r for r in rows if r["tipo"]=="fin"]
        fin=finales[-1] if finales else {}
        com,fallos,avisos=evaluar(fin,perfil_comunicacion,len(muestras));errores.extend(fallos)
        if fin.get("motivo")!="FIN":errores.append("Ensayo no terminado")
        if len(muestras)!=com.get("ticks"):errores.append("Inventario y contadores no coinciden")
        if any(type(m.get("a_recibida")) is not bool for m in muestras):errores.append("Faltan marcas de recepcion A")
        elif sum(not m["a_recibida"] for m in muestras)!=com.get("plazos_vencidos"):errores.append("Faltantes A no coinciden con contadores")
        versiones={r["campos"]["fw"] for r in rx if r["trama"]=="H"}
        if versiones!={"0.9.11-com"}:errores.append("Firmware inesperado")
        extras={"comunicacion":com,"advertencias":avisos,"buzzer_muestras_evaluadas":sum(m.get("a_recibida",True) for m in muestras)}
    return {"ok":not errores,"firmware":"0.9.11-com","captura":str(captura),"muestras":len(muestras),"cambios":cambios,
            "diagnosticos":diagnosticos,**extras,"errores":errores[:20]}


def probar(e,armar,fw,salida,caso,terminar,pausa=None,referencia=False):
    salida.mkdir(parents=True,exist_ok=True);cs,cg=constantes(fw),constantes_gas(fw)
    e.hasta(lambda t,c:t=="H",20);e.escribir(armar("K",1,10,60));p=e.hasta(lambda t,c:t=="P")
    assert [p[n] for n in ("vt_ml","fr_x10","ie_x10","peep_x10","plim_x10","fio2_pct")]==[400,200,20,150,350,100],p
    e.hasta(lambda t,c:t=="D" and c["texto"].startswith("com_test="))
    assert e.rows[-1]["campos"]["texto"]=="com_test=1","Compilar con ENSAYO_COM_PROCESAMIENTO=1"
    for k in range(2800):
        if pausa:pausa(e,k,caso)
        paw,din=perfil(caso,k)
        if referencia:din&=1
        s=[round(cs["DP_CERO_PA"]*60),round(cs["PAW_CERO_MV"]+paw*44.129925),round(cg["PRES_CERO_MV"]+.81*4500),
           round((100*(1+paw*98.0665/101325)-cs["O2_OFFSET"])/cs["O2_GANANCIA"]),din]
        e.escribir(armar("S",k,*s));a=e.hasta(lambda t,c:t in ("A","H"))
        assert a.get("tick")==k,a
        e.rows.append({"tipo":"muestra","k":k,"s":s,"a":[a[n] for n in ("vo2","vaire","vinsp","piloto","buzzer")]})
    e.escribir(armar("X",2799,"FIN"));terminar(e)
    cap=salida/"captura_com.jsonl";cap.write_text("\n".join(json.dumps(r) for r in e.rows)+"\n",encoding="utf-8")
    ultimo=None;tam=maximo=0
    for l in e.raw.splitlines(keepends=True):
        assert len(l)<=64 and l.endswith(b"\n"),l
        t,c=e.parsear(l.decode())
        if t=="A":maximo=max(maximo,tam);tam=0;ultimo=c["tick"]
        tam+=len(l)
        if t=="L":assert c["tick"]==ultimo
    maximo=max(maximo,tam);assert maximo<=250,maximo
    r=verificar(cap);r.update(caso=caso,max_bytes_tick=maximo)
    if referencia:
        r["errores"]=[x for x in r["errores"] if x!="Se requiere una perdida y recuperacion COM"]
        if r["cambios"]:r["errores"].append("COM inesperada en referencia sana")
        r["ok"]=not r["errores"]
    if not referencia and caso=="sin_ticks" and r["cambios"] and r["cambios"][0]["tick"]!=500:
        r["ok"]=False;r["errores"].append("No detecto perdida con ticks USB detenidos")
    if caso=="alarmas":
        al=[r["campos"] for r in e.rows if r["tipo"]=="rx" and r["trama"]=="L" and r["campos"]["codigo"]=="ALIM_FALLA"]
        if [x["estado"] for x in al]!=[1,0]:r["ok"]=False;r["errores"].append("Falta ALIM simultanea")
    (salida/"verificacion_com.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
    print("COM",caso,"OK" if r["ok"] else "FALLO",r["cambios"],r["errores"],flush=True)
    assert r["ok"],r
    return r
