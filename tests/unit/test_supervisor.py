"""Pruebas de la pantalla del supervisor: GET /supervisor ("Todas las sucursales").

Se escribieron antes del código (app/todas_sucursales.py).

Contrato:
    GET /supervisor?jornada=AAAA-MM-DD
      sin sesión -> 303 a /login · cualquier otro rol que no sea supervisor -> 403
      jornada con formato malo -> 400 · sin jornada -> el día más reciente con ventas
    panorama(conexion, jornada, ahora=None) -> lista con una entrada por sucursal:
      id, nombre, enfoque, estado ("cargadas" | "incompleta" | "sin_ventas"),
      usuario, hora, lineas, falta_ayer, areas = [{area, nombre, insumos}]
    jornadas_con_ventas(conexion) -> días con consumo en cualquier sucursal, el más nuevo primero
"""
from datetime import datetime, timedelta

import pytest

from app import db as modulo_db
from app.todas_sucursales import jornadas_con_ventas, panorama
from tests.unit.test_ruta_cargas import entrar, subir, venta
from tests.unit.test_subida_ventas import excel

AYER = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
HACE_3 = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
MOJITO = "P84"   # trago: menta (I88) y jarabe de goma (I42), prioridad 1 de la barra
SASHIMI = "P12"  # comida: salmón (I03), prioridad 1 de la cocina


def cargar(cliente, filas, quien="supervisor"):
    entrar(cliente, quien)
    r = subir(cliente, excel(filas))
    assert r.status_code == 200, r.text
    return r.json()


def v(sucursal, sku, n, cantidad=1, **mas):
    return venta(**{"Sucursal": sucursal, "SKU": sku, "Numero del documento": n,
                    "Cantidad": cantidad, **mas})


def ejemplo(cliente):
    """Centro: 2 mojitos y 1 sashimi. Costanera: 3 mojitos y 2 sashimis."""
    cargar(cliente, [
        v("Local Centro", MOJITO, 1, 2), v("Local Centro", SASHIMI, 2, 1),
        v("Local Costanera", MOJITO, 3, 3), v("Local Costanera", SASHIMI, 4, 2),
    ])


@pytest.fixture
def bd(cliente):
    conexion = modulo_db.conectar()
    yield conexion
    conexion.close()


def insumos(sucursal, area):
    bloque = next(a for a in sucursal["areas"] if a["area"] == area)
    return {i["nombre"]: i["cantidad"] for i in bloque["insumos"]}


def sucursal_de(datos, nombre):
    return next(s for s in datos if s["nombre"] == nombre)


# --- Acceso ---------------------------------------------------------------

