"""Pruebas del panel de consumo (v0.2): los datos y la página /panel.

Se escribieron antes de app/paneles.py y de la página.

Contrato:
    formatear_cantidad(cantidad, unidad) -> (valor, medida)   texto para mostrar
    consumo_del_dia(conexion, sucursal_id, jornada) -> {1: [...], 2: [...], 3: [...]}
    jornadas_disponibles(conexion, sucursal_id) -> lista de 'AAAA-MM-DD', la más nueva primero
    ultimas_cargas(conexion, sucursal_id=None, limite=10) -> lista de cargas
    GET /panel?sucursal=<id>&jornada=<fecha>
"""
from datetime import datetime, timedelta

import pytest

from app import db as modulo_db
from app.paneles import (
    consumo_del_dia,
    formatear_cantidad,
    jornadas_disponibles,
    ultimas_cargas,
)
from tests.unit.test_ruta_cargas import entrar, subir, venta
from tests.unit.test_subida_ventas import excel

AYER = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")


# --- Texto de las cantidades ---------------------------------------------

@pytest.mark.parametrize(
    "cantidad, unidad, esperado",
    [
        (0, "g", ("0", "g")),
        (840, "g", ("840", "g")),
        (999, "g", ("999", "g")),
        (1000, "g", ("1", "kg")),
        (8400, "g", ("8,4", "kg")),
        (1234567, "g", ("1.234,6", "kg")),
        (120, "ml", ("120", "ml")),
        (2500, "ml", ("2,5", "L")),
        (30, "un", ("30", "un")),
        (30.0, "un", ("30", "un")),
        (2.5, "un", ("2,5", "un")),
    ],
)
def test_formatear_cantidad(cantidad, unidad, esperado):
    assert formatear_cantidad(cantidad, unidad) == esperado


@pytest.mark.parametrize(
    "cantidad, por_paquete, esperado",
    [
        (0, 50, ("0", "paq")),
        (10, 50, ("0,2", "paq")),
        (25, 50, ("0,5", "paq")),
        (50, 50, ("1", "paq")),
        (130, 50, ("2,6", "paq")),
        (5000, 50, ("100", "paq")),
    ],
)
def test_un_insumo_con_paquete_se_muestra_en_paquetes(cantidad, por_paquete, esperado):
    # el alga nori se gasta en hojas pero se cuenta en paquetes de 50
    assert formatear_cantidad(cantidad, "un", por_paquete) == esperado


# --- Datos del panel -----------------------------------------------------

@pytest.fixture
def bd(cliente):
    conexion = modulo_db.conectar()
    yield conexion
    conexion.close()


def cargar(cliente, filas, quien="encargado"):
    entrar(cliente, quien)
    assert subir(cliente, excel(filas)).status_code == 200


def test_el_consumo_se_agrupa_por_prioridad_e_incluye_los_insumos_sin_consumo(cliente, bd):
    cargar(cliente, [venta(Cantidad=3)])  # 3 porciones: I08 (prioridad 3, en gramos) y I13 (prioridad 2)
    grupos = consumo_del_dia(bd, 1, AYER)
    assert set(grupos) == {1, 2, 3}
    en_catalogo = bd.execute("SELECT COUNT(*) FROM insumo WHERE prioridad = 1").fetchone()[0]
    assert len(grupos[1]) == en_catalogo  # todos los de prioridad 1, aunque no se hayan gastado
    por_id = {i["id"]: i for g in grupos.values() for i in g}
    assert por_id["I08"]["cantidad"] == 600
    assert por_id["I13"]["cantidad"] == 120
    assert por_id["I03"]["cantidad"] == 0  # salmón procesado: no se usó


def test_dentro_de_cada_grupo_van_primero_los_que_mas_se_gastaron(cliente, bd):
    cargar(cliente, [venta(SKU="P35", Cantidad=3), venta(SKU="P02", Cantidad=1)])
    for grupo in consumo_del_dia(bd, 1, AYER).values():
        cantidades = [i["cantidad"] for i in grupo]
        assert cantidades == sorted(cantidades, reverse=True)


def test_cada_insumo_trae_su_texto_para_mostrar(cliente, bd):
    cargar(cliente, [venta(SKU="P35", Cantidad=10)])  # 10 x 120 g de arroz = 1.200 g
    grupos = consumo_del_dia(bd, 1, AYER)
    arroz = next(i for g in grupos.values() for i in g if i["id"] == "I01")
    assert (arroz["valor"], arroz["medida"]) == ("1,2", "kg")


def test_el_consumo_es_solo_de_la_sucursal_pedida(cliente, bd):
    cargar(cliente, [venta(Cantidad=3)])
    por_id = {i["id"]: i for g in consumo_del_dia(bd, 2, AYER).values() for i in g}
    assert por_id["I08"]["cantidad"] == 0


