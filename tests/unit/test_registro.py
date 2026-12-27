"""Pruebas de v1.0: contar, recepciones, cantidades del salón e historial.

Reglas en docs/relevamiento/decisiones-v1.0.md.
"""
import sqlite3

import pytest

from app import db as modulo_db
from tests.unit.test_aviso import anotar, de_area, fila, historia, lunes_hoy  # noqa: F401
from tests.unit.test_gasto import LUNES, bd  # noqa: F401
from tests.unit.test_ruta_cargas import entrar

ARROZ, SALMON, NORI, PULPA, SOYA_MESA = "I01", "I03", "I02", "I41", "I100"


def escribir(cliente, que, insumo, texto, sucursal=1):
    return cliente.post(
        f"/api/sucursales/{sucursal}/{que}/escrito", json={"insumo_id": insumo, "texto": texto}
    )


def recepciones(cliente, sucursal=1):
    return cliente.get(f"/api/sucursales/{sucursal}/recepciones")


def borrar(cliente, recepcion_id, sucursal=1):
    return cliente.delete(f"/api/sucursales/{sucursal}/recepciones/{recepcion_id}")


def esperar(cliente, insumo, texto, sucursal=1):
    return cliente.put(
        f"/api/sucursales/{sucursal}/esperados", json={"insumo_id": insumo, "texto": texto}
    )


def bitacora(bd):
    return [dict(f) for f in bd.execute("SELECT * FROM bitacora ORDER BY id")]


def una_recepcion(cliente, insumo=SALMON, cantidad=500, usuario="trabajador"):
    entrar(cliente, usuario)
    assert anotar(cliente, "recepciones", insumo, cantidad).status_code == 200
    return recepciones(cliente).json()["recepciones"][-1]["id"]


# --- Escribir en kg y litros ----------------------------------------------------

def test_escribir_en_kilos_guarda_gramos(cliente, bd, lunes_hoy):
    entrar(cliente, "trabajador")
    respuesta = escribir(cliente, "conteos", SALMON, "2.500")
    assert respuesta.status_code == 200
    assert respuesta.json()["cantidad"] == 2500
    assert respuesta.json()["en_palabras"] == "2 kilos y 500 gramos"
    assert bd.execute("SELECT cantidad FROM conteo").fetchone()[0] == 2500


def test_escribir_mal_no_guarda_y_explica(cliente, bd, lunes_hoy):
    entrar(cliente, "trabajador")
    respuesta = escribir(cliente, "conteos", NORI, "2,5")
    assert respuesta.status_code == 422
    assert "entero" in respuesta.json()["detail"]
    assert bd.execute("SELECT COUNT(*) FROM conteo").fetchone()[0] == 0


def test_una_recepcion_escrita_no_puede_ser_cero(cliente, bd, lunes_hoy):
    entrar(cliente, "trabajador")
    respuesta = escribir(cliente, "recepciones", SALMON, "0")
    assert respuesta.status_code == 422
    assert "mayor que cero" in respuesta.json()["detail"]


def test_la_vista_previa_dice_lo_que_se_va_a_guardar(cliente, lunes_hoy):
    entrar(cliente, "trabajador")
    normal = cliente.get(f"/api/cantidad?insumo_id={SALMON}&texto=2.500").json()
    assert normal == {"cantidad": 2500, "en_palabras": "2 kilos y 500 gramos", "grande": False}
    assert cliente.get(f"/api/cantidad?insumo_id={SALMON}&texto=2500").json()["grande"] is True


def test_la_vista_previa_pide_sesion(cliente):
    assert cliente.get(f"/api/cantidad?insumo_id={SALMON}&texto=1").status_code == 401


# --- Quién cuenta ----------------------------------------------------------------

@pytest.mark.parametrize("que", ["conteos", "recepciones"])
def test_el_supervisor_no_cuenta(cliente, lunes_hoy, que):
    entrar(cliente, "supervisor")
    assert anotar(cliente, que, SALMON, 5).status_code == 403
    assert escribir(cliente, que, SALMON, "5").status_code == 403


def test_escribir_respeta_el_area(cliente, lunes_hoy):
    entrar(cliente, "barra")
    assert escribir(cliente, "conteos", SALMON, "1").status_code == 403


# --- Historial de conteos ---------------------------------------------------------

def test_el_primer_conteo_no_es_un_cambio(cliente, bd, lunes_hoy):
    entrar(cliente, "trabajador")
    anotar(cliente, "conteos", SALMON, 8000)
    anotar(cliente, "conteos", SALMON, 8000)
    assert bitacora(bd) == []