def test_sin_sesion_va_al_login(cliente):
    r = cliente.get("/supervisor", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/login"


@pytest.mark.parametrize("rol", ["trabajador", "barra", "salon", "encargado"])
def test_los_otros_roles_reciben_403(cliente, rol):
    entrar(cliente, rol)
    assert cliente.get("/supervisor").status_code == 403


def test_el_supervisor_entra(cliente):
    entrar(cliente, "supervisor")
    assert cliente.get("/supervisor").status_code == 200


def test_jornada_con_formato_malo_da_400(cliente):
    entrar(cliente, "supervisor")
    assert cliente.get("/supervisor?jornada=ayer").status_code == 400


# --- Todas las sucursales y el selector de día ------------------------------

def test_muestra_todas_las_sucursales_aunque_no_haya_ventas(cliente):
    entrar(cliente, "supervisor")
    html = cliente.get("/supervisor").text
    assert "Todas las sucursales" in html
    assert "Local Centro" in html and "Local Costanera" in html
    assert "sala" in html and "delivery" in html  # el enfoque


def test_selector_lista_los_dias_con_ventas_en_cualquier_sucursal(cliente, bd):
    cargar(cliente, [v("Local Centro", MOJITO, 1),
                     v("Local Costanera", MOJITO, 2, **{"Fecha y Hora Venta": f"{HACE_3[8:10]}/{HACE_3[5:7]}/{HACE_3[:4]} 20:00:00"})])
    assert jornadas_con_ventas(bd) == [AYER, HACE_3]
    html = cliente.get("/supervisor").text
    assert f'value="{AYER}"' in html and f'value="{HACE_3}"' in html


def test_por_defecto_muestra_el_dia_mas_reciente(cliente):
    ejemplo(cliente)
    html = cliente.get("/supervisor").text
    assert f'value="{AYER}" selected' in html


# --- Los tres estados de las ventas ----------------------------------------

def test_estado_cargadas_con_usuario_y_lineas(cliente, bd):
    cargar(cliente, [v("Local Centro", MOJITO, 1), v("Local Centro", SASHIMI, 2)], quien="encargado")
    centro = sucursal_de(panorama(bd, AYER), "Local Centro")
    assert centro["estado"] == "cargadas"
    assert centro["usuario"] == "encargado"
    assert centro["lineas"] == 2
    assert len(centro["hora"]) == 5  # HH:MM
    entrar(cliente, "supervisor")
    html = cliente.get("/supervisor").text
    assert "Ventas cargadas" in html and "encargado" in html


def test_estado_incompleta_avisa_de_platos_fuera_del_catalogo(cliente, bd):
    cargar(cliente, [v("Local Centro", MOJITO, 1), v("Local Centro", "P999", 2)])
    centro = sucursal_de(panorama(bd, AYER), "Local Centro")
    assert centro["estado"] == "incompleta"
    html = cliente.get("/supervisor").text
    assert "Incompleta" in html
    assert "no están en el catálogo" in html


def test_la_ultima_carga_manda_si_ya_no_esta_incompleta(cliente, bd):
    cargar(cliente, [v("Local Centro", MOJITO, 1), v("Local Centro", "P999", 2)])
    cargar(cliente, [v("Local Centro", MOJITO, 1), v("Local Centro", SASHIMI, 5)])
    assert sucursal_de(panorama(bd, AYER), "Local Centro")["estado"] == "cargadas"


def test_estado_sin_ventas(cliente, bd):
    cargar(cliente, [v("Local Centro", MOJITO, 1)])
    costanera = sucursal_de(panorama(bd, AYER), "Local Costanera")
    assert costanera["estado"] == "sin_ventas"
    assert "Sin ventas" in cliente.get("/supervisor").text


def test_ayer_sin_ventas_se_destaca(cliente, bd):
    cargar(cliente, [v("Local Centro", MOJITO, 1)])
    datos = panorama(bd, AYER)
    assert sucursal_de(datos, "Local Costanera")["falta_ayer"] is True
    assert sucursal_de(datos, "Local Centro")["falta_ayer"] is False
    assert "Falta subir las ventas de ayer" in cliente.get("/supervisor").text


def test_un_dia_viejo_sin_ventas_no_dice_falta_ayer(cliente, bd):
    ejemplo(cliente)
    datos = panorama(bd, HACE_3)
    assert all(s["estado"] == "sin_ventas" and not s["falta_ayer"] for s in datos)
    assert "Falta subir las ventas de ayer" not in cliente.get(f"/supervisor?jornada={HACE_3}").text


def test_sin_ningun_dia_cargado_ayer_es_el_dia_y_falta_en_todas(cliente):
    entrar(cliente, "supervisor")
    html = cliente.get("/supervisor").text
    assert html.count("Falta subir las ventas de ayer") == 2


def test_ayer_se_calcula_con_el_corte_de_las_5(cliente, bd):
    # A las 03:00 todavía es la jornada de ayer; "ayer" es entonces anteayer.
    hoy = datetime(2026, 12, 21, 3, 0)  # jornada actual: 20-12 -> ayer: 19-12
    datos = panorama(bd, "2026-12-19", ahora=hoy)
    assert all(s["falta_ayer"] for s in datos)
    datos = panorama(bd, "2026-12-20", ahora=hoy)
    assert not any(s["falta_ayer"] for s in datos)


# --- Prioridad 1 por área, con los números de cada sucursal ------------------

def test_cada_sucursal_muestra_sus_propios_numeros(cliente, bd):
    ejemplo(cliente)
    datos = panorama(bd, AYER)
    centro, costanera = sucursal_de(datos, "Local Centro"), sucursal_de(datos, "Local Costanera")
    assert insumos(centro, "cocina")["Salmón procesado"] == 100
    assert insumos(costanera, "cocina")["Salmón procesado"] == 200
    assert insumos(centro, "barra")["Menta"] == 16
    assert insumos(costanera, "barra")["Menta"] == 24
    assert insumos(centro, "barra")["Jarabe de goma"] == 40
    assert insumos(costanera, "barra")["Jarabe de goma"] == 60


def test_un_trago_solo_aparece_en_la_barra_y_el_salon_muestra_cero(cliente, bd):
    cargar(cliente, [v("Local Centro", MOJITO, 1, 2)])
    centro = sucursal_de(panorama(bd, AYER), "Local Centro")
    assert insumos(centro, "barra")["Menta"] == 16
    assert all(c == 0 for c in insumos(centro, "cocina").values())
    assert insumos(centro, "salon")
    assert all(c == 0 for c in insumos(centro, "salon").values())


def test_solo_prioridad_1_y_las_tres_areas_en_orden(cliente, bd):
    ejemplo(cliente)
    centro = sucursal_de(panorama(bd, AYER), "Local Centro")
    assert [a["area"] for a in centro["areas"]] == ["cocina", "barra", "salon"]
    assert "Jengibre encurtido" not in insumos(centro, "cocina")  # es de prioridad 2 o 3


def test_pagina_muestra_cifras_y_enlaces_al_panel_correcto(cliente):
    ejemplo(cliente)
    html = cliente.get("/supervisor").text
    for suc in (1, 2):
        for area in ("cocina", "barra", "salon"):
            assert f"/panel?sucursal={suc}&area={area}&jornada={AYER}" in html
    assert "Menta" in html and "Salmón procesado" in html
    assert "200" in html and "24" in html


def test_un_area_sin_insumos_de_prioridad_1_no_muestra_bloque(cliente, bd):
    ejemplo(cliente)
    conexion = modulo_db.conectar()
    conexion.execute("UPDATE insumo SET prioridad = 2 WHERE area = 'salon' AND prioridad = 1")
    conexion.commit()
    conexion.close()
    centro = sucursal_de(panorama(bd, AYER), "Local Centro")
    assert "salon" not in [a["area"] for a in centro["areas"]]
    assert f"area=salon&jornada={AYER}" not in cliente.get("/supervisor").text


# --- Quién subió qué ------------------------------------------------------------

def test_tabla_de_cargas_incluye_todas_las_sucursales_y_el_tope_de_10(cliente):
    cargar(cliente, [v("Local Centro", MOJITO, 1)], quien="encargado")
    for n in range(2, 14):
        cargar(cliente, [v("Local Costanera", SASHIMI, 100 + n)])
    html = cliente.get("/supervisor").text
    assert "Quién subió qué" in html
    assert html.count("<tr class=\"carga\"") == 10
    assert "supervisor" in html


def test_tabla_marca_las_cargas_incompletas(cliente):
    cargar(cliente, [v("Local Centro", MOJITO, 1), v("Local Centro", "P999", 2)])
    html = cliente.get("/supervisor").text
    assert html.count("<tr class=\"carga\"") == 1
    assert "Incompleta" in html.split("Quién subió qué")[1]
