"""HEX/perfiles: rechazar archivos incorrectos y conservar rutas y parametros previos."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(RAIZ/'calibracion'))
from instalar_hex_banco import leer_hex


def registro(addr,tipo,datos):
    b=bytes([len(datos),addr>>8,addr&255,tipo])+datos
    return ':'+(b+bytes([-sum(b)&255])).hex().upper()+'\n'


class HerramientasTest(unittest.TestCase):
    def test_hex_checksum_fin_y_limite(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'f.hex'
            f.write_text(registro(0,0,b'abc')+registro(0,1,b''))
            self.assertEqual(leer_hex(f),b'abc')
            f.write_text(registro(0,0,b'abc'))
            with self.assertRaises(ValueError):leer_hex(f)
            f.write_text(':0300000061626300\n'+registro(0,1,b''))
            with self.assertRaises(ValueError):leer_hex(f)
            f.write_text(registro(32256,0,b'a')+registro(0,1,b''))
            with self.assertRaises(ValueError):leer_hex(f)

    def test_instalar_rechaza_clinico_y_viejo_conserva_toml(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo=Path(tmp)/'repo con espacios';fw=repo/'firmware/firmware_base';fw.mkdir(parents=True)
            h=fw/'configuracion.h';h.write_text('#define MODO_INGENIERIA 1\n#define VERSION_CLINICA "0.12.2-paw"\n');os.utime(h,(1,1))
            sim=repo/'firmware/simulacion';sim.mkdir()
            toml=sim/'wokwi.toml';toml.write_text('[wokwi]\nfirmware = "build/ruta-original.hex"\nelf="otro.elf"\n')
            original=toml.read_bytes();destino=sim/'build/ruta-original.hex';destino.parent.mkdir();destino.write_bytes(b'conservar')
            hexfile=fw/'exportado.hex'
            cmd=[sys.executable,RAIZ/'calibracion/instalar_hex_banco.py','--repo',repo,'--hex',hexfile]
            for contenido in (b'0.12.1-twi',b'0.12.2-paw CLINICO_10MS'):
                hexfile.write_text(registro(0,0,contenido)+registro(0,1,b''))
                self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
                self.assertEqual(destino.read_bytes(),b'conservar')
            hexfile.write_text(registro(0,0,b'0.12.2-paw')+registro(0,1,b''))
            subprocess.run(cmd,capture_output=True,check=True)
            self.assertEqual(destino.read_bytes(),hexfile.read_bytes())
            self.assertEqual(toml.read_bytes(),original)

    def test_perfiles_restauran_y_no_reemplazan_respaldo(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo=Path(tmp);fw=repo/'firmware/firmware_base';fw.mkdir(parents=True)
            cal=repo/'calibracion';cal.mkdir();sim=repo/'firmware/simulacion';sim.mkdir()
            for n in ('configuracion.h','configuracion.cpp'):
                shutil.copyfile(RAIZ/'firmware/firmware_base'/n,fw/n)
            shutil.copyfile(RAIZ/'calibracion/preparar_clinico.py',cal/'preparar_clinico.py')
            toml=sim/'wokwi.toml';toml.write_bytes(b'rutas originales\n')
            cpp=(fw/'configuracion.cpp').read_text()
            cmd=[sys.executable,RAIZ/'calibracion/preparar_desconexion.py','--repo',repo]
            subprocess.run(cmd+['--perfil','banco','--escenario','epoc'],capture_output=True,check=True)
            backup=(cal/'parametros_antes_paw0122.json').read_bytes()
            subprocess.run(cmd+['--perfil','banco','--escenario','sdra'],capture_output=True,check=True)
            self.assertEqual((cal/'parametros_antes_paw0122.json').read_bytes(),backup)
            subprocess.run(cmd+['--perfil','clinico'],capture_output=True,check=True)
            self.assertEqual((fw/'configuracion.cpp').read_text(),cpp)
            self.assertEqual(toml.read_bytes(),b'rutas originales\n')


if __name__=='__main__':unittest.main()
