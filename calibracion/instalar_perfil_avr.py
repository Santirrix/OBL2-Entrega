"""Instala solo el perfil OBL2: reutiliza el core AVR oficial y sus herramientas."""
import argparse,hashlib
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sketchbook',type=Path,required=True);a=p.parse_args()
src=Path(__file__).resolve().parents[1]/'herramientas/arduino/obl2/avr'
dst=a.sketchbook.resolve()/'hardware/obl2/avr';dst.mkdir(parents=True,exist_ok=True)
for name in ('boards.txt','platform.txt'):
    t=dst/name;data=(src/name).read_bytes()
    if t.exists() and t.read_bytes()!=data:
        old=t.with_name(name+'.'+hashlib.sha256(t.read_bytes()).hexdigest()[:8]+'.bak')
        if not old.exists():old.write_bytes(t.read_bytes())
    t.write_bytes(data)
print('Instalado:',dst)
print('Reiniciar Arduino IDE y seleccionar Arduino Uno (OBL2 compacto).')
print('Conserva ATmega328P16MHz, flash maxima32256 y SRAM2048. No cambia el bootloader.')
