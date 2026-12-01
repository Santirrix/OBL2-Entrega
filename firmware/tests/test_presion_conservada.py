"""Compara las fuentes protegidas con0.12.1; no sustituye los ensayos funcionales."""
import hashlib
import json
from pathlib import Path


def canonico(texto):
    return texto.replace('\r\n','\n').rstrip()+'\n'


def main():
    fw=Path(__file__).resolve().parents[1]
    refs=json.loads(Path(__file__).with_name('referencia_protecciones0122.json').read_text())
    for nombre,h in refs['fuentes'].items():
        contenido=canonico((fw/'firmware_base'/nombre).read_text(encoding='utf-8-sig'))
        # 0.12.9: primera linea con las opciones de tamano del compilador (optimizacion_tamano.h); no cambia la logica.
        if nombre.endswith(('.cpp','.ino')):
            inc='#include "optimizacion_tamano.h"\n'
            if not contenido.startswith(inc):raise ValueError('Falta optimizacion_tamano.h: '+nombre)
            contenido=contenido[len(inc):]
        if nombre=='control.cpp':
            cambios={
                'lroundf(objetivo/volumenTick)':'ceilf(objetivo/volumenTick)',
                'fminf(9.0f,volumenTick)':'fminf(11.0f,volumenTick)',
                'ajuste>-3 &&':'ajuste>-2 &&',
                'uint8_t ciclosArranque=0;\n':'',
                '  if(ciclosArranque<5)++ciclosArranque;\n':'',
                'ciclosArranque<5 && hayVtiAnterior':'hayVtiAnterior',
                'tick-gases.ultimoCambioTick() >= 3000':'tick >= 3000',
                '  // Volver al reparto calibrado y esperar el lavado del deposito/celda antes\n'
                '  // de adaptar con una lectura de O2 que aun describe el gas de emergencia.\n'
                '  if(gases.activa())correccionMezcla=0;\n':'',
            }
            for nuevo,anterior in cambios.items():
                if contenido.count(nuevo)!=1:raise ValueError('Cambio de mezcla ausente/ambiguo')
                contenido=contenido.replace(nuevo,anterior)
            reset='hayVtiAnterior = false;ciclosArranque=0;'
            if contenido.count(reset)!=2:raise ValueError('Reinicio de adaptacion ausente/ambiguo')
            contenido=contenido.replace(reset,'hayVtiAnterior = false;')
        if nombre=='gestion_gases.h':
            getter='  uint32_t ultimoCambioTick() const { return cambio.tick; }\n'
            if contenido.count(getter)!=1:raise ValueError('Marca de tiempo GAS ausente/ambigua')
            contenido=contenido.replace(getter,'')
        # 0.12.6 (integracion fisica 27/11): cambios deliberados; el resto del archivo sigue protegido.
        revertir={
            'protocolo_sesion.cpp':{
                '\n\n    // Sin muestras no se recalcula: no dejar D7 con el valor del ultimo tick. Watchdog y COM_FALLA\n'
                '    // siguen activando el buzzer por sus propias vias (protecciones y aplicarHardwareEquipo).\n'
                '    buzzerBaseEquipo(false);':'',
            },
            'supervision.cpp':{
                '  // Interrupcion a0,5s (marca .noinit); reset al siguiente vencimiento: ~1s tras un cuelgue.\n'
                '  // Con WDTO_1S eran ~2s, lo mismo que el banco espera antes de abortar (SIN_RESPUESTA), y el\n'
                '  // reinicio no llegaba a verse (PF-06, 27/11). El lazo no bloquea y el arranque espera <0,1s.\n'
                '  wdt_enable(WDTO_500MS);':
                '  // Interrupcion a1s (marca .noinit); reset al siguiente vencimiento.\n  wdt_enable(WDTO_1S);',
            },
            # 0.12.8: alarma tecnica BAT_BAJA con la lectura de A3 que ya existia.
            'modo_clinico.cpp':{
                'static bool bateriaBaja=false;\nstatic uint8_t segundosBateria=0;\n':'',
                '// Una vez por segundo: E OTRO BAT_BAJA=1/0 cuando la tension cruza el umbral BATERIA_SEGUNDOS lecturas seguidas.\n'
                'static void vigilarBateria(uint32_t tick,uint32_t mv){\n'
                '  const bool cruza=bateriaBaja ? mv>=BATERIA_NORMAL_MV : mv<BATERIA_BAJA_MV;\n'
                '  segundosBateria=cruza ? segundosBateria+1 : 0;\n'
                '  if(segundosBateria<BATERIA_SEGUNDOS)return;\n'
                '  bateriaBaja=!bateriaBaja;segundosBateria=0;eventoClinico(tick,"BAT_BAJA",bateriaBaja ? 1:0);\n'
                '}\n':'',
                'falloTiempo=false;bateriaBaja=false;segundosBateria=0;':'falloTiempo=false;',
                '  if(tick%100==0){\n'
                '    const uint32_t mv=((uint32_t)bateria*20150u+511)/1023;\n'
                '    eventoClinico(tick,"VBAT_MV",mv);vigilarBateria(tick,mv);\n'
                '  }':
                '  if(tick%100==0)eventoClinico(tick,"VBAT_MV",((uint32_t)bateria*20150u+511)/1023);',
            },
        }.get(nombre,{})
        for nuevo,anterior in revertir.items():
            if contenido.count(nuevo)!=1:raise ValueError('Cambio 0.12.6 ausente/ambiguo: '+nombre)
            contenido=contenido.replace(nuevo,anterior)
        if hashlib.sha256(contenido.encode()).hexdigest()!=h:
            raise ValueError('Fuente protegida distinta de la referencia: '+nombre)
    print('OK: predictor, R6, watchdog, ADC/I2C, UART y protecciones conservados; '+str(len(refs['fuentes']))+' fuentes comparadas')

if __name__=='__main__':main()
