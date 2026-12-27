"""Pruebas de v1.0: la pantalla del aviso (GET /aviso) y los enlaces por rol.

Escritas antes que la pantalla. Las reglas están en
docs/relevamiento/decisiones-v1.0.md.
"""
import re

import pytest

from tests.unit.test_aviso import (  # noqa: F401
    PROMEDIO, anotar, aviso, de_area, historia, lunes_hoy,
)
from tests.unit.test_gasto import LUNES, anteriores, bd, consumir  # noqa: F401
from tests.unit.test_ruta_cargas import entrar


def pagina(cliente, ruta="/aviso"):
    respuesta = cliente.get(ruta)
    assert respuesta.status_code == 200
    return respuesta.text


def tarjeta(texto, insumo, sucursal=1):
    """El trozo de la página de un insumo de una sucursal."""
    local = re.search(rf'<section[^>]*data-sucursal="{sucursal}".*?<!-- fin sucursal -->', texto, re.S)
    assert local, f"no está la sucursal {sucursal}"
    bloque = re.search(rf'<article[^>]*data-insumo="{insumo}".*?</article>', local.group(0), re.S)
    return bloque.group(0) if bloque else None


def contar(cliente, insumo, cantidad, sucursal=1):
    entrar(cliente, "encargado")
    assert anotar(cliente, "conteos", insumo, cantidad, sucursal=sucursal).status_code == 200


# --- Los niveles, con palabras y no solo con color --------------------------------

@pytest.mark.parametrize(
    "hay, nivel, textos",
    [
        (6000, "falta", ["Falta", "Faltan 4 kg"]),
        (9000, "poco", ["Falta poco", "Faltan 1 kg"]),
        (11000, "alcanza", ["Alcanza"]),
        (12500, "sobra", ["No hagas más", "Sobran 2,5 kg"]),
    ],
)
def test_cada_nivel_se_dice_con_palabras(cliente, bd, lunes_hoy, hay, nivel, textos):
    insumo = de_area(bd, "cocina")  # arroz, en gramos
    historia(bd, insumo)
    contar(cliente, insumo, hay)
    bloque = tarjeta(pagina(cliente), insumo)
    assert f'data-nivel="{nivel}"' in bloque
    visible = re.sub(r"<[^>]+>", " ", bloque)
    for texto in textos:
        assert texto in visible


def test_en_litros_cuando_corresponde(cliente, bd, lunes_hoy):
    insumo = bd.execute("SELECT id FROM insumo WHERE area = 'barra' AND unidad = 'ml' LIMIT 1").fetchone()[0]
    historia(bd, insumo)
    contar(cliente, insumo, 2500)
    assert "Faltan 7,5 L" in tarjeta(pagina(cliente), insumo)


# Máximo 2 decimales: lo que hay y lo que sobra se cortan, lo que falta sube.
@pytest.mark.parametrize(
    "hay, textos",
    [
        (7999, ["Hay 7,99 kg", "Faltan 2,01 kg", "se usa 10 kg"]),
        (7900, ["Hay 7,9 kg", "Faltan 2,1 kg"]),
        (8000, ["Hay 8 kg", "Faltan 2 kg"]),
        (9999, ["Hay 9,99 kg", "Faltan 0,01 kg"]),
        (12999, ["Hay 12,99 kg", "Sobran 2,99 kg"]),
        (750, ["Hay 0,75 kg", "Faltan 9,25 kg"]),
    ],
)
def test_cantidades_con_dos_decimales(cliente, bd, lunes_hoy, hay, textos):
    insumo = de_area(bd, "cocina")
    historia(bd, insumo)
    contar(cliente, insumo, hay)
    visible = " ".join(re.sub(r"<[^>]+>", " ", tarjeta(pagina(cliente), insumo)).split())
    for texto in textos:
        assert re.search(rf"(?<![\d,.]){re.escape(texto)}", visible), (texto, visible)


def test_sin_conteo_dice_sin_contar_y_no_inventa_faltante(cliente, bd, lunes_hoy):
    insumo = de_area(bd, "cocina")
    historia(bd, insumo)
    entrar(cliente, "encargado")
    bloque = tarjeta(pagina(cliente), insumo)
    assert 'data-nivel="sin-contar"' in bloque
    assert "Sin contar" in bloque
    assert "Falta" not in bloque


@pytest.mark.parametrize("dias, marcado", [(3, True), (4, False)])
def test_con_pocos_dias_dice_todavia_no_confiable(cliente, bd, lunes_hoy, dias, marcado):
    insumo = de_area(bd, "cocina")
    historia(bd, insumo, dias=dias)
    entrar(cliente, "encargado")
    assert ("Todavía no confiable" in tarjeta(pagina(cliente), insumo)) is marcado


