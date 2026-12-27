"""Pruebas de las áreas Cocina y Barra y del rol Barra (v0.2).

Se escribieron antes del código.

Reglas acordadas el 21-12:
- Cada insumo del catálogo trae su área: cocina, barra, ambas (cocina y barra) o salon (mesa).
- Los platos de las categorías "Bebidas" y "Tragos y vinos" son de la barra; el resto, de cocina.
  Un insumo de cocina no puede usarlo un trago, ni uno de barra un plato de comida.
- Los insumos del salón (soya, teriyaki, wasabi y jengibre de la mesa) no llevan receta.
- El jengibre son tres insumos distintos: cocina, barra y mesa.
- Cada área tiene su propia prioridad 1, 2 y 3.
- El Trabajador (cocina) solo ve la comida, Barra solo los tragos, Salon solo la mesa.
  Encargado y Supervisor ven las tres. Barra y Salon no suben ventas.

Contrato:
    insumo.area                                   'cocina' | 'barra' | 'ambas' | 'salon'
    consumo_del_dia(conexion, sucursal, jornada, area=None)   area filtra; sin area, todo
    GET /panel?area=cocina|barra|salon            400 si el área no existe, 403 si no le toca
    leer_catalogo lanza ErrorCatalogo si un insumo tiene un área que no cuadra con sus recetas
"""
from datetime import datetime, timedelta

import pytest

from app import db as modulo_db
from app.catalogo import ErrorCatalogo, leer_catalogo
from app.paneles import consumo_del_dia
from tests.unit.test_ruta_cargas import entrar, subir, venta
from tests.unit.test_subida_ventas import excel

AYER = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")


@pytest.fixture
def bd(cliente):
    conexion = modulo_db.conectar()
    yield conexion
    conexion.close()


def cargar(cliente, filas, quien="encargado"):
    entrar(cliente, quien)
    assert subir(cliente, excel(filas)).status_code == 200


def ids_del_panel(grupos):
    return {i["id"] for g in grupos.values() for i in g}


# --- El área de cada insumo ----------------------------------------------

def area_de(bd, nombre):
    return bd.execute("SELECT area FROM insumo WHERE nombre = ?", (nombre,)).fetchone()[0]


def test_cada_insumo_queda_en_su_area(bd):
    assert area_de(bd, "Pisco") == "barra"
    assert area_de(bd, "Cerveza (botella)") == "barra"
    assert area_de(bd, "Salmón procesado") == "cocina"
    assert area_de(bd, "Limón") == "ambas"  # sushi y tragos
    assert area_de(bd, "Huevo") == "ambas"


def test_el_jengibre_son_tres_insumos_uno_por_area(bd):
    assert area_de(bd, "Jengibre encurtido (cocina)") == "cocina"
    assert area_de(bd, "Jengibre fresco (barra)") == "barra"
    assert area_de(bd, "Jengibre encurtido (mesa)") == "salon"


def test_el_salon_tiene_su_soya_teriyaki_y_wasabi_aparte_de_los_de_cocina(bd):
    assert area_de(bd, "Salsa de soya") == "cocina"
    assert area_de(bd, "Salsa de soya (mesa)") == "salon"
    assert area_de(bd, "Salsa teriyaki (mesa)") == "salon"
    assert area_de(bd, "Wasabi (mesa)") == "salon"


def test_los_insumos_del_salon_no_llevan_receta(bd):
    n = bd.execute(
        "SELECT COUNT(*) FROM receta r JOIN insumo i ON i.id = r.insumo_id WHERE i.area = 'salon'"
    ).fetchone()[0]
    assert n == 0


def test_ningun_insumo_queda_sin_area(bd):
    por_area = dict(bd.execute("SELECT area, COUNT(*) FROM insumo GROUP BY area").fetchall())
    assert set(por_area) == {"cocina", "barra", "ambas", "salon"}
    assert sum(por_area.values()) == bd.execute("SELECT COUNT(*) FROM insumo").fetchone()[0]


