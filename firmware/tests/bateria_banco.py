"""Un caso del banco docente contra el sketch real; oraculos de la bateria 0.12.1."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import sys

from ensayar_adc_host import TransporteHost


VERSION = re.search(r'VERSION_CLINICA \"([^\"]+)\"',(Path(__file__).resolve().parents[1]/'firmware_base/configuracion.h').read_text())[1]
PARAMETROS = ('vt_ml', 'fr_x10', 'ie_x10', 'peep_x10', 'plim_x10', 'fio2_pct')
ESPERADAS = {
    'fuga': {'PAW_BAJA', 'VT_BAJO'}, 'desconexion': {'PAW_BAJA'},
    'aumento_r': {'PAW_ALTA'}, 'caida_o2': {'GAS_FALLA', 'FIO2_BAJA'},
    'caida_aire': {'GAS_FALLA'}, 'falla_alimentacion': {'ALIM_FALLA'},
}


def validar_eventos(eventos, alarmas, dt=.01):
    """Emparejar fin_evento LIFO, como el banco. Una alarma previa no acredita deteccion."""
    pila, ventanas, errores, detalle = [], [], [], []
    for tick, ev, _ in eventos:
        if ev.nombre == 'fin_evento':
            if not pila:
                errores.append('fin_evento sin evento abierto')
            else:
                inicio, previo = pila.pop()
                ventanas.append((inicio, tick, previo))
        else:
            pila.append((tick, ev))
    if pila:
        errores.append('Evento sin recuperacion planificada')
    for inicio, fin, ev in ventanas:
        codigos = ESPERADAS[ev.nombre]
        limite = 3 if ev.nombre == 'desconexion' else 60
        nuevas = [c for c in alarmas if c['codigo'] in codigos and c['estado'] == 1
                  and inicio <= c['tick'] < fin and (c['tick']-inicio)*dt <= limite]
        recuperadas = []
        for activacion in nuevas:
            resolucion = next((c for c in alarmas if c['codigo'] == activacion['codigo']
                               and c['estado'] == 0 and fin <= c['tick'] <= fin+6000), None)
            if resolucion:
                recuperadas.append((activacion, resolucion))
        if not nuevas:
            errores.append(f'{ev.texto}: sin activacion nueva dentro del evento y de {limite}s')
        elif len(recuperadas) != len(nuevas):
            errores.append(f'{ev.texto}: sin resolucion en los 60s siguientes a fin_evento')
        detalle.append(dict(evento=ev.texto, nombre=ev.nombre, inicio_s=inicio*dt,
                            fin_s=fin*dt, limite_deteccion_s=limite,
                            activaciones=nuevas,
                            recuperaciones=[r for _, r in recuperadas],
                            demora_s=(nuevas[0]['tick']-inicio)*dt if nuevas else None))
    return detalle, errores


def justificar_vt_bajo_resistencia(alarma, eventos, tramas, alarmas, vt,
                                 aceptar_confirmacion_paw_alta=False):
    """Una alarma secundaria requiere volumen bajo real informado y corte efectivo.

    No reemplaza la PAW_ALTA exigida como deteccion principal de aumento_r.
    Los enteros R deben probar estrictamente el umbral, sin ampliar tolerancias.
    """
    if alarma['codigo']!='VT_BAJO' or alarma['estado']!=1:
        return None
    evento=next((e for e in eventos if e['nombre']=='aumento_r'
                 and e['inicio_s']<=alarma['tick']*.01<e['fin_s']),None)
    if evento is None:return None
    resumenes=[c for _,t,c in tramas if t=='R']
    def par(tick, bajo):
        previos=[r for r in resumenes if r['tick']<=tick][-2:]
        if len(previos)!=2 or previos[-1]['tick']!=tick:return None
        fr=previos[-1].get('fr_x10',0)
        if fr<=0 or previos[0].get('fr_x10')!=fr:return None
        if previos[1]['tick']-previos[0]['tick']!=round(60000/fr):return None
        valores=[r.get('vte_ml') for r in previos]
        if any(v is None or not math.isfinite(v) for v in valores):return None
        if not all(v<.8*vt if bajo else v>=.9*vt for v in valores):return None
        return previos
    bajos=par(alarma['tick'],True)
    if bajos is None:return None
    ticks={r['tick'] for r in bajos}
    cortes=[c['tick'] for _,t,c in tramas if t=='D' and c['tick'] in ticks
            and re.search(r'(?:^| )corte=1(?: |$)',c['texto'])
            and re.search(r'(?:^| )cont=1(?: |$)',c['texto'])]
    # AVR omite D para conservar flash. PAW_ALTA confirma dos cortes efectivos;
    # aceptar esa evidencia solo si se solicita y llega a mas tardar un ciclo
    # despues del VT_BAJO. Nunca crear un diagnostico D que no fue recibido.
    paw=next((c for c in alarmas if c['codigo']=='PAW_ALTA' and c['estado']==1
              and bajos[0]['tick']<=c['tick']<=alarma['tick']+
              (bajos[1]['tick']-bajos[0]['tick'])),None)
    if not cortes and not (aceptar_confirmacion_paw_alta and paw):return None
    resolucion=next((c for c in alarmas if c['codigo']=='VT_BAJO' and c['estado']==0
                     and alarma['tick']<c['tick']<=round((evento['fin_s']+60)*100)),None)
    if resolucion is None:return None
    buenos=par(resolucion['tick'],False)
    if buenos is None:return None
    return dict(activacion=alarma['tick'],evento=evento['evento'],
                ticks_bajos=[r['tick'] for r in bajos],
                vte_bajos_ml=[r['vte_ml'] for r in bajos],
                cortes_efectivos=sorted(set(cortes)),
                evidencia_corte='D' if cortes else 'L PAW_ALTA (dos cortes)',
                confirmacion_paw_alta=paw['tick'] if paw else None,
                resolucion=resolucion['tick'],
                ticks_buenos=[r['tick'] for r in buenos],
                vte_buenos_ml=[r['vte_ml'] for r in buenos])


def evaluar(res, ciclos, caso, duracion, aceptar_confirmacion_paw_alta=False):
    errores, advertencias = [], []
    if res.motivo_fin != 'FIN' or len(res.ticks) != round(duracion*100):
        errores.append('No completo FIN y todos los ticks solicitados')
    comunicacion = {k: getattr(res, k) for k in
                    ('tramas_invalidas', 'a_atrasadas', 'reinicios', 'plazos_vencidos')}
    if any(comunicacion.values()):
        errores.append('Comunicacion incompleta: '+str(comunicacion))
    if not res.presentacion or res.presentacion.get('fw') != VERSION:
        errores.append('H incorrecta para el perfil de ingenieria de la 0.12.2')
    parametros = [p for _, p in res.parametros]
    if not parametros or any([p[k] for k in PARAMETROS] != caso['parametros'] for p in parametros):
        errores.append('P no coincide con la consigna del caso')
    seleccion = ciclos[5:]
    if not seleccion:
        errores.append('Sin ciclos completos tras los primeros cinco')
    pico = max((x['paw'] for x in res.ticks), default=None)
    if pico is None or not math.isfinite(pico) or pico > caso['parametros'][4]/10:
        errores.append('Presion real supera Plim (sin descontar ruido ni redondear)')
    ts = [c['tick'] for _, t, c in res.tramas if t == 'T']
    if len(ts) < duracion*24 or ts != sorted(set(ts)):
        errores.append('T menor a 24Hz o con ticks duplicados/fuera de orden')
    alarmas = [c for _, t, c in res.tramas if t == 'L']
    estado = {}
    for c in alarmas:
        if estado.get(c['codigo'], 0) == c['estado']:
            errores.append('Transicion L duplicada o resolucion sin activacion: '+c['codigo'])
        estado[c['codigo']] = c['estado']
    eventos, problemas = validar_eventos(res.eventos, alarmas)
    errores.extend(problemas)
    # El informe docente descarta cinco ciclos de llenado/estabilizacion inicial.
    estabilizado = seleccion[0]['inicio_s'] if seleccion else duracion
    if caso.get('limitado'):
        if not any(c['codigo'] == 'PAW_ALTA' and c['estado'] for c in alarmas):
            errores.append('Caso limitado sin PAW_ALTA')
    vt_por_resistencia=[p for c in alarmas if (p:=justificar_vt_bajo_resistencia(
        c,eventos,res.tramas,alarmas,caso['parametros'][0],
        aceptar_confirmacion_paw_alta)) is not None]
    justificadas={p['activacion'] for p in vt_por_resistencia}
    injustificadas = [c for c in alarmas if c['estado'] and c['tick']*.01 >= estabilizado
                     and not (caso.get('limitado') and c['codigo']=='PAW_ALTA')
                     and not (c['codigo']=='VT_BAJO' and c['tick'] in justificadas)
                     and not any(e['inicio_s'] <= c['tick']*.01 <= e['fin_s']+60
                                 and c['codigo'] in ESPERADAS[e['nombre']] for e in eventos)]
    if injustificadas:
        errores.append('Alarmas sin causa esperada tras estabilizacion: '+str(injustificadas))
    activas_final = [codigo for codigo, activa in estado.items() if activa
                     and not (caso.get('limitado') and codigo=='PAW_ALTA')]
    if activas_final:
        errores.append('Alarmas siguen activas al cierre: '+', '.join(activas_final))
    if any(c['estado'] and c['tick']*.01 < estabilizado for c in alarmas):
        advertencias.append('Hay alarmas durante los primeros cinco ciclos; ver registro completo')
    error_vt = max((abs(c['vt_real_ml']-caso['parametros'][0]) for c in seleccion), default=None)
    if not res.eventos and not caso.get('limitado') and (error_vt is None or error_vt > 10):
        errores.append('VT real fuera de +/-10mL tras cinco ciclos')
    finales = seleccion[-5:]
    if eventos:
        desde=max(e['fin_s'] for e in eventos)+60
        finales=[c for c in seleccion if c['inicio_s']>=desde][-5:]
    error_fio2 = max((abs(c['fio2_real']-caso['parametros'][5]) for c in finales
                      if c['fio2_real'] is not None), default=None)
    if error_fio2 is None or error_fio2 > 3:
        errores.append('FiO2 real final fuera de +/-3 puntos porcentuales')
    return dict(ok=not errores, caso=caso, duracion_s=len(res.ticks)*.01,
                firmware_h=res.presentacion, comunicacion=comunicacion,
                ciclos_completos=len(ciclos), ciclos_evaluados=len(seleccion),
                error_vt_max_ml=error_vt, pico_real_max_cmh2o=pico,
                error_fio2_final_max_pp=error_fio2, telemetria=len(ts),
                alarmas=alarmas, eventos=eventos, vt_bajo_por_resistencia=vt_por_resistencia,
                errores=errores, advertencias=advertencias)


def ejecutar(repo, exe, salida, juego, semilla, duracion, caso):
    sys.path.insert(0, str(repo/'banco_pruebas_estudiantes/banco_pruebas'))
    from banco_lib.nucleo import Prueba
    from banco_lib.simulacion import Equipo, Paciente
    from banco_lib.escenarios import PUBLICADOS, Escenario, parsear_evento
    from banco_lib.sensores import JuegoSensores
    from banco_lib import informe
    base = PUBLICADOS[caso['escenario']]
    paciente = Paciente(caso['id'], base.paciente.sexo, base.paciente.talla_cm,
                        *caso['rc']) if 'rc' in caso else base.paciente
    esc = Escenario(caso['id'], paciente)
    transporte = TransporteHost(exe, caso['parametros'])
    prueba = Prueba(transporte, Equipo.desde_archivo(repo/'equipo.json'), esc,
                    JuegoSensores(juego, semilla), 'prueba', duracion,
                    [parsear_evento(e) for e in caso.get('eventos', [])], salida,
                    rapido=True, sin_procesamiento=True, mostrar=lambda _: None)
    res = prueba.ejecutar()
    informe.generar(res, prueba.ruta_informe, prueba.ruta_ciclos)
    r = evaluar(res, informe.ciclos(res), caso, duracion)
    if not caso.get('eventos') and not caso.get('limitado'):
        # Reutilizar el oraculo de mediciones, con version explicitamente vinculada
        # al hash del sketch por el ejecutor padre. No modificar el verificador original.
        sys.path.insert(0, str(repo/'firmware/simulacion'))
        import verificar_mediciones as vm
        vm.VERSIONES = {VERSION}
        try:
            precision = vm.analizar(prueba.ruta_log, duracion_minima=duracion)
            detalle = precision.pop('detalle')
            vm.escribir_csv(salida/'precision.csv', detalle)
            (salida/'precision.json').write_text(json.dumps(precision, indent=2)+'\n', encoding='utf-8')
            r['precision'] = precision
            if not precision['ok']:
                r['errores'].append('Precision por ciclo incumplida; ver precision.json')
        except (ValueError, KeyError, TypeError, IndexError) as e:
            r['errores'].append('Precision no verificable: '+str(e))
    r['ok'] = not r['errores']
    r['captura_sha256'] = hashlib.sha256(prueba.ruta_log.read_bytes()).hexdigest()
    (salida/'resultado.json').write_text(json.dumps(r, indent=2)+'\n', encoding='utf-8')
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, required=True)
    p.add_argument('--firmware', type=Path, required=True)
    p.add_argument('--salida', type=Path, required=True)
    p.add_argument('--juego', required=True)
    p.add_argument('--semilla', type=int, default=3)
    p.add_argument('--duracion', type=int, default=300)
    p.add_argument('--caso-json', required=True)
    a = p.parse_args()
    a.salida.mkdir(parents=True, exist_ok=False)
    r = ejecutar(a.repo.resolve(), a.firmware.resolve(), a.salida, a.juego,
                 a.semilla, a.duracion, json.loads(a.caso_json))
    print('OK' if r['ok'] else 'NO CUMPLE', r['caso']['id'], '; '.join(r['errores']))
    # Los criterios fallidos se guardan y permiten ejecutar el resto de la matriz.
    # Un error de transporte/ejecucion interrumpe y requiere --continuar.


if __name__ == '__main__':
    main()
