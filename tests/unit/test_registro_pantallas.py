"""Pruebas de v1.0: pantallas para contar, cantidades del salón e historial."""
import pytest

from tests.unit.test_aviso import anotar, lunes_hoy  # noqa: F401
from tests.unit.test_gasto import bd  # noqa: F401
from tests.unit.test_registro import PULPA, SALMON, SOYA_MESA, borrar, esperar, una_recepcion
from tests.unit.test_ruta_cargas import entrar


@pytest.mark.parametrize("ruta", ["/contar", "/recepciones", "/cantidades", "/historial"])
def test_sin_sesion_va_al_login(cliente, ruta):
    respuesta = cliente.get(ruta, follow_redirects=False)
    assert respuesta.status_code == 303 and respuesta.headers["location"] == "/login"


# --- /contar y /recepciones: dos pantallas separadas -----------------------------------

def test_conteo_y_recepcion_son_pantallas_distintas(cliente, lunes_hoy):
    entrar(cliente, "encargado")
    conteo = cliente.get("/contar").text
    recepcion = cliente.get("/recepciones").text
    assert "<title>Conteo de la mañana" in conteo
    assert "<title>Recepción de mercadería" in recepcion
    assert "Guardar conteo" in conteo and "Sumar recepción" not in conteo
    assert "Sumar recepción" in recepcion and "Guardar conteo" not in recepcion
    assert "Recepciones de hoy" not in conteo and "data-borrar" not in conteo
    assert "Recepciones de hoy" in recepcion


def test_el_supervisor_no_tiene_pantalla_de_recepcion(cliente):
    entrar(cliente, "supervisor")
    assert cliente.get("/recepciones").status_code == 403


def test_cada_pantalla_tiene_un_solo_boton_de_guardar_por_insumo(cliente, lunes_hoy):
    entrar(cliente, "trabajador")
    conteo = cliente.get("/contar").text
    recepcion = cliente.get("/recepciones").text
    assert conteo.count('data-guardar="') == conteo.count('data-insumo="') > 0
    assert conteo.count('data-guardar="conteos"') == conteo.count('data-insumo="')
    assert recepcion.count('data-guardar="') == recepcion.count('data-insumo="') > 0
    assert recepcion.count('data-guardar="recepciones"') == recepcion.count('data-insumo="')


# --- /contar ------------------------------------------------------------------------

def test_cada_area_cuenta_solo_lo_suyo_de_prioridad_1_y_2(cliente, lunes_hoy):
    entrar(cliente, "trabajador")
    html = cliente.get("/contar").text
    assert "Salmón procesado" in html and "Arroz de sushi" in html
    assert "Pulpa de maracuyá" not in html and "Salsa de soya (mesa)" not in html
    assert "Alga nori" not in html  # prioridad 3


def test_el_encargado_cuenta_todas_las_areas(cliente, lunes_hoy):
    entrar(cliente, "encargado")
    html = cliente.get("/contar").text
    for nombre in ("Salmón procesado", "Pulpa de maracuyá", "Salsa de soya (mesa)"):
        assert nombre in html


def test_el_supervisor_no_tiene_pantalla_de_conteo(cliente):
    entrar(cliente, "supervisor")
    assert cliente.get("/contar").status_code == 403


def test_se_ve_lo_contado_de_hoy_en_conteo(cliente, lunes_hoy):
    entrar(cliente, "trabajador")
    anotar(cliente, "conteos", SALMON, 2500)
    anotar(cliente, "recepciones", SALMON, 750)
    html = cliente.get("/contar").text
    assert "2 kilos y 500 gramos" in html and "750 gramos" not in html
    assert "data-borrar=" not in html


def test_se_ve_lo_recibido_y_se_puede_borrar_en_recepcion(cliente, lunes_hoy):
    entrar(cliente, "trabajador")
    anotar(cliente, "recepciones", SALMON, 750)
    html = cliente.get("/recepciones").text
    assert "750 gramos" in html and "data-borrar=" in html


def test_la_recepcion_borrada_no_se_lista(cliente, lunes_hoy):
    borrar(cliente, una_recepcion(cliente, cantidad=750))
    assert "750 gramos" not in cliente.get("/recepciones").text


