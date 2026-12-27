"""Pruebas de v1.0: el Supervisor marca y quita feriados y promociones.

Escritas antes que el código. Marcar, cambiar el motivo y quitar quedan en la bitácora.

    DELETE /api/sucursales/{id}/dias-especiales/{dia}
      401 · 403 si no es supervisor · 400 fecha mala · 404 sucursal o día sin marcar · 200
    GET /dias-especiales   la pantalla, solo del supervisor
"""
import re

import pytest

from app import bitacora as modulo_bitacora  # noqa: F401
from tests.unit.test_aviso import lunes_hoy, marcar, ver  # noqa: F401
from tests.unit.test_gasto import LUNES, bd  # noqa: F401
from tests.unit.test_ruta_cargas import entrar


def quitar(cliente, sucursal=1, dia=None):
    return cliente.delete(f"/api/sucursales/{sucursal}/dias-especiales/{dia or LUNES.isoformat()}")


def anotaciones(bd):
    return [dict(f) for f in bd.execute("SELECT * FROM bitacora ORDER BY id")]


def marcados(bd):
    return [dict(f) for f in bd.execute("SELECT * FROM dia_especial ORDER BY jornada")]


def id_de(bd, nombre):
    return bd.execute("SELECT id FROM usuario WHERE nombre_usuario = ?", (nombre,)).fetchone()[0]


@pytest.fixture
def marcado(cliente, lunes_hoy):
    entrar(cliente, "supervisor")
    assert marcar(cliente, "feriado").status_code == 200


# --- Quitar ------------------------------------------------------------------------

def test_quitar_un_dia_marcado_y_queda_en_la_bitacora(cliente, bd, marcado):
    respuesta = quitar(cliente)
    assert respuesta.status_code == 200
    assert respuesta.json() == {"sucursal_id": 1, "dia": LUNES.isoformat()}
    assert marcados(bd) == []
    assert ver(cliente).json()["tipo"] == "normal"
    _, nota = anotaciones(bd)  # la primera es la de marcarlo
    assert (nota["sucursal_id"], nota["usuario_id"], nota["accion"], nota["antes"], nota["despues"]) == (
        1, id_de(bd, "supervisor"), "quitar-dia-especial", "feriado", None
    )
    assert LUNES.isoformat() in nota["detalle"] and nota["anotado_en"].startswith(LUNES.isoformat())


def test_quitar_sin_sesion_401(cliente, bd, marcado):
    cliente.cookies.clear()
    assert quitar(cliente).status_code == 401
    assert len(marcados(bd)) == 1


@pytest.mark.parametrize("usuario", ["trabajador", "barra", "salon", "encargado"])
def test_solo_el_supervisor_quita(cliente, bd, marcado, usuario):
    entrar(cliente, usuario)
    assert quitar(cliente).status_code == 403
    assert len(marcados(bd)) == 1 and len(anotaciones(bd)) == 1


@pytest.mark.parametrize("sucursal, dia, codigo", [
    (1, "2027-01-04", 404),   # no estaba marcado
    (2, None, 404),           # marcado en otra sucursal
    (99, None, 404),
    (1, "mañana", 400),
])
def test_quitar_lo_que_no_hay(cliente, bd, marcado, sucursal, dia, codigo):
    assert quitar(cliente, sucursal, dia).status_code == codigo
    assert len(marcados(bd)) == 1 and len(anotaciones(bd)) == 1


def test_si_la_bitacora_falla_el_dia_no_se_quita(cliente, bd, marcado, monkeypatch):
    def falla(*args, **kwargs):
        raise RuntimeError("sin bitácora")

    monkeypatch.setattr("app.aviso.registrar", falla)
    with pytest.raises(RuntimeError):
        quitar(cliente)
    assert len(marcados(bd)) == 1


# --- Cambiar el motivo -------------------------------------------------------------

def test_marcar_por_primera_vez_queda_en_la_bitacora(bd, marcado):
    (nota,) = anotaciones(bd)
    assert (nota["sucursal_id"], nota["usuario_id"], nota["accion"], nota["antes"], nota["despues"]) == (
        1, id_de(bd, "supervisor"), "marcar-dia-especial", None, "feriado"
    )
    assert LUNES.isoformat() in nota["detalle"]


def test_si_la_bitacora_falla_el_dia_no_se_marca(cliente, bd, lunes_hoy, monkeypatch):
    def falla(*args, **kwargs):
        raise RuntimeError("sin bitácora")

    monkeypatch.setattr("app.aviso.registrar", falla)
    entrar(cliente, "supervisor")
    with pytest.raises(RuntimeError):
        marcar(cliente, "feriado")
    assert marcados(bd) == []


def test_el_historial_dice_que_se_hizo_con_el_dia(cliente, marcado):
    assert marcar(cliente, "promocion").status_code == 200
    assert quitar(cliente).status_code == 200
    texto = cliente.get("/historial").text
    for accion in ("Marcó un día especial", "Cambió un día especial", "Quitó un día especial"):
        assert accion in texto


def test_cambiar_el_motivo_queda_en_la_bitacora(cliente, bd, marcado):
    assert marcar(cliente, "promocion").status_code == 200
    assert [d["motivo"] for d in marcados(bd)] == ["promocion"]
    _, nota = anotaciones(bd)
    assert (nota["accion"], nota["antes"], nota["despues"]) == ("cambiar-dia-especial", "feriado", "promocion")
    assert nota["usuario_id"] == id_de(bd, "supervisor")


def test_repetir_el_mismo_motivo_no_cambia_nada(cliente, bd, marcado):
    antes = marcados(bd)
    assert marcar(cliente, "feriado").status_code == 200
    assert marcados(bd) == antes and len(anotaciones(bd)) == 1


def test_si_la_bitacora_falla_el_motivo_no_cambia(cliente, bd, marcado, monkeypatch):
    def falla(*args, **kwargs):
        raise RuntimeError("sin bitácora")

    monkeypatch.setattr("app.aviso.registrar", falla)
    with pytest.raises(RuntimeError):
        marcar(cliente, "promocion")
    assert [d["motivo"] for d in marcados(bd)] == ["feriado"]


# --- La pantalla -------------------------------------------------------------------

def test_la_pantalla_sin_sesion_manda_al_login(cliente):
    respuesta = cliente.get("/dias-especiales", follow_redirects=False)
    assert respuesta.status_code == 303 and respuesta.headers["location"] == "/login"


@pytest.mark.parametrize("usuario", ["trabajador", "barra", "salon", "encargado"])
def test_la_pantalla_es_solo_del_supervisor(cliente, usuario):
    entrar(cliente, usuario)
    assert cliente.get("/dias-especiales").status_code == 403


def test_la_pantalla_lista_lo_marcado_y_permite_marcar_y_quitar(cliente, marcado):
    texto = cliente.get("/dias-especiales").text
    assert 'id="marcar"' in texto
    for valor in ('value="feriado"', 'value="promocion"', 'value="1"', 'value="2"'):
        assert valor in texto
    boton = re.search(r"<button[^>]*data-quitar[^>]*>", texto)
    assert boton
    assert 'data-sucursal="1"' in boton.group(0) and f'data-dia="{LUNES}"' in boton.group(0)
    assert "lunes 28 de diciembre" in texto and "Feriado" in texto and "Local Centro" in texto


def test_la_pantalla_sin_dias_marcados(cliente):
    entrar(cliente, "supervisor")
    texto = cliente.get("/dias-especiales").text
    assert "No hay días marcados" in texto and "data-quitar data-" not in texto
