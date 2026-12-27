"""Pruebas de v1.0: el aviso "¿me alcanza?".

Escritas antes que app/aviso.py. Las reglas están en
docs/relevamiento/decisiones-v1.0.md.
"""
import importlib
from datetime import datetime, time

import pytest

from tests.unit.test_gasto import LUNES, anteriores, bd, consumir  # noqa: F401
from tests.unit.test_ruta_cargas import entrar

PROMEDIO = 10000


def aviso():
    return importlib.import_module("app.aviso")


@pytest.fixture
def lunes_hoy(monkeypatch):
    """Fija el reloj de la app: el conteo siempre es del día de hoy."""
    monkeypatch.setattr(aviso(), "ahora", lambda: datetime.combine(LUNES, time(9, 0)))


def de_area(bd, area: str):
    return bd.execute("SELECT id FROM insumo WHERE area = ? ORDER BY id LIMIT 1", (area,)).fetchone()[0]


def historia(bd, insumo, dias=4, sucursal=1):
    for lunes in anteriores(LUNES, dias):
        consumir(bd, lunes, insumo, PROMEDIO, sucursal=sucursal)


def anotar(cliente, que, insumo, cantidad, sucursal=1):
    return cliente.post(
        f"/api/sucursales/{sucursal}/{que}", json={"insumo_id": insumo, "cantidad": cantidad}
    )


def ver(cliente, sucursal=1):
    return cliente.get(f"/api/sucursales/{sucursal}/alcanza?dia={LUNES}")


def fila(cliente, insumo):
    respuesta = ver(cliente)
    assert respuesta.status_code == 200
    return next((i for i in respuesta.json()["insumos"] if i["id"] == insumo), None)


# --- Los cuatro niveles (valores límite) --------------------------------------

@pytest.mark.parametrize(
    "hay, nivel, diferencia",
    [
        (0, "falta", 10000),
        (7999, "falta", 2001),
        (8000, "poco", 2000),
        (9999, "poco", 1),
        (10000, "alcanza", 0),   # stock igual a lo necesario: sin aviso
        (12000, "alcanza", 0),
        (12001, "sobra", 2001),
    ],
)
def test_niveles_del_aviso(hay, nivel, diferencia):
    resultado = aviso().clasificar(hay, PROMEDIO)
    assert resultado == {"nivel": nivel, "diferencia": diferencia}


def test_sin_conteo_no_es_cero():
    assert aviso().clasificar(None, PROMEDIO) == {"nivel": "sin-contar", "diferencia": None}


# --- Conteo y recepciones ------------------------------------------------------

def test_el_aviso_usa_conteo_mas_recibido(cliente, bd, lunes_hoy):
    insumo = de_area(bd, "cocina")
    historia(bd, insumo)
    entrar(cliente, "trabajador")
    assert anotar(cliente, "conteos", insumo, 6000).status_code == 200
    assert anotar(cliente, "recepciones", insumo, 1500).status_code == 200
    assert anotar(cliente, "recepciones", insumo, 500).status_code == 200
    resultado = fila(cliente, insumo)
    assert (resultado["hay"], resultado["nivel"], resultado["diferencia"]) == (8000, "poco", 2000)


def test_contar_de_nuevo_corrige_el_conteo(cliente, bd, lunes_hoy):
    insumo = de_area(bd, "cocina")
    historia(bd, insumo)
    entrar(cliente, "trabajador")
    anotar(cliente, "conteos", insumo, 100)
    entrar(cliente, "encargado")
    assert anotar(cliente, "conteos", insumo, 10000).status_code == 200
    assert fila(cliente, insumo)["hay"] == 10000


def test_insumo_sin_contar_se_muestra_asi(cliente, bd, lunes_hoy):
    insumo = de_area(bd, "cocina")
    historia(bd, insumo)
    entrar(cliente, "encargado")
    assert fila(cliente, insumo)["nivel"] == "sin-contar"


def test_en_un_conteo_el_cero_es_valido(cliente, bd, lunes_hoy):
    entrar(cliente, "trabajador")
    assert anotar(cliente, "conteos", de_area(bd, "cocina"), 0).status_code == 200


@pytest.mark.parametrize("malo", [-1, 2.5, "mucho"])
def test_conteo_invalido_422(cliente, bd, lunes_hoy, malo):
    entrar(cliente, "trabajador")
    assert anotar(cliente, "conteos", de_area(bd, "cocina"), malo).status_code == 422


@pytest.mark.parametrize("malo", [0, -1, 2.5, "mucho"])
def test_recepcion_invalida_422(cliente, bd, lunes_hoy, malo):
    entrar(cliente, "trabajador")
    assert anotar(cliente, "recepciones", de_area(bd, "cocina"), malo).status_code == 422


# --- Permisos ------------------------------------------------------------------

@pytest.mark.parametrize("que", ["conteos", "recepciones"])
def test_anotar_sin_sesion_401(cliente, bd, lunes_hoy, que):
    assert anotar(cliente, que, de_area(bd, "cocina"), 5).status_code == 401


@pytest.mark.parametrize(
    "usuario, area",
    [("trabajador", "barra"), ("barra", "cocina"), ("salon", "cocina")],
)
def test_nadie_anota_en_otra_area(cliente, bd, lunes_hoy, usuario, area):
    entrar(cliente, usuario)
    assert anotar(cliente, "conteos", de_area(bd, area), 5).status_code == 403


@pytest.mark.parametrize("usuario", ["trabajador", "encargado"])
def test_nadie_anota_en_otra_sucursal(cliente, bd, lunes_hoy, usuario):
    entrar(cliente, usuario)
    assert anotar(cliente, "conteos", de_area(bd, "cocina"), 5, sucursal=2).status_code == 403


def test_cada_area_ve_solo_lo_suyo(cliente, bd, lunes_hoy):
    cocina, barra = de_area(bd, "cocina"), de_area(bd, "barra")
    for lunes in anteriores(LUNES, 4):
        consumir(bd, lunes, cocina, PROMEDIO)
        consumir(bd, lunes, barra, PROMEDIO)
    entrar(cliente, "trabajador")
    assert fila(cliente, cocina) is not None
    assert fila(cliente, barra) is None


def test_con_pocos_datos_el_aviso_no_es_confiable(cliente, bd, lunes_hoy):
    insumo = de_area(bd, "cocina")
    historia(bd, insumo, dias=3)
    entrar(cliente, "encargado")
    assert fila(cliente, insumo)["confiable"] is False


# --- Feriados y promociones: solo el Supervisor ---------------------------------

def marcar(cliente, motivo="feriado"):
    return cliente.post(
        "/api/sucursales/1/dias-especiales", json={"dia": LUNES.isoformat(), "motivo": motivo}
    )


@pytest.mark.parametrize("usuario", ["trabajador", "barra", "salon", "encargado"])
def test_solo_el_supervisor_marca_dias(cliente, lunes_hoy, usuario):
    entrar(cliente, usuario)
    assert marcar(cliente).status_code == 403


@pytest.mark.parametrize("motivo", ["feriado", "promocion"])
def test_un_dia_marcado_se_prepara_como_fuerte(cliente, lunes_hoy, motivo):
    entrar(cliente, "supervisor")
    assert ver(cliente).json()["tipo"] == "normal"
    assert marcar(cliente, motivo).status_code == 200
    assert ver(cliente).json()["tipo"] == "fuerte"
    assert cliente.get(f"/api/sucursales/1/gasto?dia={LUNES}").json()["tipo"] == "fuerte"
