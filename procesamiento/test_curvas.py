import csv
import json
from pathlib import Path

from curvas import COLUMNAS_CICLOS, COLUMNAS_CURVAS, FRECUENCIA_HZ, RegistroCurvas

T = {"tick": 1520, "paw_x10": 152, "flujo_x10": -315, "vol_ml": 210, "fase": "E"}
R = {"tick": 1650, "ppico_x10": 312, "pmeseta_x10": None, "peep_x10": 80, "vti_ml": 418, "vte_ml": None,
     "fr_x10": 200, "fio2_pct": 59}  # fmt: skip


def filas(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_curvas_en_unidades_de_pantalla_con_su_descripcion(tmp_path: Path) -> None:
    reg = RegistroCurvas(tmp_path, "2026-11-26_120000")
    assert reg.muestra(T) == {"tick": 1520, "t_s": 15.2, "paw_cmh2o": 15.2, "flujo_lmin": -31.5, "vol_ml": 210,
                              "fase": "E"}  # fmt: skip
    reg.cerrar()
    (fila,) = filas(tmp_path / "curvas_2026-11-26_120000.csv")
    assert tuple(fila) == COLUMNAS_CURVAS
    assert (fila["tick"], fila["paw_cmh2o"], fila["flujo_lmin"], fila["fase"]) == ("1520", "15.2", "-31.5", "E")
    descripcion = json.loads((tmp_path / "curvas_2026-11-26_120000.json").read_text(encoding="utf-8"))
    assert descripcion["frecuencia_hz"] == FRECUENCIA_HZ == 25
    assert descripcion["curvas"]["columnas"] == list(COLUMNAS_CURVAS)
    assert set(COLUMNAS_CURVAS + COLUMNAS_CICLOS) - {"fecha"} <= set(descripcion["unidades"])


def test_ciclo_no_disponible_queda_vacio_nunca_cero(tmp_path: Path) -> None:
    reg = RegistroCurvas(tmp_path, "s")
    reg.ciclo(R)
    reg.cerrar()
    (fila,) = filas(tmp_path / "ciclos_s.csv")
    assert (fila["ppico_cmh2o"], fila["pmeseta_cmh2o"], fila["vte_ml"], fila["fr_rpm"]) == ("31.2", "", "", "20.0")


def test_cerrado_no_escribe_y_al_reabrir_sigue_sin_repetir_el_encabezado(tmp_path: Path) -> None:
    """El apagado suave cierra los archivos antes del corte; si se cancela, se sigue en los mismos."""
    reg = RegistroCurvas(tmp_path, "s")
    reg.muestra(T)
    reg.cerrar()
    reg.cerrar()  # dos veces no falla
    reg.muestra(T | {"tick": 1524})  # llega con el registro cerrado: no se escribe
    reg.reabrir()
    reg.muestra(T | {"tick": 1528})
    reg.cerrar()
    assert [f["tick"] for f in filas(tmp_path / "curvas_s.csv")] == ["1520", "1528"]
