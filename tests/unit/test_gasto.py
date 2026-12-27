"""Pruebas de v0.3: tipo de día y promedio de gasto.

Escritas antes que app/gasto.py. Las reglas están en
docs/relevamiento/decisiones-v0.3.md.
"""
import importlib
from datetime import date, timedelta

import pytest

from app import db as modulo_db
from tests.unit.test_ruta_cargas import entrar

LUNES = date(2026, 12, 28)   # el día que se quiere preparar
VIERNES = date(2026, 12, 25)


def gasto():
    """Se importa dentro de cada prueba: así cada una falla por separado."""
    return importlib.import_module("app.gasto")


@pytest.fixture
def bd(cliente):
    conexion = modulo_db.conectar()
    yield conexion
    conexion.close()


def anteriores(dia: date, cuantos: int) -> list[date]:
    """Los `cuantos` días de la misma semana antes de `dia`, del más viejo al más nuevo."""
    return [dia - timedelta(weeks=n) for n in range(cuantos, 0, -1)]


def primer_insumo(bd, n=0) -> int:
    return bd.execute("SELECT id FROM insumo ORDER BY id LIMIT 1 OFFSET ?", (n,)).fetchone()[0]


def consumir(bd, dia: date, insumo_id, cantidad, sucursal=1):
    bd.execute(
        "INSERT INTO consumo_diario (sucursal_id, jornada, insumo_id, cantidad) VALUES (?, ?, ?, ?)",
        (sucursal, dia.isoformat(), insumo_id, cantidad),
    )
    bd.commit()


def vender(bd, dia: date, unidades: int, sucursal=1):
    usuario = bd.execute("SELECT id FROM usuario WHERE rol = 'supervisor'").fetchone()[0]
    sku = bd.execute("SELECT sku FROM plato ORDER BY sku LIMIT 1").fetchone()[0]
    carga = bd.execute(
        "INSERT INTO carga (usuario_id, subida_en) VALUES (?, ?)", (usuario, dia.isoformat())
    ).lastrowid
    bd.execute(
        "INSERT INTO venta (carga_id, sucursal_id, documento, fecha_hora, jornada, sku, cantidad,"
        " precio_bruto_unitario) VALUES (?, ?, ?, ?, ?, ?, ?, 1000)",
        (carga, sucursal, f"B-{sucursal}-{dia}", f"{dia}T20:00:00", dia.isoformat(), sku, unidades),
    )
    bd.commit()


def por_insumo(bd, dia, especiales=frozenset(), sucursal=1):
    return gasto().promedios_por_insumo(bd, sucursal, dia, especiales)


# --- Promedio de los últimos 6, con los 3 recientes contando doble ----------

@pytest.mark.parametrize(
    "lunes_nuevos, esperado",
    [(0, 160), (1, 173), (2, 187), (3, 200), (4, 207), (6, 220)],
)
def test_promedio_del_ejemplo_de_las_decisiones(lunes_nuevos, esperado):
    valores = [160] * (6 - lunes_nuevos) + [220] * lunes_nuevos
    assert round(gasto().promedio_ponderado(valores)["promedio"]) == esperado


def test_solo_entran_los_ultimos_6():
    assert gasto().promedio_ponderado([9999] + [100] * 6)["promedio"] == 100


@pytest.mark.parametrize("cuantos, confiable", [(1, False), (3, False), (4, True), (6, True)])
def test_con_menos_de_4_datos_no_es_confiable(cuantos, confiable):
    resultado = gasto().promedio_ponderado([50] * cuantos)
    assert resultado["dias"] == cuantos
    assert resultado["confiable"] is confiable


def test_sin_datos_no_es_cero():
    resultado = gasto().promedio_ponderado([])
    assert resultado["promedio"] is None
    assert resultado["confiable"] is False


# --- Tipo de un día por unidades (valores límite) ----------------------------

@pytest.mark.parametrize(
    "unidades, tipo",
    [(169, "suave"), (170, "normal"), (249, "normal"), (250, "fuerte")],
)
def test_bordes_de_suave_normal_y_fuerte(unidades, tipo):
    assert gasto().tipo_por_unidades(unidades, tipico=200) == tipo


# --- Tipo de un día que viene ------------------------------------------------

@pytest.mark.parametrize("dias_despues", [0, 1, 2])  # viernes, sábado, domingo
def test_fin_de_semana_es_fuerte(bd, dias_despues):
    dia = VIERNES + timedelta(days=dias_despues)
    assert gasto().tipo_de_dia(bd, 1, dia, set()) == "fuerte"


def test_feriado_o_promocion_en_lunes_es_fuerte(bd):
    assert gasto().tipo_de_dia(bd, 1, LUNES, {LUNES}) == "fuerte"


def test_lunes_sin_historia_es_normal(bd):
    assert gasto().tipo_de_dia(bd, 1, LUNES, set()) == "normal"


def test_lunes_flojos_se_preparan_como_suave(bd):
    for lunes in anteriores(LUNES, 6):
        vender(bd, lunes, 100)
        for n in (1, 2, 3):  # martes a jueves marcan el día típico en 200
            vender(bd, lunes + timedelta(days=n), 200)
    assert gasto().tipo_de_dia(bd, 1, LUNES, set()) == "suave"


