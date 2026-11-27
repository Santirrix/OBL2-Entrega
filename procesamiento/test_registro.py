import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import protocolo  # noqa: F401  (agrega la carpeta del banco al path)
from registro import Registro


def comparar(banco: Path, log: Path) -> int:
    """Corre la prueba de integración oficial del banco (comparar_logs.py)."""
    import comparar_logs  # está en la carpeta del banco, que agrega protocolo

    return comparar_logs.main(["--banco", str(banco), "--procesamiento", str(log)])


L_ACTIVA = {"tick": 1200, "codigo": "PAW_BAJA", "prioridad": "A", "estado": 1, "valor": 20, "limite": 120}
L_RESUELTA = L_ACTIVA | {"tick": 1500, "estado": 0}
P = {"tick": 0, "vt_ml": 400, "fr_x10": 200, "ie_x10": 20, "peep_x10": 150, "plim_x10": 350, "fio2_pct": 100}


def filas(ruta: Path) -> list[dict[str, object]]:
    return [json.loads(x) for x in ruta.read_text(encoding="utf-8").splitlines()]


def banco_con(tmp_path: Path, rx: list[tuple[datetime, str, dict[str, object]]]) -> Path:
    """Registro del banco con las tramas que mandó el control (solo lo que lee comparar_logs)."""
    ruta = tmp_path / "banco.jsonl"
    lineas = [
        json.dumps({"tipo": "rx", "fecha": f.isoformat(timespec="milliseconds"), "trama": t, "campos": c})
        for f, t, c in rx
    ]
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    return ruta


def sesion(tmp_path: Path, tick_alarma: int = 1200) -> tuple[Path, datetime]:
    """Una sesión: alarma que se activa y se resuelve, y un cambio de Vt. Devuelve el log y la fecha del cambio."""
    reg = Registro(tmp_path / "registros", usuario="mateo")
    reg.alarma(L_ACTIVA | {"tick": tick_alarma})
    reg.cambio_parametro(1300, {"vt_ml": [400, 450]})
    reg.alarma(L_RESUELTA)
    reg.cerrar()
    cambio = next(f for f in filas(reg.ruta) if f["codigo"] == "CAMBIO_PARAMETRO")
    return reg.ruta, datetime.fromisoformat(str(cambio["fecha"]))


def test_formato_de_cada_fila(tmp_path: Path) -> None:
    ruta, _ = sesion(tmp_path)
    log = filas(ruta)
    import comparar_logs

    assert all(set(f) == comparar_logs.CAMPOS_OBLIGATORIOS for f in log)
    assert [f["codigo"] for f in log] == ["INICIO_SESION", "PAW_BAJA", "CAMBIO_PARAMETRO", "PAW_BAJA", "FIN_SESION"]
    assert [f["estado"] for f in log if f["tipo"] == "alarma"] == ["activa", "resuelta"]
    assert log[1]["tick"] == 1200 and log[1]["usuario"] is None  # usuario solo en las acciones del usuario
    cambio = log[2]
    assert (cambio["origen"], cambio["tipo"], cambio["usuario"]) == ("procesamiento", "usuario", "mateo")
    assert all(f["origen"] in ("control", "procesamiento") for f in log)  # manual del banco, sección 9.1
    assert all(f["tipo"] in ("usuario", "alarma", "tecnico") for f in log)


def test_pasa_la_prueba_de_integracion_del_banco(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ruta, cuando = sesion(tmp_path)
    banco = banco_con(
        tmp_path,
        [
            (cuando - timedelta(seconds=10), "P", P),
            (cuando - timedelta(seconds=1), "L", L_ACTIVA),
            (cuando + timedelta(seconds=0.5), "P", P | {"tick": 1310, "vt_ml": 450}),  # el control aplicó el cambio
            (cuando + timedelta(seconds=1), "L", L_RESUELTA),
        ],
    )
    assert comparar(banco, ruta) == 0
    assert "Registradas correctamente: 2" in capsys.readouterr().out


def test_el_cambio_lleva_la_fecha_del_pedido_aunque_la_k_llegue_despues_de_la_p(tmp_path: Path) -> None:
    """En la RPi la UART se lee cada 20 ms: cuando llega la K, el banco ya tiene la P con el cambio aplicado."""
    pedido = datetime.now() - timedelta(seconds=5)
    reg = Registro(tmp_path / "registros", usuario="mateo")
    reg.cambio_parametro(1300, {"vt_ml": [400, 450]}, fecha=pedido)  # se escribe al confirmarse (ahora)
    reg.cerrar()
    cambio = next(f for f in filas(reg.ruta) if f["codigo"] == "CAMBIO_PARAMETRO")
    assert cambio["fecha"] == pedido.isoformat(timespec="milliseconds")
    banco = banco_con(
        tmp_path,
        [
            (pedido - timedelta(seconds=10), "P", P),
            (pedido + timedelta(seconds=0.03), "P", P | {"tick": 1303, "vt_ml": 450}),  # antes que la K a la RPi
        ],
    )
    assert comparar(banco, reg.ruta) == 0


def test_la_prueba_detecta_una_alarma_con_otro_tick(tmp_path: Path) -> None:
    ruta, cuando = sesion(tmp_path, tick_alarma=1210)
    banco = banco_con(tmp_path, [(cuando, "L", L_ACTIVA), (cuando, "L", L_RESUELTA)])
    assert comparar(banco, ruta) == 1


def test_evento_del_control(tmp_path: Path) -> None:
    reg = Registro(tmp_path, usuario="mateo")
    reg.evento({"tick": 0, "codigo": "REINICIO", "texto": "inicio firmware"})
    reg.cerrar()
    evento = filas(reg.ruta)[1]
    assert (evento["tipo"], evento["codigo"], evento["detalle"]) == ("tecnico", "REINICIO", "inicio firmware")


def test_cerrar_dos_veces_deja_un_solo_fin_de_sesion(tmp_path: Path) -> None:
    reg = Registro(tmp_path, "mateo")
    reg.cerrar()
    reg.cerrar()  # la ventana puede cerrarse más de una vez: no tiene que fallar
    assert [f["codigo"] for f in filas(reg.ruta)].count("FIN_SESION") == 1


def test_cerrado_no_escribe_y_al_reabrir_sigue_en_el_mismo_archivo(tmp_path: Path) -> None:
    """Para el apagado: se cierra antes de pedir la Q; si cierran el interruptor, se sigue en el mismo log."""
    r = Registro(tmp_path, "ana")
    r.cerrar()
    assert r.cerrado
    r.escribir(10, "control", "tecnico", "ESTADO_EQUIPO")  # una trama que llega con el registro cerrado: no falla
    r.reabrir()
    assert not r.cerrado
    r.escribir(11, "procesamiento", "tecnico", "APAGADO_CANCELADO")
    r.cerrar()
    filas = [json.loads(x)["codigo"] for x in r.ruta.read_text(encoding="utf-8").splitlines()]
    assert filas == ["INICIO_SESION", "FIN_SESION", "REGISTRO_REABIERTO", "APAGADO_CANCELADO", "FIN_SESION"]
    assert list(tmp_path.iterdir()) == [r.ruta]


@pytest.mark.parametrize(
    ("origen", "tipo"), [("pantalla", "usuario"), ("control", "evento"), ("procesamiento", "sistema")]
)
def test_rechaza_origen_o_tipo_fuera_del_manual(tmp_path: Path, origen: str, tipo: str) -> None:
    reg = Registro(tmp_path, "mateo")
    with pytest.raises(ValueError, match="manual"):
        reg.escribir(1, origen, tipo, "CUALQUIERA")
    reg.cerrar()
