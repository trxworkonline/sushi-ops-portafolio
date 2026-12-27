"""Pruebas de v0.3: la pantalla de promedios y el historial inventado.

Escritas antes que la pantalla y que app/historial.py.
"""
import importlib
from datetime import date

import pytest

from app.gasto import promedios_por_insumo, tipo_de_dia
from tests.unit.test_gasto import LUNES, anteriores, bd, consumir, primer_insumo  # noqa: F401
from tests.unit.test_ruta_cargas import entrar

URL = f"/promedios?dia={LUNES.isoformat()}"


def test_sin_sesion_lleva_al_login(cliente):
    respuesta = cliente.get(URL, follow_redirects=False)
    assert respuesta.status_code == 303
    assert respuesta.headers["location"] == "/login"


@pytest.mark.parametrize("usuario", ["trabajador", "barra", "salon"])
def test_los_demas_roles_no_entran(cliente, usuario):
    entrar(cliente, usuario)
    assert cliente.get(URL).status_code == 403


def test_encargado_no_ve_otra_sucursal(cliente):
    entrar(cliente, "encargado")
    assert cliente.get(URL + "&sucursal=2").status_code == 403


def test_muestra_el_tipo_de_dia_y_la_cantidad_formateada(cliente, bd):
    insumo = primer_insumo(bd)
    bd.execute("UPDATE insumo SET unidad = 'g', por_paquete = NULL WHERE id = ?", (insumo,))
    for lunes in anteriores(LUNES, 4):
        consumir(bd, lunes, insumo, 8400)
    entrar(cliente, "encargado")
    html = cliente.get(URL).text
    assert 'data-tipo="normal"' in html
    assert "8,4" in html
    assert "todavía no es confiable" not in html


def test_avisa_cuando_el_dato_no_es_confiable(cliente, bd):
    for lunes in anteriores(LUNES, 2):
        consumir(bd, lunes, primer_insumo(bd), 100)
    entrar(cliente, "encargado")
    assert "todavía no es confiable" in cliente.get(URL).text


def test_sin_datos_no_muestra_ceros(cliente):
    entrar(cliente, "encargado")
    assert "Sin datos para este día" in cliente.get(URL).text


def test_el_supervisor_elige_sucursal(cliente, bd):
    insumo = primer_insumo(bd)
    for lunes in anteriores(LUNES, 4):
        consumir(bd, lunes, insumo, 7, sucursal=2)
    entrar(cliente, "supervisor")
    assert "Sin datos para este día" in cliente.get(URL + "&sucursal=1").text
    assert "Sin datos para este día" not in cliente.get(URL + "&sucursal=2").text


@pytest.mark.parametrize("malo", ["?dia=ayer", "?area=patio"])
def test_parametros_malos_400(cliente, malo):
    entrar(cliente, "encargado")
    assert cliente.get("/promedios" + malo).status_code == 400


# --- Historial inventado ------------------------------------------------------

def historial():
    return importlib.import_module("app.historial")


HASTA = date(2026, 12, 27)  # domingo anterior al lunes que se quiere preparar


def test_el_historial_deja_datos_confiables(bd):
    historial().generar(bd, hasta=HASTA)
    promedios = promedios_por_insumo(bd, 1, LUNES, set())
    assert promedios and all(p["confiable"] for p in promedios.values())
    assert tipo_de_dia(bd, 2, LUNES, set()) in ("suave", "normal")


def test_correr_el_historial_dos_veces_no_duplica(bd):
    historial().generar(bd, hasta=HASTA)
    contar = "SELECT COUNT(*), SUM(cantidad) FROM venta"
    antes = tuple(bd.execute(contar).fetchone())
    historial().generar(bd, hasta=HASTA)
    assert tuple(bd.execute(contar).fetchone()) == antes


def test_el_historial_no_toca_un_dia_con_ventas(bd):
    consumir(bd, HASTA, primer_insumo(bd), 5)
    historial().generar(bd, hasta=HASTA)
    filas = bd.execute(
        "SELECT COUNT(*) FROM venta WHERE sucursal_id = 1 AND jornada = ?", (HASTA.isoformat(),)
    ).fetchone()
    assert filas[0] == 0