def test_los_nombres_se_escapan(cliente, bd, lunes_hoy):
    bd.execute("UPDATE insumo SET nombre = '<script>x()</script>' WHERE id = ?", (SALMON,))
    bd.commit()
    entrar(cliente, "trabajador")
    anotar(cliente, "conteos", SALMON, 1)
    anotar(cliente, "conteos", SALMON, 2)
    una_recepcion(cliente)
    entrar(cliente, "encargado")
    for ruta in ("/contar", "/recepciones", "/historial"):
        html = cliente.get(ruta).text
        assert "<script>x()" not in html and "&lt;script&gt;x()" in html


# --- /inicio: sin consola ni "Probar el acceso"; encabezado v1.0 -----------------------

@pytest.mark.parametrize("usuario", ["trabajador", "encargado", "supervisor"])
def test_inicio_no_tiene_consola_ni_probar_el_acceso(cliente, usuario):
    entrar(cliente, usuario)
    html = cliente.get("/inicio").text
    assert "Probar el acceso" not in html and "resultado-acceso" not in html
    assert "Consola de peticiones" not in html and "consola-lineas" not in html
    assert "Cerrar sesión" in html  # lo que sí se queda


def test_login_no_tiene_consola(cliente):
    html = cliente.get("/login").text
    assert "Consola de peticiones" not in html and "consola-lineas" not in html


def test_subir_ventas_sigue_con_su_consola(cliente, lunes_hoy):
    entrar(cliente, "encargado")
    assert "Consola de peticiones" in cliente.get("/subir").text


def test_el_encabezado_dice_v1_0(cliente, lunes_hoy):
    entrar(cliente, "trabajador")
    html = cliente.get("/inicio").text
    assert 'class="version">v1.0 · datos de prueba' in html
    assert "v0.3" not in html


# --- /cantidades --------------------------------------------------------------------

@pytest.mark.parametrize("usuario", ["trabajador", "barra", "salon"])
def test_un_area_no_entra_a_cantidades_ni_historial(cliente, usuario):
    entrar(cliente, usuario)
    assert cliente.get("/cantidades").status_code == 403
    assert cliente.get("/historial").status_code == 403


def test_el_encargado_ve_las_cantidades_de_su_local(cliente, lunes_hoy):
    entrar(cliente, "encargado")
    esperar(cliente, SOYA_MESA, "12,5")
    html = cliente.get("/cantidades").text
    assert "12 litros y 500 mililitros" in html and "Local Centro" in html
    assert cliente.get("/cantidades?sucursal=2").status_code == 403


def test_el_supervisor_elige_la_sucursal(cliente, lunes_hoy):
    entrar(cliente, "supervisor")
    esperar(cliente, SOYA_MESA, "7", sucursal=2)
    assert "7 litros" in cliente.get("/cantidades?sucursal=2").text
    assert "7 litros" not in cliente.get("/cantidades").text
    assert cliente.get("/cantidades?sucursal=99").status_code == 404


# --- /historial ----------------------------------------------------------------------

def dos_locales(cliente):
    entrar(cliente, "supervisor")
    esperar(cliente, SOYA_MESA, "3")
    esperar(cliente, "I101", "4", sucursal=2)


def test_el_encargado_ve_solo_el_historial_de_su_local(cliente, lunes_hoy):
    dos_locales(cliente)
    entrar(cliente, "encargado")
    html = cliente.get("/historial").text
    assert "Salsa de soya (mesa)" in html and "Salsa teriyaki (mesa)" not in html
    assert "supervisor" in html and "Cambió la cantidad esperada" in html
    assert cliente.get("/historial?sucursal=2").status_code == 403


def test_el_supervisor_ve_todas_y_puede_filtrar(cliente, lunes_hoy):
    dos_locales(cliente)
    html = cliente.get("/historial").text
    assert "Salsa de soya (mesa)" in html and "Salsa teriyaki (mesa)" in html
    solo_2 = cliente.get("/historial?sucursal=2").text
    assert "Salsa de soya (mesa)" not in solo_2 and "Salsa teriyaki (mesa)" in solo_2


def test_el_historial_largo_se_pagina(cliente, lunes_hoy, monkeypatch):
    monkeypatch.setattr("app.registro.POR_PAGINA", 1)
    dos_locales(cliente)
    primera = cliente.get("/historial").text
    assert "Salsa teriyaki (mesa)" in primera and "Salsa de soya (mesa)" not in primera
    assert "Salsa de soya (mesa)" in cliente.get("/historial?pagina=2").text


def test_no_hay_forma_de_editar_el_historial(cliente, lunes_hoy):
    dos_locales(cliente)
    assert cliente.delete("/historial").status_code == 405
    assert cliente.post("/historial").status_code == 405
