"""Pruebas de guardar una carga de ventas en la base de datos.

Se escribieron antes de app/cargas.py. Usan una base en memoria con el
catálogo inventado real (100 platos), nunca sushi.db.

Contrato que fijan:

    guardar_carga(conexion, resultado, usuario, ahora=None) -> dict
        claves: carga_id, guardadas, repetidas, avisos, incompleta
    purgar_ventas_antiguas(conexion, hoy, dias=90) -> int (filas borradas)
    jornada_de(fecha_hora) -> date   (el día cambia a las 05:00)
"""
import sqlite3
from datetime import date, datetime

import pytest

from app import ventas as modulo_ventas
from app.cargas import guardar_carga, jornada_de, purgar_ventas_antiguas
from app.catalogo import cargar_catalogo
from app.db import crear_tablas
from app.ventas import ErrorArchivo, Resultado, leer_ventas
from tests.unit.test_subida_ventas import excel, fila_ok

AHORA = datetime(2026, 12, 21, 23, 0, 0)


@pytest.fixture
def bd():
    conexion = sqlite3.connect(":memory:")
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    crear_tablas(conexion)
    conexion.execute("INSERT INTO sucursal (nombre, enfoque) VALUES ('Local Centro', 'sala')")
    conexion.execute("INSERT INTO sucursal (nombre, enfoque) VALUES ('Local Costanera', 'delivery')")
    for nombre, rol, suc in [
        ("encargado.centro", "encargado", 1),
        ("encargado.costanera", "encargado", 2),
        ("supervisor", "supervisor", None),
    ]:
        conexion.execute(
            "INSERT INTO usuario (nombre_usuario, clave_hash, rol, sucursal_id) VALUES (?, 'x', ?, ?)",
            (nombre, rol, suc),
        )
    cargar_catalogo(conexion)
    conexion.commit()
    yield conexion
    conexion.close()


def usuario(bd, nombre):
    return bd.execute("SELECT * FROM usuario WHERE nombre_usuario = ?", (nombre,)).fetchone()


def venta(**cambios):
    return fila_ok(**{"Sucursal": "Local Centro", **cambios})


def subir(bd, filas, quien="encargado.centro", ahora=AHORA):
    resultado = leer_ventas(excel(filas))
    return guardar_carga(bd, resultado, usuario(bd, quien), ahora=ahora)


def cuantas(bd, tabla):
    return bd.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]


# --- Qué se guarda y dónde ------------------------------------------------

def test_guarda_las_ventas_en_la_sucursal_del_encargado(bd):
    r = subir(bd, [venta(), venta(SKU="P05")])
    assert r["guardadas"] == 2
    filas = bd.execute("SELECT sucursal_id, carga_id FROM venta").fetchall()
    assert [f["sucursal_id"] for f in filas] == [1, 1]
    assert {f["carga_id"] for f in filas} == {r["carga_id"]}


def test_la_carga_registra_quien_subio(bd):
    r = subir(bd, [venta()])
    carga = bd.execute("SELECT * FROM carga WHERE id = ?", (r["carga_id"],)).fetchone()
    assert carga["usuario_id"] == usuario(bd, "encargado.centro")["id"]
    assert carga["lineas_guardadas"] == 1


def test_un_encargado_no_guarda_filas_de_otra_sucursal(bd):
    filas = [venta(), venta(**{"Sucursal": "Local Costanera", "Numero del documento": 2})]
    r = subir(bd, filas)
    assert r["guardadas"] == 1
    assert r["avisos"] == 1
    assert {f["sucursal_id"] for f in bd.execute("SELECT sucursal_id FROM venta")} == {1}


def test_el_supervisor_guarda_todas_las_sucursales(bd):
    filas = [venta(), venta(**{"Sucursal": "Local Costanera", "Numero del documento": 2})]
    r = subir(bd, filas, quien="supervisor")
    assert r["guardadas"] == 2
    sucursales = {f["sucursal_id"] for f in bd.execute("SELECT sucursal_id FROM venta")}
    assert sucursales == {1, 2}


def test_una_sucursal_que_no_existe_se_avisa_y_no_se_guarda(bd):
    r = subir(bd, [venta(**{"Sucursal": "Local Fantasma"})], quien="supervisor")
    assert r["guardadas"] == 0
    assert r["avisos"] == 1


# --- Plato no reconocido (opción A) ---------------------------------------

def test_plato_no_reconocido_guarda_el_resto_y_marca_el_dia_incompleto(bd):
    r = subir(bd, [venta(), venta(SKU="XYZ-999", **{"Numero del documento": 2})])
    assert r["guardadas"] == 1
    assert r["incompleta"] is True
    aviso = bd.execute("SELECT motivo FROM carga_aviso").fetchone()["motivo"]
    assert "XYZ-999" in aviso


def test_sin_platos_desconocidos_la_carga_no_queda_incompleta(bd):
    r = subir(bd, [venta()])
    assert r["incompleta"] is False


def test_las_filas_rechazadas_al_leer_tambien_quedan_como_avisos_con_su_fila(bd):
    r = subir(bd, [venta(), venta(Cantidad=0)])
    assert r["guardadas"] == 1
    aviso = bd.execute("SELECT fila, motivo FROM carga_aviso").fetchone()
    assert aviso["fila"] == 3
    assert "cantidad" in aviso["motivo"].lower()


# --- No duplicar ----------------------------------------------------------

def test_subir_dos_veces_el_mismo_archivo_no_duplica_ventas(bd):
    filas = [venta(), venta(SKU="P05")]
    subir(bd, filas)
    r = subir(bd, filas)
    assert r["guardadas"] == 0
    assert r["repetidas"] == 2
    assert cuantas(bd, "venta") == 2


