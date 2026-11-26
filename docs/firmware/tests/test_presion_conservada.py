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
        if nombre=='control.cpp':
            cambios={
                'tick-gases.ultimoCambioTick() >= 3000':'tick >= 3000',
                '  // Volver al reparto calibrado y esperar el lavado del deposito/celda antes\n'
                '  // de adaptar con una lectura de O2 que aun describe el gas de emergencia.\n'
                '  if(gases.activa())correccionMezcla=0;\n':'',
            }
            for nuevo,anterior in cambios.items():
                if contenido.count(nuevo)!=1:raise ValueError('Cambio de mezcla ausente/ambiguo')
                contenido=contenido.replace(nuevo,anterior)
        if nombre=='gestion_gases.h':
            getter='  uint32_t ultimoCambioTick() const { return cambio.tick; }\n'
            if contenido.count(getter)!=1:raise ValueError('Marca de tiempo GAS ausente/ambigua')
            contenido=contenido.replace(getter,'')
        if hashlib.sha256(contenido.encode()).hexdigest()!=h:
            raise ValueError('Fuente protegida distinta de la referencia: '+nombre)
    print('OK: predictor, R6, watchdog, ADC/I2C, UART y protecciones conservados; '+str(len(refs['fuentes']))+' fuentes comparadas')

if __name__=='__main__':main()