def test_cambiar_un_conteo_queda_en_la_bitacora(cliente, bd, lunes_hoy):
    entrar(cliente, "trabajador")
    anotar(cliente, "conteos", SALMON, 8000)
    entrar(cliente, "encargado")
    anotar(cliente, "conteos", SALMON, 9500)
    [linea] = bitacora(bd)
    quien = bd.execute("SELECT id FROM usuario WHERE nombre_usuario = 'encargado'").fetchone()[0]
    assert (linea["accion"], linea["detalle"], linea["antes"], linea["despues"]) == (
        "cambiar-conteo", "Salmón procesado", "8 kilos", "9 kilos y 500 gramos"
    )
    assert (linea["sucursal_id"], linea["usuario_id"]) == (1, quien)
    assert linea["anotado_en"] == f"{LUNES}T09:00:00"


def test_si_falla_la_bitacora_no_cambia_el_conteo(cliente, bd, lunes_hoy, monkeypatch):
    entrar(cliente, "trabajador")
    anotar(cliente, "conteos", SALMON, 8000)

    def fallar(*args, **kwargs):
        raise RuntimeError("sin bitácora")

    monkeypatch.setattr("app.aviso.registrar", fallar)
    with pytest.raises(RuntimeError):
        anotar(cliente, "conteos", SALMON, 1)
    assert bd.execute("SELECT cantidad FROM conteo").fetchone()[0] == 8000


# --- Recepciones de hoy -------------------------------------------------------------

def test_cada_area_ve_sus_recepciones_de_hoy(cliente, bd, lunes_hoy):
    una_recepcion(cliente, SALMON)
    una_recepcion(cliente, PULPA, usuario="barra")
    assert [r["insumo_id"] for r in recepciones(cliente).json()["recepciones"]] == [PULPA]
    entrar(cliente, "encargado")
    assert [r["insumo_id"] for r in recepciones(cliente).json()["recepciones"]] == [SALMON, PULPA]


def test_el_supervisor_no_ve_la_lista_para_anotar(cliente, lunes_hoy):
    entrar(cliente, "supervisor")
    assert recepciones(cliente).status_code == 403


def test_borrada_deja_de_sumar_pero_queda_guardada(cliente, bd, lunes_hoy):
    historia(bd, SALMON)
    entrar(cliente, "trabajador")
    anotar(cliente, "conteos", SALMON, 1000)
    recepcion = una_recepcion(cliente, SALMON, 500)
    assert borrar(cliente, recepcion).status_code == 200
    assert fila(cliente, SALMON)["hay"] == 1000
    assert recepciones(cliente).json()["recepciones"] == []
    guardada = bd.execute("SELECT cantidad, borrada_en, borrada_por FROM recepcion").fetchone()
    assert guardada["cantidad"] == 500 and guardada["borrada_en"] and guardada["borrada_por"]
    [linea] = bitacora(bd)
    assert (linea["accion"], linea["antes"], linea["despues"]) == ("borrar-recepcion", "500 gramos", None)


def test_borrar_dos_veces_409_y_una_sola_linea(cliente, bd, lunes_hoy):
    recepcion = una_recepcion(cliente)
    borrar(cliente, recepcion)
    assert borrar(cliente, recepcion).status_code == 409
    assert len(bitacora(bd)) == 1


@pytest.mark.parametrize("usuario, codigo", [("barra", 403), ("salon", 403), ("supervisor", 403)])
def test_borrar_con_los_mismos_permisos(cliente, lunes_hoy, usuario, codigo):
    recepcion = una_recepcion(cliente)
    entrar(cliente, usuario)
    assert borrar(cliente, recepcion).status_code == codigo


def test_borrar_sin_sesion_401(cliente):
    assert borrar(cliente, 1).status_code == 401


def test_no_se_borra_la_de_otra_sucursal(cliente, bd, lunes_hoy):
    recepcion = una_recepcion(cliente)
    assert borrar(cliente, recepcion, sucursal=2).status_code == 403
    bd.execute("UPDATE recepcion SET sucursal_id = 2")
    bd.commit()
    assert borrar(cliente, recepcion).status_code == 404


def test_solo_se_borra_lo_de_hoy(cliente, bd, lunes_hoy):
    recepcion = una_recepcion(cliente)
    bd.execute("UPDATE recepcion SET jornada = '2020-01-01'")
    bd.commit()
    assert borrar(cliente, recepcion).status_code == 409


