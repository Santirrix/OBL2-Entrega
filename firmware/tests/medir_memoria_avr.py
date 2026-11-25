"""Lee secciones del ELF del Uno sin ejecutar avr-size ni el firmware."""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def medir(p):
    b=p.read_bytes()
    if len(b)<52 or b[:6]!=b'\x7fELF\x01\x01':raise ValueError('Se requiere ELF32 little endian')
    h=struct.unpack_from('<HHIIIIIHHHHHH',b,16)
    if h[1]!=83:raise ValueError('El ELF no corresponde a AVR')
    if h[10]<40 or not h[11] or h[12]>=h[11] or h[5]+h[10]*h[11]>len(b):
        raise ValueError('Tabla de secciones ELF incompleta')
    ss=[struct.unpack_from('<IIIIIIIIII',b,h[5]+i*h[10]) for i in range(h[11])]
    n=ss[h[12]];nombres=b[n[4]:n[4]+n[5]];sizes={}
    for s in ss:
        if s[0]>=len(nombres):raise ValueError('Nombre de seccion invalido')
        fin=nombres.find(b'\0',s[0])
        if fin<0:raise ValueError('Nombre de seccion incompleto')
        sizes[nombres[s[0]:fin].decode('ascii')]=s[5]
    if not sizes.get('.text'):raise ValueError('ELF sin seccion de codigo .text')
    return dict(flash=sizes['.text']+sizes.get('.data',0),
                sram=sum(sizes.get(k,0) for k in ('.data','.bss','.noinit')),
                secciones={k:sizes.get(k,0) for k in ('.text','.data','.bss','.noinit')},
                elf_sha256=hashlib.sha256(b).hexdigest())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('elf',type=Path)
    p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--flash-base',type=int,default=32132)
    p.add_argument('--version',default='0.10.1-flash')
    a=p.parse_args()
    try:
        if a.salida.exists():raise ValueError('Elegir informe nuevo para conservar evidencias')
        r=medir(a.elf)
        if a.version and a.version.encode('ascii')+b'\0' not in a.elf.read_bytes():
            raise ValueError('El ELF no identifica la version esperada: '+a.version)
        r.update(limite_flash_uno=32256,limite_sram_uno=2048,
                              ahorro_flash=a.flash_base-r['flash'],margen_flash=32256-r['flash'])
        r['ok']=r['ahorro_flash']>0 and r['margen_flash']>0 and r['sram']<2048
        a.salida.parent.mkdir(parents=True,exist_ok=True)
        a.salida.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(r))
        if not r['ok']:raise ValueError('No se confirma ahorro/margen: revisar configuracion y compilacion')
    except (OSError,ValueError,struct.error) as e:p.exit(1,f'Medicion fallida: {e}\n')


if __name__=='__main__':main()
