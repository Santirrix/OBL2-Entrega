"""Alarma tecnica BAT_BAJA (0.12.8): modo clinico real con HAL simulada y la bateria de A3 bajando y subiendo.

Compila clinico_host.cpp con firmware_base, como probar_clinico.py, y verifica:
  - con 11,8 V no hay aviso;
  - con 10,2 V sostenidos sale E OTRO BAT_BAJA=1 entre 4 y 5 s despues (5 lecturas de 1 s);
  - al volver a 11,8 V sale BAT_BAJA=0 con la misma demora;
  - un descenso de 3 s no alcanza para activarla.
Uso: python probar_bateria_a3.py --salida <carpeta nueva>
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def entrada(bajas):
    """1500 ticks de 10 ms; bajas: rangos de k con la bateria en 520 cuentas (10,24 V), el resto en 600 (11,82 V)."""
    filas = []
    for k in range(1500):
        t = (k + 1) * 10000
        fase = (k - 50) % 300
        pres = 0 if k < 50 else (20 if fase < 100 else 15)
        paw = 40 + round(pres * 44.129925 * 1023 / 5000)
        res = 40 if k < 50 else 800
        dp = 0 if k < 50 else (12000 if fase < 100 else -6000)
        bat = 520 if any(a <= k < b for a, b in bajas) else 600
        filas.append(f'{t} 650 {paw} {res} {bat} {dp} 60 1 1 1 0')
    return ('\n'.join(filas) + '\n').encode()


def eventos(exe, datos):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'simulacion'))
    from protocolo_procesamiento import Decodificador
    r = subprocess.run([str(exe)], input=datos, capture_output=True, check=True)
    dec = Decodificador()
    tramas = []
    for linea in r.stdout.decode().splitlines():
        if linea.startswith('!'):
            tramas.extend(dec.recibir(bytes.fromhex(linea[1:])))
    assert dec.invalidas == 0, 'CRC/encuadre UART'
    return [x.campos for x in tramas if x.tipo == 'E' and str(x.campos['texto']).startswith('BAT_BAJA=')]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--salida', type=Path, required=True)
    a = p.parse_args()
    fw = Path(__file__).resolve().parents[1]
    out = a.salida.resolve()
    out.mkdir(parents=True, exist_ok=False)
    exe = out / 'clinico_bateria.exe'
    subprocess.run(['g++', '-std=c++11', '-Wall', '-Wextra', '-Werror', '-DMODO_INGENIERIA=0',
                    '-I' + str(fw / 'tests/clinico_hal'), '-I' + str(fw / 'tests'), str(fw / 'tests/clinico_host.cpp'),
                    *map(str, sorted((fw / 'firmware_base').glob('*.cpp'))), '-o', str(exe)], check=True)
    casos = {}
    sostenida = eventos(exe, entrada([(200, 900)]))
    assert [e['texto'] for e in sostenida] == ['BAT_BAJA=1', 'BAT_BAJA=0'], sostenida
    # 5 lecturas seguidas de 1 s: la primera cae en el segundo del cambio, asi que la demora es de 4 a 5 s.
    assert 600 <= sostenida[0]['tick'] <= 700 and 1300 <= sostenida[1]['tick'] <= 1400, sostenida
    casos['sostenida'] = sostenida
    breve = eventos(exe, entrada([(200, 500)]))
    assert breve == [], breve
    casos['breve_3s'] = breve
    normal = eventos(exe, entrada([]))
    assert normal == [], normal
    casos['sin_descenso'] = normal
    r = dict(ok=True, casos=casos)
    (out / 'resultado.json').write_text(json.dumps(r, indent=2) + '\n', encoding='utf-8')
    print('APROBADO: BAT_BAJA 3/3 casos;', json.dumps(casos))
    return 0


if __name__ == '__main__':
    sys.exit(main())
