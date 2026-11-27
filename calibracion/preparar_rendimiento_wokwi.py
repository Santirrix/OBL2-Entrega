"""Perfil sin analizador para ensayos funcionales; conserva firmware y conexiones activas."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct


def sha(b):return hashlib.sha256(b).hexdigest()


def elf_coincide(hexf,elf):
    from instalar_hex_banco import leer_hex
    raw=leer_hex(hexf);b=elf.read_bytes()
    if b[:6]!=b'\x7fELF\x01\x01':raise ValueError('ELF32 little-endian requerido')
    off=struct.unpack_from('<I',b,28)[0];size,n=struct.unpack_from('<HH',b,42);total=0
    for i in range(n):
        typ,inicio,vaddr,paddr,filesz,memsz,flags,align=struct.unpack_from('<IIIIIIII',b,off+i*size)
        if typ==1 and paddr<32256 and filesz:
            if raw[paddr:paddr+filesz]!=b[inicio:inicio+filesz]:raise ValueError('ELF y HEX distintos')
            total+=filesz
    if total!=len(raw):raise ValueError('ELF y HEX no cubren los mismos bytes de flash')


def preparar(repo,respaldo):
    sim=repo/'firmware/simulacion';nombres=('diagram.json','wokwi.toml')
    antes={n:(sim/n).read_bytes() for n in nombres}
    d=json.loads(antes['diagram.json'].decode('utf-8-sig'))
    ids={p['id'] for p in d['parts'] if p['type']=='wokwi-logic-analyzer'}
    if not ids:raise ValueError('Ya no hay analizador; conservar y usar el respaldo original')
    partes=[p for p in d['parts'] if p['id'] not in ids]
    conexiones=[c for c in d['connections'] if not any(x.split(':')[0] in ids for x in c[:2])]
    d.update(parts=partes,connections=conexiones)
    s=antes['wokwi.toml'].decode('utf-8-sig')
    m=re.search(r'(?m)^\s*firmware\s*=\s*["\x27]([^"\x27]+)["\x27]',s)
    if not m:raise ValueError('Falta ruta firmware en wokwi.toml')
    hexf=(sim/m[1]).resolve();elf=hexf.with_suffix('.elf')
    if not hexf.is_relative_to(repo) or not elf.is_file():raise ValueError('Falta el ELF junto al HEX; no se modifico nada')
    elf_coincide(hexf,elf)
    # Usar una ruta relativa al TOML, conservando su linea firmware original.
    import os
    ruta=os.path.relpath(elf,sim).replace('\\','/')
    linea='elf = "'+ruta+'"'
    patron=r'(?m)^\s*elf\s*=.*$'
    if len(re.findall(patron,s))>1:raise ValueError('ELF duplicado en TOML')
    if re.search(patron,s):s=re.sub(patron,lambda _:linea,s)
    else:s=re.sub(r'(?m)^([ \t]*firmware[ \t]*=.*)$',lambda x:x[1]+'\n'+linea,s,count=1)
    import tomllib
    if tomllib.loads(s)['wokwi'].get('elf')!=ruta:raise ValueError('No se pudo configurar ELF')
    if re.search(r'(?m)^\s*firmware\s*=.*$',s)[0]!=re.search(r'(?m)^\s*firmware\s*=.*$',antes['wokwi.toml'].decode('utf-8-sig'))[0]:
        raise ValueError('La ruta firmware cambio')
    despues={'diagram.json':(json.dumps(d,indent=2,ensure_ascii=False)+'\n').encode(),
             'wokwi.toml':s.encode()}
    respaldo.mkdir(parents=True,exist_ok=False)
    for n,b in antes.items():(respaldo/n).write_bytes(b)
    meta=dict(repo=str(repo),perfil='banco_sin_vcd_con_elf',analizadores_retirados=sorted(ids),
              antes={n:sha(b) for n,b in antes.items()},despues={n:sha(b) for n,b in despues.items()},
              hex=str(hexf),elf=str(elf),sha_hex=sha(hexf.read_bytes()),sha_elf=sha(elf.read_bytes()))
    (respaldo/'respaldo.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
    for n,b in despues.items():(sim/n).write_bytes(b)
    print('PERFIL LISTO: sin analizador/VCD; ELF coincide con HEX; ruta firmware conservada.')
    print('Partes activas:',len(partes),'Conexiones activas:',len(conexiones))
    print('Respaldo:',respaldo)


def restaurar(repo,respaldo):
    m=json.loads((respaldo/'respaldo.json').read_text(encoding='utf-8'))
    if Path(m['repo'])!=repo:raise ValueError('El respaldo pertenece a otro repo')
    sim=repo/'firmware/simulacion'
    for n,h in m['despues'].items():
        if sha((sim/n).read_bytes())!=h:raise ValueError('Cambio manual posterior en '+n+'; no se sobrescribe')
        if sha((respaldo/n).read_bytes())!=m['antes'][n]:raise ValueError('Respaldo alterado: '+n)
    for n in m['antes']:(sim/n).write_bytes((respaldo/n).read_bytes())
    print('RESTAURADO: configuracion original de VCD y rutas, byte por byte.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True);p.add_argument('--respaldo',type=Path,required=True)
    p.add_argument('--perfil',choices=('banco','restaurar'),required=True);a=p.parse_args()
    (preparar if a.perfil=='banco' else restaurar)(a.repo.resolve(),a.respaldo.resolve())


if __name__=='__main__':main()