def test_sin_historia_lo_explica(cliente, lunes_hoy):
    entrar(cliente, "encargado")
    assert "Todavía no hay datos" in pagina(cliente)


# --- Quién ve qué -----------------------------------------------------------------

def test_sin_sesion_manda_al_login(cliente):
    respuesta = cliente.get("/aviso", follow_redirects=False)
    assert respuesta.status_code == 303 and respuesta.headers["location"] == "/login"


@pytest.mark.parametrize(
    "usuario, visibles",
    [
        ("trabajador", {"cocina"}),
        ("barra", {"barra"}),
        ("salon", {"salon"}),
        ("encargado", {"cocina", "barra", "salon"}),
        ("supervisor", {"cocina", "barra", "salon"}),
    ],
)
def test_cada_area_ve_solo_la_suya(cliente, bd, lunes_hoy, usuario, visibles):
    insumos = {area: de_area(bd, area) for area in ("cocina", "barra", "salon")}
    for insumo in insumos.values():
        historia(bd, insumo)
    entrar(cliente, usuario)
    texto = pagina(cliente)
    assert {area for area, insumo in insumos.items() if tarjeta(texto, insumo)} == visibles


def test_el_encargado_ve_solo_su_sucursal(cliente, lunes_hoy):
    entrar(cliente, "encargado")
    texto = pagina(cliente)
    assert "Local Centro" in texto and "Local Costanera" not in texto
    assert cliente.get("/aviso?sucursal=2").status_code == 403


def test_el_supervisor_ve_todas_y_puede_elegir_una(cliente, lunes_hoy):
    entrar(cliente, "supervisor")
    texto = pagina(cliente)
    assert 'data-sucursal="1"' in texto and 'data-sucursal="2"' in texto
    texto = pagina(cliente, "/aviso?sucursal=2")
    assert 'data-sucursal="1"' not in texto and 'data-sucursal="2"' in texto
    assert cliente.get("/aviso?sucursal=99").status_code == 404
    texto = pagina(cliente, "/aviso?sucursal=")  # la opción "Todas" del selector
    assert 'data-sucursal="1"' in texto and 'data-sucursal="2"' in texto


def test_lee_la_misma_logica_que_la_api_y_escapa_lo_que_muestra(cliente, lunes_hoy, monkeypatch):
    """Lo que GET /alcanza devuelva (por ejemplo el salón con su cantidad esperada) es lo que se ve."""
    def falso(sucursal_id, request, dia=None):
        assert dia == LUNES.isoformat()
        return {"sucursal_id": sucursal_id, "dia": dia, "tipo": "normal", "insumos": [{
            "id": "I100", "nombre": "<script>alert(1)</script>", "unidad": "ml", "area": "salon",
            "prioridad": 1, "hay": 500, "promedio": 2000, "confiable": True,
            "nivel": "falta", "diferencia": 1500,
        }]}

    monkeypatch.setattr(aviso(), "ver_aviso", falso)
    entrar(cliente, "salon")
    texto = pagina(cliente)
    assert "<script>alert(1)</script>" not in texto
    assert "&lt;script&gt;" in texto
    assert "Faltan 1,5 L" in texto


# --- Enlaces de navegación según rol ----------------------------------------------

ENLACES = {
    "trabajador": {"/aviso", "/contar", "/recepciones"},
    "barra": {"/aviso", "/contar", "/recepciones"},
    "salon": {"/aviso", "/contar", "/recepciones"},
    "encargado": {"/aviso", "/contar", "/recepciones", "/cantidades", "/historial"},
    "supervisor": {"/aviso", "/cantidades", "/historial", "/dias-especiales"},
}


@pytest.mark.parametrize("usuario", list(ENLACES))
@pytest.mark.parametrize("ruta", ["/inicio", "/aviso"])
def test_enlaces_segun_el_rol(cliente, lunes_hoy, usuario, ruta):
    entrar(cliente, usuario)
    texto = pagina(cliente, ruta)
    todos = set().union(*ENLACES.values())
    assert {e for e in todos if f'href="{e}"' in texto} == ENLACES[usuario]


@pytest.mark.parametrize("usuario", list(ENLACES))
@pytest.mark.parametrize("ruta", ["/contar", "/recepciones", "/cantidades", "/historial"])
def test_las_pantallas_de_registro_usan_la_misma_navegacion(cliente, lunes_hoy, usuario, ruta):
    if ruta not in ENLACES[usuario]:
        pytest.skip("ese rol no entra a la pantalla")
    entrar(cliente, usuario)
    texto = pagina(cliente, ruta)
    navegacion = texto[texto.index('<nav class="navegacion"'):texto.index("</nav>")]
    todos = set().union(*ENLACES.values())
    assert {e for e in todos if f'href="{e}"' in navegacion} == ENLACES[usuario]
    assert f'href="{ruta}" aria-current="page"' in navegacion