def test_jornadas_disponibles_de_mas_nueva_a_mas_vieja(cliente, bd):
    antes = (datetime.now() - timedelta(days=3)).strftime("%d/%m/%Y") + " 21:00:00"
    cargar(cliente, [venta(), venta(**{"Fecha y Hora Venta": antes, "Numero del documento": 2})])
    jornadas = jornadas_disponibles(bd, 1)
    assert jornadas[0] == AYER
    assert len(jornadas) == 2 and jornadas == sorted(jornadas, reverse=True)
    assert jornadas_disponibles(bd, 2) == []


def test_ultimas_cargas_dice_quien_subio(cliente, bd):
    cargar(cliente, [venta()])
    cargas = ultimas_cargas(bd)
    assert cargas[0]["nombre_usuario"] == "encargado"
    assert cargas[0]["lineas_guardadas"] == 1


def test_ultimas_cargas_de_una_sucursal_no_incluye_las_de_otra(cliente, bd):
    cargar(cliente, [venta()])
    assert len(ultimas_cargas(bd, sucursal_id=1)) == 1
    assert ultimas_cargas(bd, sucursal_id=2) == []


# --- Página /panel -------------------------------------------------------

def test_sin_sesion_el_panel_lleva_al_login(cliente):
    r = cliente.get("/panel", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/login"


def test_sin_ventas_el_panel_lo_dice(cliente):
    entrar(cliente, "trabajador")
    r = cliente.get("/panel")
    assert r.status_code == 200
    assert "Todavía no hay ventas cargadas" in r.text


def test_el_trabajador_ve_el_consumo_de_su_sucursal(cliente):
    cargar(cliente, [venta(Cantidad=3)])
    entrar(cliente, "trabajador")
    r = cliente.get("/panel")
    assert r.status_code == 200
    assert "Salsa agridulce" in r.text and "120" in r.text
    assert "Camarón apanado" in r.text


def test_el_trabajador_no_ve_el_enlace_de_subir_ni_las_cargas(cliente):
    cargar(cliente, [venta()])
    entrar(cliente, "trabajador")
    r = cliente.get("/panel")
    assert "/subir" not in r.text
    assert "Quién subió" not in r.text


def test_el_trabajador_no_puede_pedir_otra_sucursal(cliente):
    entrar(cliente, "trabajador")
    assert cliente.get("/panel?sucursal=2").status_code == 403


def test_el_encargado_ve_el_enlace_de_subir_y_su_ultima_carga(cliente):
    cargar(cliente, [venta()])
    r = cliente.get("/panel")
    assert "/subir" in r.text
    assert "Última carga" in r.text


def test_el_panel_avisa_si_la_ultima_carga_quedo_incompleta(cliente):
    cargar(cliente, [venta(), venta(SKU="XYZ-999", **{"Numero del documento": 2})])
    r = cliente.get("/panel")
    assert "incompleto" in r.text


def test_el_supervisor_elige_sucursal_y_ve_quien_subio_cada_carga(cliente):
    cargar(cliente, [venta()])
    entrar(cliente, "supervisor")
    r = cliente.get("/panel?sucursal=2")
    assert r.status_code == 200
    assert "Local Costanera" in r.text and "Local Centro" in r.text  # el selector
    assert "Quién subió" in r.text
    assert "encargado" in r.text


def test_una_fecha_invalida_responde_400(cliente):
    entrar(cliente, "trabajador")
    assert cliente.get("/panel?jornada=ayer").status_code == 400


def test_se_puede_pedir_una_jornada_concreta(cliente):
    cargar(cliente, [venta(Cantidad=3)])
    entrar(cliente, "trabajador")
    assert cliente.get(f"/panel?jornada={AYER}").status_code == 200


# --- Unidades y paquetes del catálogo --------------------------------------

def test_el_camaron_apanado_se_mide_en_gramos(bd):
    # las bolsas no traen un número exacto de camarones: se trabaja por peso
    assert bd.execute("SELECT unidad FROM insumo WHERE id = 'I08'").fetchone()[0] == "g"


def test_el_camaron_cocido_tambien_se_mide_en_gramos(bd):
    assert bd.execute("SELECT unidad FROM insumo WHERE id = 'I25'").fetchone()[0] == "g"


def test_el_alga_nori_se_gasta_en_hojas_y_se_cuenta_en_paquetes_de_50(bd):
    fila = bd.execute("SELECT unidad, por_paquete FROM insumo WHERE id = 'I02'").fetchone()
    assert (fila["unidad"], fila["por_paquete"]) == ("un", 50)
    assert bd.execute("SELECT COUNT(*) FROM insumo WHERE por_paquete IS NOT NULL").fetchone()[0] == 1


def test_el_panel_muestra_el_nori_en_paquetes(cliente, bd):
    cargar(cliente, [venta(SKU="P24", Cantidad=10)])  # cada roll lleva 1 hoja: 10 hojas
    por_id = {i["id"]: i for g in consumo_del_dia(bd, 1, AYER).values() for i in g}
    assert por_id["I02"]["cantidad"] == 10  # la cantidad sigue en hojas
    assert (por_id["I02"]["valor"], por_id["I02"]["medida"]) == ("0,2", "paq")

