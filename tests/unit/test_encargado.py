"""Pruebas de la pantalla del encargado, GET /encargado ("Mi local").

Se escribieron antes de app/mi_local.py y de la plantilla.

Contrato:
    GET /encargado?jornada=AAAA-MM-DD
      sin sesión -> 303 a /login · otro rol -> 403 · fecha mal escrita -> 400
    Solo el encargado, y solo de su sucursal.
    Estado de las ventas del día: cargadas / incompleta / sin ventas
    Prioridad 1 de cocina, barra y salón (lo gastado ese día) con enlace "Ver todo" a /panel
    Últimas 5 cargas de su sucursal
"""
import re
from datetime import datetime, timedelta

import pytest

from app import db as modulo_db
from app import mi_local
from app.seguridad import hashear_clave
from tests.unit.conftest import CLAVE
from tests.unit.test_ruta_cargas import entrar, subir, venta
from tests.unit.test_subida_ventas import excel

HOY = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
AYER = (HOY - timedelta(days=1)).strftime("%Y-%m-%d")


@pytest.fixture(autouse=True)
def reloj_fijo(monkeypatch):
    """A mediodía de hoy la jornada actual es hoy y la que ya cerró es la de ayer."""
    monkeypatch.setattr(mi_local, "ahora", lambda: HOY)


@pytest.fixture
def con_encargado_2(cliente):
    """Un segundo encargado, de la sucursal 2 (Local Costanera)."""
    conexion = modulo_db.conectar()
    conexion.execute(
        "INSERT INTO usuario (nombre_usuario, clave_hash, rol, sucursal_id) VALUES (?, ?, ?, ?)",
        ("encargado2", hashear_clave(CLAVE), "encargado", 2),
    )
    conexion.commit()
    conexion.close()
    return cliente


def cargar(cliente, filas, quien="encargado"):
    entrar(cliente, quien)
    r = subir(cliente, excel(filas))
    assert r.status_code == 200
    return r.json()


def bloque(html, area):
    """El trozo de la página que corresponde a un área."""
    m = re.search(rf'<section[^>]*data-area="{area}".*?</section>', html, re.S)
    assert m, f"no hay bloque de {area}"
    return m.group(0)


# --- Acceso ----------------------------------------------------------------