def test_el_area_cuadra_con_los_platos_que_usan_cada_insumo(bd):
    # un insumo de barra solo lo usan bebidas y tragos; uno de cocina, solo comida
    en_barra = bd.execute(
        "SELECT DISTINCT i.area FROM insumo i"
        " JOIN receta r ON r.insumo_id = i.id JOIN plato p ON p.id = r.plato_id"
        " WHERE p.categoria IN ('Bebidas', 'Tragos y vinos')"
    ).fetchall()
    assert {f[0] for f in en_barra} <= {"barra", "ambas"}
    en_comida = bd.execute(
        "SELECT DISTINCT i.area FROM insumo i"
        " JOIN receta r ON r.insumo_id = i.id JOIN plato p ON p.id = r.plato_id"
        " WHERE p.categoria NOT IN ('Bebidas', 'Tragos y vinos')"
    ).fetchall()
    assert {f[0] for f in en_comida} <= {"cocina", "ambas"}


# --- El lector del catálogo rechaza áreas que no cuadran -------------------

def catalogo_corto(tmp_path, insumos, platos):
    lineas = ["## Insumos (2)", "", "| id | Insumo | Unidad | Prior. | Vida | Área |", "|---|---|---|---|---|---|"]
    lineas += insumos
    lineas += ["", "## Platos (2)", "", "### Bebidas", "", "| id | Plato | Precio | Receta |", "|---|---|---|---|"]
    lineas += platos
    ruta = tmp_path / "catalogo.md"
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta


def test_un_insumo_de_cocina_usado_en_un_trago_es_un_error(tmp_path):
    ruta = catalogo_corto(tmp_path, ["| I01 | Pisco | ml | 2 | 365 | cocina |"], ["| P01 | Pisco sour | 6.900 | I01 60 |"])
    with pytest.raises(ErrorCatalogo):
        leer_catalogo(ruta)


def test_un_insumo_del_salon_con_receta_es_un_error(tmp_path):
    ruta = catalogo_corto(tmp_path, ["| I01 | Soya (mesa) | ml | 1 | 180 | salon |"], ["| P01 | Pisco sour | 6.900 | I01 60 |"])
    with pytest.raises(ErrorCatalogo):
        leer_catalogo(ruta)


def test_un_area_desconocida_es_un_error(tmp_path):
    ruta = catalogo_corto(tmp_path, ["| I01 | Pisco | ml | 2 | 365 | terraza |"], ["| P01 | Pisco sour | 6.900 | I01 60 |"])
    with pytest.raises(ErrorCatalogo):
        leer_catalogo(ruta)


def test_un_insumo_de_barra_usado_en_un_trago_se_lee_bien(tmp_path):
    ruta = catalogo_corto(tmp_path, ["| I01 | Pisco | ml | 2 | 365 | barra |"], ["| P01 | Pisco sour | 6.900 | I01 60 |"])
    insumos, _, _ = leer_catalogo(ruta)
    assert insumos[0][5] == "barra"


# --- Datos del panel por área --------------------------------------------

def test_el_consumo_de_cocina_no_trae_insumos_de_la_barra(cliente, bd):
    cargar(cliente, [venta(SKU="P82", Cantidad=2)])  # 2 pisco sour
    ids = ids_del_panel(consumo_del_dia(bd, 1, AYER, area="cocina"))
    pisco = bd.execute("SELECT id FROM insumo WHERE nombre = 'Pisco'").fetchone()[0]
    salmon = bd.execute("SELECT id FROM insumo WHERE nombre = 'Salmón procesado'").fetchone()[0]
    assert pisco not in ids and salmon in ids


def test_el_consumo_de_la_barra_no_trae_insumos_de_cocina(cliente, bd):
    cargar(cliente, [venta(SKU="P82", Cantidad=2)])
    grupos = consumo_del_dia(bd, 1, AYER, area="barra")
    por_id = {i["id"]: i for g in grupos.values() for i in g}
    pisco = bd.execute("SELECT id FROM insumo WHERE nombre = 'Pisco'").fetchone()[0]
    salmon = bd.execute("SELECT id FROM insumo WHERE nombre = 'Salmón procesado'").fetchone()[0]
    assert salmon not in por_id
    assert por_id[pisco]["cantidad"] == 120  # 2 x 60 ml


def test_los_insumos_de_ambas_areas_salen_en_las_dos(cliente, bd):
    limon = bd.execute("SELECT id FROM insumo WHERE nombre = 'Limón'").fetchone()[0]
    assert limon in ids_del_panel(consumo_del_dia(bd, 1, AYER, area="cocina"))
    assert limon in ids_del_panel(consumo_del_dia(bd, 1, AYER, area="barra"))


