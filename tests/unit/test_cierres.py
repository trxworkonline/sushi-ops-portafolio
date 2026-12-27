"""Pruebas del cierre de un día (feriado no laborable o cierre por fuerza mayor).

Se escribieron antes del código.

Decisión de Joan (21-12): si un local no abre, "Falta subir las ventas de ayer" no se
resuelve subiendo nada. El supervisor marca ese día de esa sucursal como cerrado, con un
motivo: "Feriado no laborable" o "Cierre por fuerza mayor", y el aviso se va.
El aviso de ayer debe salir solo: al abrir "Mi local" o "Todas las sucursales", el día por
defecto es ayer si ayer no tiene ventas, aunque haya días más viejos con datos.

Contrato:
    app/cierres.py
      MOTIVOS = {"feriado": "Feriado no laborable", "fuerza_mayor": "Cierre por fuerza mayor"}
      marcar_cierre(conexion, sucursal_id, jornada, motivo, usuario_id, ahora=None)
          ValueError si el motivo no existe; DiaConVentas (ValueError) si ese día ya tiene ventas
          marcar otra vez el mismo día cambia el motivo, no lo duplica
      quitar_cierre(conexion, sucursal_id, jornada) -> True si había uno
      cierre_del_dia(conexion, sucursal_id, jornada) -> {"motivo", "texto", "usuario", "marcado_en"} o None
    POST   /api/cierres  {"sucursal_id", "jornada", "motivo"}
      401 sin sesión · 403 si no es supervisor · 400 motivo o fecha malos · 404 sucursal que no existe
      409 si ese día ya tiene ventas · 200 con {"sucursal_id", "jornada", "motivo"}
    DELETE /api/cierres/{sucursal_id}/{jornada}
      401 · 403 · 404 si no había cierre · 200
"""
from datetime import datetime, timedelta

import pytest

from app import db as modulo_db
from app import mi_local, todas_sucursales
from app.cierres import MOTIVOS, DiaConVentas, cierre_del_dia, marcar_cierre, quitar_cierre
from tests.unit.test_ruta_cargas import entrar, subir, venta
from tests.unit.test_subida_ventas import excel

HOY = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
AYER = (HOY - timedelta(days=1)).strftime("%Y-%m-%d")
HACE_3 = (HOY - timedelta(days=3)).strftime("%Y-%m-%d")
FECHA_VIEJA = (HOY - timedelta(days=3)).strftime("%d/%m/%Y") + " 21:00:00"


@pytest.fixture(autouse=True)
def reloj_fijo(monkeypatch):
    """A mediodía de hoy, la jornada que ya cerró es la de ayer."""
    monkeypatch.setattr(mi_local, "ahora", lambda: HOY)
    monkeypatch.setattr(todas_sucursales, "ahora", lambda: HOY)


@pytest.fixture
def bd(cliente):
    conexion = modulo_db.conectar()
    yield conexion
    conexion.close()


def supervisor_id(bd):
    return bd.execute("SELECT id FROM usuario WHERE nombre_usuario = 'supervisor'").fetchone()[0]


def cargar(cliente, filas, quien="encargado"):
    entrar(cliente, quien)
    assert subir(cliente, excel(filas)).status_code == 200


def cerrar(cliente, sucursal_id=1, jornada=AYER, motivo="feriado"):
    entrar(cliente, "supervisor")
    return cliente.post(
        "/api/cierres", json={"sucursal_id": sucursal_id, "jornada": jornada, "motivo": motivo}
    )


# --- El módulo ---------------------------------------------------------------

def test_los_dos_motivos_tienen_su_texto():
    assert MOTIVOS == {"feriado": "Feriado no laborable", "fuerza_mayor": "Cierre por fuerza mayor"}


def test_marcar_y_leer_un_cierre(bd):
    marcar_cierre(bd, 1, AYER, "feriado", supervisor_id(bd))
    cierre = cierre_del_dia(bd, 1, AYER)
    assert cierre["motivo"] == "feriado"
    assert cierre["texto"] == "Feriado no laborable"
    assert cierre["usuario"] == "supervisor"
    assert cierre["marcado_en"]


def test_un_dia_sin_cierre_devuelve_none(bd):
    assert cierre_del_dia(bd, 1, AYER) is None


def test_el_cierre_es_de_una_sucursal_y_un_dia(bd):
    marcar_cierre(bd, 1, AYER, "feriado", supervisor_id(bd))
    assert cierre_del_dia(bd, 2, AYER) is None
    assert cierre_del_dia(bd, 1, HACE_3) is None


def test_un_motivo_que_no_existe_es_un_error(bd):
    with pytest.raises(ValueError):
        marcar_cierre(bd, 1, AYER, "vacaciones", supervisor_id(bd))