def test_misma_boleta_en_dos_sucursales_son_ventas_distintas(bd):
    filas = [venta(), venta(**{"Sucursal": "Local Costanera"})]
    subir(bd, filas, quien="supervisor")
    assert cuantas(bd, "venta") == 2


# --- Jornada: el día cambia a las 05:00 ----------------------------------

@pytest.mark.parametrize(
    "fecha_hora, jornada",
    [
        (datetime(2026, 12, 21, 4, 59, 59), date(2026, 12, 20)),
        (datetime(2026, 12, 21, 5, 0, 0), date(2026, 12, 21)),
        (datetime(2026, 12, 21, 23, 59, 59), date(2026, 12, 21)),
        (datetime(2026, 12, 21, 0, 0, 0), date(2026, 12, 20)),
    ],
)
def test_jornada_con_corte_a_las_5(fecha_hora, jornada):
    assert jornada_de(fecha_hora) == jornada


def test_la_venta_guarda_su_jornada(bd):
    subir(bd, [venta(**{"Fecha y Hora Venta": "21/12/2026 02:30:00"})])
    assert bd.execute("SELECT jornada FROM venta").fetchone()["jornada"] == "2026-12-20"


# --- Resumen diario de consumo -------------------------------------------

def consumo_del_dia(bd, jornada="2026-12-20", sucursal=1):
    filas = bd.execute(
        "SELECT insumo_id, cantidad FROM consumo_diario WHERE jornada = ? AND sucursal_id = ?",
        (jornada, sucursal),
    ).fetchall()
    return {f["insumo_id"]: f["cantidad"] for f in filas}


def test_el_consumo_diario_suma_cantidad_por_receta(bd):
    # 3 porciones de camarones apanados (P02) = 3 x 200 g = 600 g de I08 y 120 ml de I13
    subir(bd, [venta(Cantidad=3)])
    assert consumo_del_dia(bd) == {"I08": 600.0, "I13": 120.0}


def test_repetir_la_carga_no_cambia_el_consumo_diario(bd):
    filas = [venta(Cantidad=3)]
    subir(bd, filas)
    subir(bd, filas)
    assert consumo_del_dia(bd) == {"I08": 600.0, "I13": 120.0}


def test_una_boleta_nueva_del_mismo_dia_suma_al_consumo(bd):
    subir(bd, [venta(Cantidad=3)])
    subir(bd, [venta(Cantidad=1, **{"Numero del documento": 2})])
    assert consumo_del_dia(bd) == {"I08": 800.0, "I13": 160.0}


def test_el_consumo_se_separa_por_sucursal(bd):
    filas = [venta(), venta(**{"Sucursal": "Local Costanera", "Cantidad": 2})]
    subir(bd, filas, quien="supervisor")
    assert consumo_del_dia(bd, sucursal=1)["I08"] == 200.0
    assert consumo_del_dia(bd, sucursal=2)["I08"] == 400.0


# --- Retención: el detalle dura 90 días, el resumen se queda -------------

def test_el_detalle_de_mas_de_90_dias_se_borra_y_el_resumen_se_queda(bd):
    subir(bd, [venta(**{"Fecha y Hora Venta": "20/12/2026 21:00:00"})])
    borradas = purgar_ventas_antiguas(bd, hoy=date(2027, 3, 25))
    assert borradas == 1
    assert cuantas(bd, "venta") == 0
    assert consumo_del_dia(bd, jornada="2026-12-20") != {}


def test_el_dia_90_todavia_se_conserva(bd):
    subir(bd, [venta(**{"Fecha y Hora Venta": "20/12/2026 21:00:00"})])
    assert purgar_ventas_antiguas(bd, hoy=date(2027, 3, 20)) == 0
    assert purgar_ventas_antiguas(bd, hoy=date(2027, 3, 21)) == 1


def test_una_venta_de_mas_de_90_dias_no_se_carga(bd):
    r = subir(bd, [venta(**{"Fecha y Hora Venta": "01/01/2026 21:00:00"})])
    assert r["guardadas"] == 0
    assert r["avisos"] == 1


# --- Límites del archivo (la subida no puede colapsar el sistema) --------

def test_archivo_mas_grande_que_el_tope_se_rechaza(bd, monkeypatch):
    monkeypatch.setattr(modulo_ventas, "MAX_BYTES", 100)
    with pytest.raises(ErrorArchivo):
        leer_ventas(excel([venta()]))


def test_archivo_con_mas_filas_que_el_tope_se_rechaza(bd, monkeypatch):
    monkeypatch.setattr(modulo_ventas, "MAX_FILAS", 3)
    filas = [venta(**{"Numero del documento": n}) for n in range(10)]
    with pytest.raises(ErrorArchivo):
        leer_ventas(excel(filas))


def test_archivo_que_al_descomprimirse_pasa_el_tope_se_rechaza(bd, monkeypatch):
    # Un xlsx es un zip: uno chico puede descomprimirse en gigas.
    monkeypatch.setattr(modulo_ventas, "MAX_DESCOMPRIMIDO", 500)
    with pytest.raises(ErrorArchivo):
        leer_ventas(excel([venta()]))


def test_guarda_en_lotes_sin_perder_filas(bd, monkeypatch):
    monkeypatch.setattr("app.cargas.TAMANO_LOTE", 2)
    filas = [venta(**{"Numero del documento": n}) for n in range(7)]
    r = subir(bd, filas)
    assert r["guardadas"] == 7
    assert cuantas(bd, "venta") == 7


def test_la_carga_vacia_no_rompe(bd):
    r = guardar_carga(bd, Resultado(), usuario(bd, "encargado.centro"), ahora=AHORA)
    assert r["guardadas"] == 0