# --- Cantidad esperada del salón -----------------------------------------------------

def test_la_cantidad_esperada_hace_de_promedio(cliente, bd, lunes_hoy):
    entrar(cliente, "encargado")
    assert esperar(cliente, SOYA_MESA, "10").status_code == 200
    anotar(cliente, "conteos", SOYA_MESA, 7999)
    resultado = fila(cliente, SOYA_MESA)
    assert (resultado["promedio"], resultado["nivel"], resultado["diferencia"]) == (10000, "falta", 2001)
    assert resultado["confiable"] is True and resultado["area"] == "salon"


def test_la_cantidad_esperada_es_por_sucursal(cliente, lunes_hoy):
    entrar(cliente, "supervisor")
    esperar(cliente, SOYA_MESA, "10", sucursal=2)
    assert fila(cliente, SOYA_MESA) is None


def test_cocina_no_ve_los_insumos_del_salon(cliente, lunes_hoy):
    entrar(cliente, "encargado")
    esperar(cliente, SOYA_MESA, "10")
    entrar(cliente, "trabajador")
    assert fila(cliente, SOYA_MESA) is None


@pytest.mark.parametrize("usuario", ["trabajador", "barra", "salon"])
def test_un_area_no_cambia_la_cantidad_esperada(cliente, lunes_hoy, usuario):
    entrar(cliente, usuario)
    assert esperar(cliente, SOYA_MESA, "10").status_code == 403


def test_el_encargado_no_cambia_la_de_otra_sucursal(cliente, lunes_hoy):
    entrar(cliente, "encargado")
    assert esperar(cliente, SOYA_MESA, "10", sucursal=2).status_code == 403


@pytest.mark.parametrize("insumo, texto, codigo", [
    (SALMON, "1", 422), (SOYA_MESA, "0", 422), (SOYA_MESA, "nada", 422), ("I999", "1", 404),
])
def test_cantidad_esperada_invalida(cliente, lunes_hoy, insumo, texto, codigo):
    entrar(cliente, "encargado")
    assert esperar(cliente, insumo, texto).status_code == codigo


def test_cada_cambio_de_cantidad_esperada_queda_en_la_bitacora(cliente, bd, lunes_hoy):
    entrar(cliente, "encargado")
    esperar(cliente, SOYA_MESA, "10")
    esperar(cliente, SOYA_MESA, "10")
    esperar(cliente, SOYA_MESA, "12,5")
    assert [(l["accion"], l["antes"], l["despues"]) for l in bitacora(bd)] == [
        ("cambiar-esperado", None, "10 litros"),
        ("cambiar-esperado", "10 litros", "12 litros y 500 mililitros"),
    ]


# --- Datos de prueba y bases ya creadas -----------------------------------------------

def test_restaurar_pone_cantidades_del_salon_aun_con_historial(cliente, bd, lunes_hoy):
    from app.seed import restaurar

    entrar(cliente, "encargado")
    esperar(cliente, SOYA_MESA, "10")
    restaurar()
    assert bd.execute("SELECT COUNT(*) FROM esperado").fetchone()[0] == 8  # 4 insumos x 2 locales
    assert bitacora(bd) == []


def test_una_base_anterior_se_actualiza_sin_borrarla(tmp_path, monkeypatch):
    ruta = tmp_path / "vieja.db"
    vieja = sqlite3.connect(ruta)
    vieja.executescript(
        "CREATE TABLE sucursal (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, enfoque TEXT);"
        "INSERT INTO sucursal (nombre, enfoque) VALUES ('Local Centro', 'sala');"
        "CREATE TABLE recepcion (id INTEGER PRIMARY KEY, sucursal_id INTEGER, jornada TEXT,"
        " insumo_id TEXT, cantidad INTEGER, usuario_id INTEGER, anotado_en TEXT);"
        "INSERT INTO recepcion VALUES (1, 1, '2026-12-26', 'I03', 500, 1, 'x');"
    )
    vieja.close()
    monkeypatch.setattr(modulo_db, "RUTA_BD", ruta)
    for _ in range(2):  # actualizar dos veces no falla ni duplica
        conexion = modulo_db.conectar()
        assert conexion.execute("SELECT cantidad, borrada_en FROM recepcion").fetchone()[0] == 500
        assert conexion.execute("SELECT COUNT(*) FROM esperado").fetchone()[0] == 4
        assert conexion.execute("SELECT COUNT(*) FROM bitacora").fetchone()[0] == 0
        conexion.close()
