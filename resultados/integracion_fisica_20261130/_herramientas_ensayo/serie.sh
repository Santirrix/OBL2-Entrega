#!/bin/bash
# Serie física 0.12.9 del 30/11: misma lista que la repetición del 27/11 con 0.12.7.
PY=/d/Biomed/.venv_obl2/Scripts/python.exe
H=_herramientas_ensayo
set -x
$PY -X utf8 $H/corrida.py --nombre pf04_sano300 --escenario sano --duracion 300 --nota "PF-04 sano 300 s, 0.12.9 perfil sano"
$PY -X utf8 $H/fw.py --caso sdra --salida _firmware
$PY -X utf8 $H/corrida.py --nombre pf04_sdra300 --escenario sdra --duracion 300 --nota "PF-04 SDRA 300 s, 0.12.9 perfil sdra"
$PY -X utf8 $H/fw.py --caso epoc --salida _firmware
$PY -X utf8 $H/corrida.py --nombre pf04_epoc300 --escenario epoc --duracion 300 --nota "PF-04 EPOC 300 s, 0.12.9 perfil epoc"
$PY -X utf8 $H/corrida.py --nombre epoc120_fuga --escenario epoc --duracion 120 --evento fuga@40 --evento fin_evento@80 --nota "EPOC 120 s fuga@40 fin@80, 0.12.9"
$PY -X utf8 $H/fw.py --caso sano --watchdog --salida _firmware
$PY -X utf8 $H/corrida.py --nombre pf06_watchdog --escenario sano --duracion 30 --nota "PF-06 watchdog, 0.12.9 con ENSAYO_BLOQUEO_WATCHDOG"
$PY -X utf8 $H/fw.py --caso sano --salida _firmware/post_watchdog
$PY -X utf8 $H/corrida.py --nombre pf06_post_watchdog_sano30 --escenario sano --duracion 30 --nota "firmware normal tras PF-06"
echo SERIE_TERMINADA