def test_marcar_otra_vez_cambia_el_motivo_sin_duplicar(bd):
    marcar_cierre(bd, 1, AYER, "feriado", supervisor_id(bd))
    marcar_cierre(bd, 1, AYER, "fuerza_mayor", supervisor_id(bd))
    assert cierre_del_dia(bd, 1, AYER)["motivo"] == "fuerza_mayor"
    assert bd.execute("SELECT COUNT(*) FROM dia_cerrado").fetchone()[0] == 1


def test_quitar_un_cierre(bd):
    marcar_cierre(bd, 1, AYER, "feriado", supervisor_id(bd))
    assert quitar_cierre(bd, 1, AYER) is True
    assert cierre_del_dia(bd, 1, AYER) is None
    assert quitar_cierre(bd, 1, AYER) is False


def test_un_dia_con_ventas_no_se_puede_cerrar(cliente, bd):
    cargar(cliente, [venta()])  # ventas de ayer en la sucursal 1
    with pytest.raises(DiaConVentas):
        marcar_cierre(bd, 1, AYER, "feriado", supervisor_id(bd))


def test_las_ventas_de_otra_sucursal_no_impiden_cerrar(cliente, bd):
    cargar(cliente, [venta()])
    marcar_cierre(bd, 2, AYER, "feriado", supervisor_id(bd))  # la sucursal 2 no vendió


# --- La ruta -----------------------------------------------------------------

def test_sin_sesion_responde_401(cliente):
    assert cliente.post("/api/cierres", json={"sucursal_id": 1, "jornada": AYER, "motivo": "feriado"}).status_code == 401
    assert cliente.delete(f"/api/cierres/1/{AYER}").status_code == 401


@pytest.mark.parametrize("rol", ["trabajador", "barra", "salon", "encargado"])
def test_solo_el_supervisor_puede_cerrar_un_dia(cliente, rol):
    entrar(cliente, rol)
    r = cliente.post("/api/cierres", json={"sucursal_id": 1, "jornada": AYER, "motivo": "feriado"})
    assert r.status_code == 403
    assert cliente.delete(f"/api/cierres/1/{AYER}").status_code == 403


def test_el_supervisor_cierra_un_dia(cliente, bd):
    r = cerrar(cliente)
    assert r.status_code == 200
    assert r.json() == {"sucursal_id": 1, "jornada": AYER, "motivo": "feriado"}
    assert cierre_del_dia(bd, 1, AYER)["usuario"] == "supervisor"


def test_motivo_invalido_da_400(cliente):
    assert cerrar(cliente, motivo="vacaciones").status_code == 400


def test_fecha_invalida_da_400(cliente):
    assert cerrar(cliente, jornada="ayer").status_code == 400


@pytest.mark.parametrize("forma", ["sin_guiones", "semana_iso"])
def test_una_fecha_con_otro_formato_no_salta_el_control_de_ventas(cliente, bd, forma):
    cargar(cliente, [venta()])  # ventas de ayer en la sucursal 1
    anio, semana, dia = (HOY - timedelta(days=1)).isocalendar()
    jornada = {"sin_guiones": AYER.replace("-", ""), "semana_iso": f"{anio}-W{semana:02d}-{dia}"}[forma]
    assert cerrar(cliente, jornada=jornada).status_code == 400
    assert bd.execute("SELECT COUNT(*) FROM dia_cerrado").fetchone()[0] == 0


def test_sucursal_que_no_existe_da_404(cliente):
    assert cerrar(cliente, sucursal_id=99).status_code == 404


def test_un_dia_con_ventas_da_409(cliente):
    cargar(cliente, [venta()])
    assert cerrar(cliente).status_code == 409


def test_quitar_el_cierre(cliente, bd):
    cerrar(cliente)
    assert cliente.delete(f"/api/cierres/1/{AYER}").status_code == 200
    assert cierre_del_dia(bd, 1, AYER) is None
    assert cliente.delete(f"/api/cierres/1/{AYER}").status_code == 404


# --- Mi local (encargado) ----------------------------------------------------

def test_el_encargado_ve_el_local_cerrado_y_no_el_aviso_de_ayer(cliente):
    cerrar(cliente, motivo="feriado")
    entrar(cliente, "encargado")
    r = cliente.get(f"/encargado?jornada={AYER}")
    assert r.status_code == 200
    assert 'data-estado="cerrado"' in r.text
    assert "Feriado no laborable" in r.text
    assert "Falta subir las ventas de ayer" not in r.text
    assert 'href="/subir"' not in r.text


