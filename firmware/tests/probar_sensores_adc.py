"""Compila pruebas ADC y sketch real para PC. No modifica las constantes activas."""
import argparse
from pathlib import Path
import subprocess
import json


def trama(c):
    crc = 0
    for b in c.encode("ascii"):
        crc ^= b
    return f"${c}*{crc:02X}\n"


def comprobar(exe,uv,espera_falla):
    entrada = trama("K,1,10,60")+"".join(trama(f"S,{k},0,200,200,{uv},1") for k in range(6100))+trama("X,6100,FIN")
    out = subprocess.run([str(exe.resolve())],input=entrada,text=True,capture_output=True,check=True).stdout
    respuestas, fallas = [], []
    for linea in out.splitlines():
        assert linea.startswith("$") and "*" in linea, linea
        cuerpo, crc = linea[1:].rsplit("*",1)
        assert trama(cuerpo).strip()==linea, "XOR invalido"
        c = cuerpo.split(",")
        if c[0]=="A":
            respuestas.append(int(c[1]));assert c[2:6]==["0"]*4, "Abrieron actuadores durante calibracion"
        if c[0]=="E" and c[2]=="SENSOR_FALLA":
            fallas.append(int(c[1]))
    assert respuestas==list(range(6100)), "Faltan A o hay duplicados"
    assert fallas==([5999] if espera_falla else []), fallas
    # Toda trama del tick debe seguir a su A (excepto los diagnosticos de K).
    ultimo=-1
    for linea in out.splitlines():
        c=linea[1:].split("*")[0].split(",")
        if c[0]=="A":
            ultimo=int(c[1])
        elif ultimo>=0 and c[0] in ("T","R","L","E","D"):
            assert int(c[1])<=ultimo, "Una trama se adelanto a A"
    return len(respuestas)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path("."))
    p.add_argument("--salida",type=Path,required=True)
    a=p.parse_args();fw=a.repo.resolve()/"firmware";a.salida.mkdir(parents=True,exist_ok=True)
    unit=a.salida/"sensores_adc.exe";host=a.salida/"adc_cal_host.exe"
    def run(*cmd):
        subprocess.run([str(x) for x in cmd],check=True)
    flags=["-std=c++11","-Wall","-Wextra","-Werror"]
    run("g++",*flags,fw/"tests/sensores_adc.cpp",fw/"firmware_base/capa_sensores.cpp",
        fw/"firmware_base/gestion_gases.cpp","-o",unit)
    run(unit)
    uno=a.salida/"adquisicion_uno.exe"
    run("g++",*flags,"-I"+str(fw/"tests/hardware"),fw/"tests/sensores_uno.cpp","-o",uno)
    run(uno)
    run("g++",*flags,"-DMODO_CONTROL_VENTILACION=0","-DENSAYO_O2_ADC_AIRE=1",
        "-I"+str(fw/"tests"),fw/"tests/firmware_host.cpp",*sorted((fw/"firmware_base").glob("*.cpp")),"-o",host)
    comprobar(host,10500,False);comprobar(host,5000,True)
    r={"ok":True,"modelo":"adc1","ticks_sesion_por_caso":6100,
       "casos":["ADC y adquisicion","aire valido","SENSOR_FALLA aire fuera de 104..183"],
       "pendiente":["calibracion con banco, semilla independiente","AVR, memoria y Wokwi","hardware fisico"]}
    (a.salida/"verificacion_sensores_adc.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
    print("OK: capa ADC, sketch real, 6100 A por sesion, XOR y SENSOR_FALLA sin duplicados")


if __name__=="__main__":
    main()
