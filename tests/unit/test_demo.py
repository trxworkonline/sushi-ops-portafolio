"""`python -m app.demo`: datos de hoy para ver los cuatro niveles del aviso."""
from datetime import datetime

from app import db as modulo_db
from app.seguridad import hashear_clave
from conftest import CLAVE

HOY = datetime(2026, 12, 26, 10, 0)
NIVELES = {"falta", "poco", "alcanza", "sobra"}


def foto(conexion):
    tablas = ("usuario", "venta", "consumo_diario", "conteo", "recepcion")
    return {t: [tuple(f) for f in conexion.execute(f"SELECT * FROM {t} ORDER BY 1, 2, 3")] for t in tablas}


def test_la_demo_muestra_los_cuatro_niveles_y_se_puede_repetir(cliente):
    from app import demo

    conexion = modulo_db.conectar()
    with conexion:
        conexion.execute(
            "INSERT INTO usuario (nombre_usuario, clave_hash, rol, sucursal_id)"
            " VALUES ('encargado2', ?, 'encargado', 2)",
            (hashear_clave(CLAVE),),
        )
    usuarios = foto(conexion)["usuario"]

    demo.cargar(conexion, HOY)  # sin ventas: completa el historial
    primera = foto(conexion)
    demo.cargar(conexion, HOY)

    assert foto(conexion) == primera
    assert primera["usuario"] == usuarios
    assert primera["venta"] and primera["recepcion"]
    conexion.close()

    assert cliente.post("/api/login", json={"usuario": "supervisor", "clave": CLAVE}).status_code == 200
    for sucursal in (1, 2):
        insumos = cliente.get(f"/api/sucursales/{sucursal}/alcanza?dia={HOY.date()}").json()["insumos"]
        for area in ("cocina", "barra", "salon"):
            niveles = [i["nivel"] for i in insumos if i["area"] == area]
            if area == "salon" and sucursal == 1:  # son 4 insumos: uno por nivel
                assert set(niveles) == NIVELES
            elif area == "salon":
                assert niveles.count("sin-contar") == 2
            else:
                assert set(niveles) == NIVELES | {"sin-contar"}
                assert niveles.count("sin-contar") == 2