def test_el_encargado_ve_el_motivo_de_fuerza_mayor(cliente):
    cerrar(cliente, motivo="fuerza_mayor")
    entrar(cliente, "encargado")
    assert "Cierre por fuerza mayor" in cliente.get(f"/encargado?jornada={AYER}").text


def test_el_cierre_de_otra_sucursal_no_cierra_la_mia(cliente):
    cerrar(cliente, sucursal_id=2)
    entrar(cliente, "encargado")  # sucursal 1
    r = cliente.get(f"/encargado?jornada={AYER}")
    assert "Falta subir las ventas de ayer" in r.text
    assert 'data-estado="cerrado"' not in r.text


def test_al_quitar_el_cierre_vuelve_el_aviso(cliente):
    cerrar(cliente)
    cliente.delete(f"/api/cierres/1/{AYER}")
    entrar(cliente, "encargado")
    assert "Falta subir las ventas de ayer" in cliente.get(f"/encargado?jornada={AYER}").text


def test_si_hay_ventas_el_dia_se_ve_cargado_aunque_tuviera_cierre(cliente, bd):
    marcar_cierre(bd, 1, AYER, "feriado", supervisor_id(bd))
    bd.commit()
    cargar(cliente, [venta()])  # se subieron ventas igual: manda la realidad
    r = cliente.get(f"/encargado?jornada={AYER}")
    assert 'data-estado="cargadas"' in r.text


def test_el_dia_por_defecto_es_ayer_si_ayer_no_tiene_ventas(cliente):
    cargar(cliente, [venta(**{"Fecha y Hora Venta": FECHA_VIEJA})])  # solo hay un día viejo
    r = cliente.get("/encargado")
    assert "Falta subir las ventas de ayer" in r.text
    assert f'value="{AYER}" selected' in r.text


def test_el_dia_por_defecto_es_ayer_tambien_si_esta_cerrado(cliente):
    cargar(cliente, [venta(**{"Fecha y Hora Venta": FECHA_VIEJA})])
    cerrar(cliente)
    entrar(cliente, "encargado")
    r = cliente.get("/encargado")
    assert 'data-estado="cerrado"' in r.text


def test_si_ayer_tiene_ventas_el_dia_por_defecto_es_el_mas_reciente(cliente):
    cargar(cliente, [venta(), venta(**{"Fecha y Hora Venta": FECHA_VIEJA, "Numero del documento": 2})])
    r = cliente.get("/encargado")
    assert f'value="{AYER}" selected' in r.text
    assert "Falta subir" not in r.text


# --- Todas las sucursales (supervisor) ---------------------------------------

def test_el_supervisor_ve_el_boton_de_cerrar_solo_donde_no_hay_ventas(cliente):
    cargar(cliente, [venta()], quien="supervisor")  # solo la sucursal 1 vendió
    r = cliente.get(f"/supervisor?jornada={AYER}")
    assert r.text.count("Marcar como cerrado") == 1  # la 2, que no vendió
    assert "Feriado no laborable" in r.text and "Cierre por fuerza mayor" in r.text


def test_el_supervisor_ve_el_cierre_y_puede_quitarlo(cliente):
    cerrar(cliente, sucursal_id=2, motivo="fuerza_mayor")
    r = cliente.get(f"/supervisor?jornada={AYER}")
    assert "Cerrado" in r.text and "Cierre por fuerza mayor" in r.text
    assert "Quitar cierre" in r.text
    assert "Falta subir las ventas de ayer" in r.text  # la sucursal 1 sigue sin subir
    assert r.text.count("Falta subir las ventas de ayer") == 1  # la 2 ya no lo muestra


def test_el_panorama_marca_el_estado_cerrado(cliente, bd):
    marcar_cierre(bd, 2, AYER, "feriado", supervisor_id(bd))
    bd.commit()
    datos = {s["id"]: s for s in todas_sucursales.panorama(bd, AYER, ahora=HOY)}
    assert datos[2]["estado"] == "cerrado"
    assert datos[2]["falta_ayer"] is False
    assert datos[1]["estado"] == "sin_ventas" and datos[1]["falta_ayer"] is True


def test_el_dia_por_defecto_del_supervisor_es_ayer_si_nadie_vendio_ayer(cliente):
    cargar(cliente, [venta(**{"Fecha y Hora Venta": FECHA_VIEJA})], quien="supervisor")
    r = cliente.get("/supervisor")
    assert f'value="{AYER}" selected' in r.text
    assert "Falta subir las ventas de ayer" in r.text


def test_el_dia_por_defecto_del_supervisor_es_el_mas_reciente_si_ayer_tiene_ventas(cliente):
    cargar(cliente, [venta()], quien="supervisor")
    r = cliente.get("/supervisor")
    assert f'value="{AYER}" selected' in r.text