def test_lunes_que_vienen_subiendo_pasan_a_normal(bd):
    for i, lunes in enumerate(anteriores(LUNES, 6)):
        vender(bd, lunes, 100 if i < 2 else 200)
        for n in (1, 2, 3):
            vender(bd, lunes + timedelta(days=n), 200)
    assert gasto().tipo_de_dia(bd, 1, LUNES, set()) == "normal"


# --- Promedio de cada insumo -------------------------------------------------

def test_un_lunes_se_promedia_con_los_lunes(bd):
    insumo = primer_insumo(bd)
    for lunes in anteriores(LUNES, 4):
        consumir(bd, lunes, insumo, 1000)
        consumir(bd, lunes + timedelta(days=1), insumo, 9000)  # martes: no cuenta
    assert por_insumo(bd, LUNES)[insumo]["promedio"] == 1000


def test_cada_sucursal_tiene_su_promedio(bd):
    insumo = primer_insumo(bd)
    for lunes in anteriores(LUNES, 4):
        consumir(bd, lunes, insumo, 1000, sucursal=1)
        consumir(bd, lunes, insumo, 5000, sucursal=2)
    assert por_insumo(bd, LUNES, sucursal=1)[insumo]["promedio"] == 1000


def test_no_usa_el_dia_pedido_ni_los_posteriores(bd):
    insumo = primer_insumo(bd)
    for lunes in anteriores(LUNES, 4):
        consumir(bd, lunes, insumo, 1000)
    consumir(bd, LUNES, insumo, 9000)
    consumir(bd, LUNES + timedelta(weeks=1), insumo, 9000)
    assert por_insumo(bd, LUNES)[insumo]["promedio"] == 1000


def test_un_lunes_sin_ventas_no_baja_el_promedio(bd):
    insumo = primer_insumo(bd)
    lunes = anteriores(LUNES, 5)
    for dia in lunes[:2] + lunes[3:]:  # el tercero no tiene nada cargado
        consumir(bd, dia, insumo, 1000)
    resultado = por_insumo(bd, LUNES)[insumo]
    assert resultado["promedio"] == 1000
    assert resultado["dias"] == 4


def test_insumo_que_no_se_uso_en_un_dia_con_ventas_cuenta_cero(bd):
    a, b = primer_insumo(bd, 0), primer_insumo(bd, 1)
    lunes = anteriores(LUNES, 4)
    for dia in lunes:
        consumir(bd, dia, a, 10)
    consumir(bd, lunes[0], b, 900)  # b solo se usó el lunes más viejo
    resultado = por_insumo(bd, LUNES)[b]
    assert resultado["dias"] == 4
    assert resultado["promedio"] == pytest.approx(900 / 7)  # pesos 1, 2, 2, 2


def test_un_feriado_no_entra_en_el_promedio_del_lunes(bd):
    insumo = primer_insumo(bd)
    lunes = anteriores(LUNES, 5)
    for dia in lunes:
        consumir(bd, dia, insumo, 1000)
    bd.execute("UPDATE consumo_diario SET cantidad = 9000 WHERE jornada = ?", (lunes[-1].isoformat(),))
    bd.commit()
    assert por_insumo(bd, LUNES, {lunes[-1]})[insumo]["promedio"] == 1000


def test_un_feriado_se_prepara_con_el_grupo_de_dias_fuertes(bd):
    insumo = primer_insumo(bd)
    feriados = {LUNES - timedelta(days=d) for d in (40, 30, 20, 10)}
    for dia in feriados:
        consumir(bd, dia, insumo, 5000)
    for lunes in anteriores(LUNES, 4):
        if lunes not in feriados:
            consumir(bd, lunes, insumo, 1000)
    assert por_insumo(bd, LUNES, feriados | {LUNES})[insumo]["promedio"] == 5000


# --- Ruta y permisos ---------------------------------------------------------

URL = f"/api/sucursales/1/gasto?dia={LUNES.isoformat()}"


def test_sin_sesion_401(cliente):
    assert cliente.get(URL).status_code == 401


def test_encargado_no_ve_otra_sucursal(cliente):
    entrar(cliente, "encargado")
    assert cliente.get(URL.replace("/1/", "/2/")).status_code == 403


def test_encargado_ve_el_gasto_de_su_sucursal(cliente, bd):
    insumo = primer_insumo(bd)
    for lunes in anteriores(LUNES, 4):
        consumir(bd, lunes, insumo, 1000)
    entrar(cliente, "encargado")
    respuesta = cliente.get(URL)
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["tipo"] == "normal"
    fila = next(i for i in datos["insumos"] if i["id"] == insumo)
    assert fila["promedio"] == 1000
    assert fila["confiable"] is True


@pytest.mark.parametrize("usuario", ["trabajador", "barra", "salon"])
def test_los_demas_roles_no_ven_el_gasto(cliente, usuario):
    entrar(cliente, usuario)
    assert cliente.get(URL).status_code == 403