def test_sin_sesion_lleva_al_login(cliente):
    r = cliente.get("/encargado", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/login"


@pytest.mark.parametrize("rol", ["trabajador", "barra", "salon", "supervisor"])
def test_los_otros_roles_reciben_403(cliente, rol):
    entrar(cliente, rol)
    assert cliente.get("/encargado").status_code == 403


def test_el_encargado_entra(cliente):
    entrar(cliente, "encargado")
    r = cliente.get("/encargado")
    assert r.status_code == 200
    assert "Local Centro" in r.text


def test_una_fecha_mal_escrita_responde_400(cliente):
    entrar(cliente, "encargado")
    assert cliente.get("/encargado?jornada=ayer").status_code == 400


def test_el_encargado_de_una_sucursal_no_ve_datos_de_la_otra(con_encargado_2):
    cliente = con_encargado_2
    cargar(cliente, [venta(Sucursal="Local Costanera", SKU="P35", Cantidad=10)], quien="encargado2")
    entrar(cliente, "encargado")
    r = cliente.get("/encargado")
    assert r.status_code == 200
    assert "Local Costanera" not in r.text
    assert "encargado2" not in r.text
    assert "Sin ventas" in r.text  # su sucursal no tiene nada guardado
    # y el consumo de la otra sucursal no se cuela en las tarjetas
    assert "400" not in bloque(r.text, "cocina")


def test_el_encargado_no_puede_pedir_los_dias_de_otra_sucursal(con_encargado_2):
    cliente = con_encargado_2
    cargar(cliente, [venta(Sucursal="Local Costanera")], quien="encargado2")
    entrar(cliente, "encargado")
    r = cliente.get(f"/encargado?jornada={AYER}")
    assert r.status_code == 200
    assert "Sin ventas" in r.text


# --- Cabecera y selector de día -------------------------------------------

def test_la_cabecera_dice_sucursal_y_dia_en_texto_largo(cliente):
    cargar(cliente, [venta()])
    r = cliente.get("/encargado")
    from app.paginas import fecha_larga
    assert f"Local Centro · {fecha_larga(AYER)}" in r.text


def test_por_defecto_muestra_el_dia_mas_reciente_con_ventas(cliente):
    antes = (HOY - timedelta(days=3)).strftime("%d/%m/%Y") + " 21:00:00"
    cargar(cliente, [venta(), venta(**{"Fecha y Hora Venta": antes, "Numero del documento": 2})])
    r = cliente.get("/encargado")
    assert re.search(rf'<option value="{AYER}" selected', r.text)


def test_el_selector_lista_los_dias_con_ventas(cliente):
    antes = (HOY - timedelta(days=3)).strftime("%d/%m/%Y") + " 21:00:00"
    cargar(cliente, [venta(), venta(**{"Fecha y Hora Venta": antes, "Numero del documento": 2})])
    r = cliente.get("/encargado")
    dias = re.findall(r'<option value="(\d{4}-\d{2}-\d{2})"', r.text)
    assert (HOY - timedelta(days=3)).strftime("%Y-%m-%d") in dias and AYER in dias


# --- Estado de las ventas --------------------------------------------------

def test_estado_cargadas_dice_quien_cuando_y_cuantas_lineas(cliente):
    cargar(cliente, [venta(), venta(**{"Numero del documento": 2})])
    r = cliente.get("/encargado")
    assert 'data-estado="cargadas"' in r.text
    assert "encargado" in r.text
    assert "2 líneas" in r.text
    assert "Subir ventas" not in r.text  # no hace falta cuando todo está cargado


def test_estado_incompleta_avisa_y_ofrece_subir(cliente):
    cargar(cliente, [venta(), venta(SKU="XYZ-999", **{"Numero del documento": 2})])
    r = cliente.get("/encargado")
    assert 'data-estado="incompleta"' in r.text
    assert "no están en el catálogo" in r.text
    assert re.search(r'<a[^>]*href="/subir"[^>]*>\s*Subir ventas', r.text)


def test_estado_sin_ventas_ofrece_subir(cliente):
    r = None
    entrar(cliente, "encargado")
    r = cliente.get("/encargado")
    assert 'data-estado="sin-ventas"' in r.text
    assert re.search(r'<a[^>]*href="/subir"[^>]*>\s*Subir ventas', r.text)


def test_sin_ventas_de_la_jornada_que_ya_cerro_se_destaca(cliente):
    entrar(cliente, "encargado")
    r = cliente.get("/encargado")  # sin nada guardado, el día por defecto es ayer
    assert "Falta subir las ventas de ayer" in r.text


def test_un_dia_viejo_sin_ventas_no_dice_ayer(cliente):
    cargar(cliente, [venta()])
    viejo = (HOY - timedelta(days=5)).strftime("%Y-%m-%d")
    r = cliente.get(f"/encargado?jornada={viejo}")
    assert 'data-estado="sin-ventas"' in r.text
    assert "Falta subir las ventas de ayer" not in r.text


def test_ayer_sin_ventas_aparece_en_el_selector_aunque_haya_otros_dias(cliente):
    antes = (HOY - timedelta(days=3)).strftime("%d/%m/%Y") + " 21:00:00"
    cargar(cliente, [venta(**{"Fecha y Hora Venta": antes})])
    r = cliente.get(f"/encargado?jornada={AYER}")
    assert "Falta subir las ventas de ayer" in r.text
    assert re.search(rf'<option value="{AYER}" selected', r.text)


def test_con_ventas_de_ayer_no_hay_aviso_de_falta(cliente):
    cargar(cliente, [venta()])
    assert "Falta subir las ventas de ayer" not in cliente.get("/encargado").text


# --- Prioridad 1 por área --------------------------------------------------

def test_cocina_muestra_lo_gastado_de_prioridad_1(cliente):
    cargar(cliente, [venta(SKU="P35", Cantidad=10)])  # 10 pollo panko: 400 g de palta (I04)
    html = bloque(cliente.get("/encargado").text, "cocina")
    assert "Palta para relleno" in html
    assert re.search(r'Palta para relleno.*?<span class="num">400</span>', html, re.S)


def test_barra_muestra_lo_gastado_de_prioridad_1(cliente):
    cargar(cliente, [venta(SKU="P82", Cantidad=2)])  # 2 pisco sour: 40 ml de jarabe de goma (I42)
    html = bloque(cliente.get("/encargado").text, "barra")
    assert re.search(r'Jarabe de goma.*?<span class="num">40</span>', html, re.S)


def test_cocina_no_muestra_insumos_de_barra_y_al_reves(cliente):
    cargar(cliente, [venta(SKU="P35", Cantidad=10), venta(SKU="P82", Cantidad=2, **{"Numero del documento": 2})])
    texto = cliente.get("/encargado").text
    assert "Jarabe de goma" not in bloque(texto, "cocina")
    assert "Palta para relleno" not in bloque(texto, "barra")


def test_el_salon_muestra_sus_insumos_siempre_en_cero(cliente):
    cargar(cliente, [venta(SKU="P35", Cantidad=10), venta(SKU="P82", Cantidad=2, **{"Numero del documento": 2})])
    html = bloque(cliente.get("/encargado").text, "salon")
    assert "Salsa de soya (mesa)" in html
    nums = re.findall(r'<span class="num">([^<]+)</span>', html)
    assert nums and set(nums) == {"0"}


def test_solo_hay_prioridad_1_en_las_tarjetas(cliente):
    cargar(cliente, [venta(SKU="P35", Cantidad=10)])
    html = bloque(cliente.get("/encargado").text, "cocina")
    assert "Arroz de sushi" not in html  # prioridad 2


def test_ver_todo_lleva_al_panel_del_area_y_del_dia(cliente):
    cargar(cliente, [venta()])
    texto = cliente.get("/encargado").text
    for area in ("cocina", "barra", "salon"):
        assert f'href="/panel?area={area}&amp;jornada={AYER}"' in bloque(texto, area) or \
               f'href="/panel?area={area}&jornada={AYER}"' in bloque(texto, area)


def test_un_area_sin_insumos_de_prioridad_1_no_muestra_bloque(cliente):
    conexion = modulo_db.conectar()
    conexion.execute("UPDATE insumo SET prioridad = 2 WHERE area = 'salon'")
    conexion.commit()
    conexion.close()
    cargar(cliente, [venta()])
    texto = cliente.get("/encargado").text
    assert 'data-area="salon"' not in texto
    assert 'data-area="cocina"' in texto


# --- Últimas cargas --------------------------------------------------------

def test_las_ultimas_cargas_son_cinco_como_maximo(cliente):
    entrar(cliente, "encargado")
    for n in range(7):
        assert subir(cliente, excel([venta(**{"Numero del documento": n + 1})])).status_code == 200
    html = cliente.get("/encargado").text
    filas = re.findall(r'<li class="carga"', html)
    assert len(filas) == 5


def test_las_cargas_muestran_quien_cuantas_lineas_y_si_quedo_incompleta(cliente):
    cargar(cliente, [venta(), venta(SKU="XYZ-999", **{"Numero del documento": 2})])
    html = cliente.get("/encargado").text
    m = re.search(r'<li class="carga".*?</li>', html, re.S)
    assert m
    assert "encargado" in m.group(0) and "1 línea" in m.group(0) and "Incompleta" in m.group(0)


def test_las_ultimas_cargas_son_solo_de_su_sucursal(con_encargado_2):
    cliente = con_encargado_2
    cargar(cliente, [venta(Sucursal="Local Costanera")], quien="encargado2")
    cargar(cliente, [venta()], quien="encargado")
    html = cliente.get("/encargado").text
    assert len(re.findall(r'<li class="carga"', html)) == 1
    assert "encargado2" not in html


# --- Alcance y enlace en /inicio -------------------------------------------

def test_no_muestra_conteos_ni_semaforo_de_v1(cliente):
    cargar(cliente, [venta()])
    texto = cliente.get("/encargado").text.lower()
    # El enlace "Conteo de la mañana" del menú no es un conteo: se deja fuera.
    texto = texto[:texto.index('<nav class="navegacion"')] + texto[texto.index("</nav>"):]
    for palabra in ("debería tener", "conteo", "tiene:"):
        assert palabra not in texto


def test_inicio_muestra_el_enlace_mi_local_solo_al_encargado(cliente):
    entrar(cliente, "encargado")
    assert 'href="/encargado"' in cliente.get("/inicio").text
    for rol in ("trabajador", "barra", "salon", "supervisor"):
        entrar(cliente, rol)
        assert 'href="/encargado"' not in cliente.get("/inicio").text