def test_sin_area_el_consumo_trae_todo(cliente, bd):
    todos = ids_del_panel(consumo_del_dia(bd, 1, AYER))
    assert len(todos) == bd.execute("SELECT COUNT(*) FROM insumo").fetchone()[0]


def test_un_area_que_no_existe_lanza_error(bd):
    with pytest.raises(ValueError):
        consumo_del_dia(bd, 1, AYER, area="terraza")


# --- El rol Barra --------------------------------------------------------

def test_la_base_acepta_el_rol_barra_con_sucursal(bd):
    bd.execute(
        "INSERT INTO usuario (nombre_usuario, clave_hash, rol, sucursal_id) VALUES ('b', 'x', 'barra', 2)"
    )


def test_la_base_rechaza_un_barra_sin_sucursal(bd):
    import sqlite3

    with pytest.raises(sqlite3.IntegrityError):
        bd.execute(
            "INSERT INTO usuario (nombre_usuario, clave_hash, rol, sucursal_id) VALUES ('b', 'x', 'barra', NULL)"
        )


# --- Página /panel por área ----------------------------------------------

def test_el_trabajador_ve_comida_y_no_tragos(cliente):
    cargar(cliente, [venta(SKU="P82", Cantidad=2), venta(Cantidad=3, **{"Numero del documento": 2})])
    entrar(cliente, "trabajador")
    r = cliente.get("/panel")
    assert r.status_code == 200
    assert "Camarón apanado" in r.text or "Salsa agridulce" in r.text
    assert "Pisco" not in r.text
    assert "Cerveza" not in r.text


def test_el_trabajador_no_puede_pedir_la_barra(cliente):
    entrar(cliente, "trabajador")
    assert cliente.get("/panel?area=barra").status_code == 403


def test_barra_ve_tragos_y_no_comida(cliente):
    cargar(cliente, [venta(SKU="P82", Cantidad=2), venta(Cantidad=3, **{"Numero del documento": 2})])
    entrar(cliente, "barra")
    r = cliente.get("/panel")
    assert r.status_code == 200
    assert "Pisco" in r.text
    assert "Salsa agridulce" not in r.text
    assert "Salmón" not in r.text


def test_barra_no_puede_pedir_la_cocina(cliente):
    entrar(cliente, "barra")
    assert cliente.get("/panel?area=cocina").status_code == 403


def test_barra_no_puede_pedir_otra_sucursal(cliente):
    entrar(cliente, "barra")
    assert cliente.get("/panel?sucursal=2").status_code == 403


def test_barra_no_ve_el_enlace_de_subir_ni_las_cargas(cliente):
    cargar(cliente, [venta(SKU="P82")])
    entrar(cliente, "barra")
    r = cliente.get("/panel")
    assert "/subir" not in r.text
    assert "Quién subió" not in r.text


def test_barra_no_puede_subir_ventas(cliente):
    entrar(cliente, "barra")
    assert subir(cliente, excel([venta(SKU="P82")])).status_code == 403
    assert cliente.get("/subir", follow_redirects=False).status_code == 303


def test_el_encargado_empieza_en_cocina_y_puede_pasar_a_la_barra(cliente):
    cargar(cliente, [venta(SKU="P82", Cantidad=2), venta(Cantidad=3, **{"Numero del documento": 2})])
    r = cliente.get("/panel")
    assert "Pisco" not in r.text and "Salsa agridulce" in r.text
    assert "area=barra" in r.text  # la pestaña para cambiar
    r = cliente.get("/panel?area=barra")
    assert r.status_code == 200
    assert "Pisco" in r.text and "Salsa agridulce" not in r.text


def test_el_supervisor_ve_las_dos_areas_de_cualquier_sucursal(cliente):
    entrar(cliente, "supervisor")
    assert cliente.get("/panel?area=cocina&sucursal=2").status_code == 200
    assert cliente.get("/panel?area=barra&sucursal=2").status_code == 200


