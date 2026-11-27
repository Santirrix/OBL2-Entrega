"""Instala el HEX de banco de la version activa sin editar wokwi.toml."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil


def leer_hex(p):
    memoria={};base=0;fin=False
    for linea in p.read_text(encoding='ascii').splitlines():
        if not linea:continue
        if not linea.startswith(':') or fin:raise ValueError('Registro HEX invalido')
        b=bytes.fromhex(linea[1:])
        if len(b)<5 or len(b)!=b[0]+5 or sum(b)&255:raise ValueError('Checksum/longitud HEX incorrectos')
        tipo=b[3];off=int.from_bytes(b[1:3],'big')
        if tipo==0:
            for i,x in enumerate(b[4:-1]):memoria[base+off+i]=x
        elif tipo==1:fin=True
        elif tipo==4:base=int.from_bytes(b[4:-1],'big')<<16
        elif tipo==2:base=int.from_bytes(b[4:-1],'big')<<4
    if not fin or not memoria or max(memoria)>=32256:raise ValueError('HEX incompleto o fuera de32256bytes; usar SIN bootloader')
    return bytes(memoria.get(i,255) for i in range(max(memoria)+1))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'))
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--hex',type=Path);g.add_argument('--ultimo',action='store_true');g.add_argument('--precompilado',action='store_true')
    a=p.parse_args();repo=a.repo.resolve();fw=repo/'firmware/firmware_base'
    cfg=(fw/'configuracion.h').read_text(encoding='utf-8-sig')
    if not re.search(r'(?m)^#define MODO_INGENIERIA 1\s*$',cfg):p.error('Seleccionar primero el perfil banco de preparar_desconexion.py')
    version=re.search(r'VERSION_CLINICA "([^"]+)"',cfg)[1]
    fuentes=[f for f in fw.iterdir() if f.suffix in ('.cpp','.h','.ino')]
    fecha=max(f.stat().st_mtime for f in fuentes)
    precompilado=a.precompilado
    if precompilado:
        src=repo/'firmware/simulacion/precompilado/paw0122/banco_epoc.hex'
        meta=json.loads(src.with_suffix('.json').read_text(encoding='utf-8-sig'))
        if hashlib.sha256(src.read_bytes()).hexdigest()!=meta['sha256_archivo_hex']:
            p.error('HEX precompilado alterado')
        if hashlib.sha256(src.with_suffix('.elf').read_bytes()).hexdigest()!=meta['sha256_elf']:
            p.error('ELF precompilado alterado')
        for nombre,h in meta['fuentes_normalizadas'].items():
            f=(repo/nombre).resolve()
            if not f.is_relative_to(repo) or not f.is_file():p.error('Fuente ausente/invalida: '+nombre)
            contenido=f.read_text(encoding='utf-8-sig').replace('\r\n','\n').rstrip()+'\n'
            if hashlib.sha256(contenido.encode()).hexdigest()!=h:
                p.error('Precompilado incompatible con '+nombre+'; preparar el perfil indicado en sus metadatos o compilar las fuentes actuales')
        candidatos=[src]
    else:
        candidatos=[a.hex.resolve()] if a.hex else sorted([*fw.glob('*.hex'),*fw.glob('arduino_build_*/*.hex')],key=lambda f:f.stat().st_mtime,reverse=True)
    aceptados=[];motivos=[]
    for src in candidatos:
        try:
            if 'bootloader' in src.name.lower():continue
            if not precompilado and src.stat().st_mtime<fecha:raise ValueError('HEX anterior a fuentes/perfil; recompilar y exportar')
            raw=leer_hex(src)
            if version.encode() not in raw or b'CLINICO_10MS' in raw:raise ValueError('Version/perfil incorrecto: exigir banco '+version)
            aceptados.append(src)
        except (OSError,ValueError) as e:motivos.append(src.name+': '+str(e))
    if not aceptados:p.error('Exportar binarios compilados SIN bootloader en la carpeta del sketch, o indicar --hex RUTA. '+ '; '.join(motivos[:3]))
    src=aceptados[0];toml=repo/'firmware/simulacion/wokwi.toml'
    antes=toml.read_bytes();s=antes.decode('utf-8-sig')
    m=re.search(r'(?m)^\s*firmware\s*=\s*"([^"]+)"',s)
    if not m:p.error('Falta ruta firmware en wokwi.toml')
    destino=(toml.parent/m[1]).resolve()
    if not destino.is_relative_to(repo):p.error('Destino de firmware fuera del repo; revisar configuracion')
    elf=re.search(r'(?m)^\s*elf\s*=\s*"([^"]+)"',s)
    destino_elf=(toml.parent/elf[1]).resolve() if elf else None
    if destino_elf and (not destino_elf.is_relative_to(repo) or destino_elf==destino):p.error('Destino ELF invalido')
    destino.parent.mkdir(parents=True,exist_ok=True)
    if src!=destino:shutil.copy2(src,destino)
    if destino_elf and src.with_suffix('.elf').is_file():
        destino_elf.parent.mkdir(parents=True,exist_ok=True)
        if destino_elf!=src.with_suffix('.elf'):shutil.copy2(src.with_suffix('.elf'),destino_elf)
    if hashlib.sha256(src.read_bytes()).digest()!=hashlib.sha256(destino.read_bytes()).digest():raise ValueError('Copia HEX incorrecta')
    assert toml.read_bytes()==antes,'La ruta de Wokwi cambio'
    print('HEX de banco:',destino)
    print('Version:',version,'Bytes ocupados hasta:',len(leer_hex(destino)))
    print('Ruta de Wokwi conservada:',m[1])

if __name__=='__main__':main()
