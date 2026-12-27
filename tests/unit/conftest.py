"""Piezas compartidas por las pruebas de las rutas."""
import pytest
from fastapi.testclient import TestClient

from app import db as modulo_db
from app.catalogo import cargar_catalogo
from app.main import app
from app.seguridad import hashear_clave

CLAVE = "clave-de-prueba"


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setattr(modulo_db, "RUTA_BD", tmp_path / "prueba.db")
    conexion = modulo_db.conectar()
    modulo_db.crear_tablas(conexion)
    conexion.execute("INSERT INTO sucursal (nombre, enfoque) VALUES ('Local Centro', 'sala')")
    conexion.execute("INSERT INTO sucursal (nombre, enfoque) VALUES ('Local Costanera', 'delivery')")
    clave = hashear_clave(CLAVE)
    for nombre, rol, suc in [
        ("trabajador", "trabajador", 1),
        ("barra", "barra", 1),
        ("salon", "salon", 1),
        ("encargado", "encargado", 1),
        ("supervisor", "supervisor", None),
    ]:
        conexion.execute(
            "INSERT INTO usuario (nombre_usuario, clave_hash, rol, sucursal_id) VALUES (?, ?, ?, ?)",
            (nombre, clave, rol, suc),
        )
    cargar_catalogo(conexion)
    conexion.commit()
    conexion.close()
    return TestClient(app)