def test_el_trabajador_y_barra_no_ven_pestanas(cliente):
    entrar(cliente, "trabajador")
    assert "area=barra" not in cliente.get("/panel").text
    entrar(cliente, "barra")
    assert "area=cocina" not in cliente.get("/panel").text


def test_un_area_que_no_existe_responde_400(cliente):
    entrar(cliente, "encargado")
    assert cliente.get("/panel?area=terraza").status_code == 400


# --- Cada área tiene su propia prioridad ------------------------------------

def nombres(grupo):
    return {i["nombre"] for i in grupo}


def test_la_barra_tiene_su_propia_prioridad_1(cliente, bd):
    grupos = consumo_del_dia(bd, 1, AYER, area="barra")
    assert {"Jarabe de goma", "Menta", "Pulpa de maracuyá", "Pulpa de frambuesa"} <= nombres(grupos[1])


def test_la_prioridad_1_de_la_barra_no_trae_insumos_de_cocina(cliente, bd):
    grupos = consumo_del_dia(bd, 1, AYER, area="barra")
    assert "Salmón procesado" not in nombres(grupos[1])


def test_el_salon_tiene_su_prioridad_1(cliente, bd):
    grupos = consumo_del_dia(bd, 1, AYER, area="salon")
    assert {"Salsa de soya (mesa)", "Salsa teriyaki (mesa)"} <= nombres(grupos[1])
    assert nombres(grupos[1]) | nombres(grupos[2]) | nombres(grupos[3]) == {
        "Salsa de soya (mesa)", "Salsa teriyaki (mesa)", "Wasabi (mesa)", "Jengibre encurtido (mesa)",
    }


def test_el_consumo_de_cocina_no_trae_insumos_del_salon(cliente, bd):
    todos = nombres([i for g in consumo_del_dia(bd, 1, AYER, area="cocina").values() for i in g])
    assert not {n for n in todos if "(mesa)" in n}


# --- El rol Salón ---------------------------------------------------------

def test_la_base_acepta_el_rol_salon_con_sucursal(bd):
    bd.execute("INSERT INTO usuario (nombre_usuario, clave_hash, rol, sucursal_id) VALUES ('s', 'x', 'salon', 2)")


def test_salon_ve_solo_los_insumos_de_la_mesa(cliente):
    cargar(cliente, [venta(), venta(SKU="P82", **{"Numero del documento": 2})])
    entrar(cliente, "salon")
    r = cliente.get("/panel")
    assert r.status_code == 200
    assert "Salsa de soya (mesa)" in r.text and "Jengibre encurtido (mesa)" in r.text
    assert "Pisco" not in r.text and "Salmón" not in r.text


def test_salon_no_puede_pedir_cocina_ni_barra_ni_otra_sucursal(cliente):
    entrar(cliente, "salon")
    assert cliente.get("/panel?area=cocina").status_code == 403
    assert cliente.get("/panel?area=barra").status_code == 403
    assert cliente.get("/panel?sucursal=2").status_code == 403


def test_salon_no_sube_ventas_ni_ve_pestanas(cliente):
    cargar(cliente, [venta()])
    entrar(cliente, "salon")
    r = cliente.get("/panel")
    assert "/subir" not in r.text and "area=" not in r.text
    assert subir(cliente, excel([venta()])).status_code == 403
    assert cliente.get("/subir", follow_redirects=False).status_code == 303


def test_cocina_y_barra_no_ven_los_insumos_de_la_mesa(cliente):
    cargar(cliente, [venta()])
    for quien in ("trabajador", "barra"):
        entrar(cliente, quien)
        assert "(mesa)" not in cliente.get("/panel").text


def test_el_encargado_y_el_supervisor_pasan_al_salon(cliente):
    cargar(cliente, [venta()])
    assert "area=salon" in cliente.get("/panel").text
    assert "Salsa de soya (mesa)" in cliente.get("/panel?area=salon").text
    entrar(cliente, "supervisor")
    assert cliente.get("/panel?area=salon&sucursal=2").status_code == 200


def test_los_grupos_de_prioridad_sin_insumos_no_se_muestran(cliente):
    cargar(cliente, [venta()])
    entrar(cliente, "salon")
    r = cliente.get("/panel")
    assert "Prioridad 1" in r.text
    assert "Prioridad 3" not in r.text  # el salón no tiene insumos de prioridad 3

