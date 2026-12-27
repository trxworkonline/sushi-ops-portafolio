"""La bitácora guarda quién cambió o borró un dato, cuándo, y qué había antes."""
import sqlite3
from datetime import datetime

from app.bitacora import registrar
from app.db import crear_tablas


def test_guarda_quien_cuando_y_el_valor_anterior():
    bd = sqlite3.connect(":memory:")
    bd.row_factory = sqlite3.Row
    crear_tablas(bd)

    registrar(
        bd, sucursal_id=1, usuario_id=2, momento=datetime(2026, 12, 26, 9, 14, 30, 5),
        accion="cambiar-conteo", detalle="arroz", antes=8000, despues=9000,
    )

    assert [dict(f) for f in bd.execute("SELECT * FROM bitacora")] == [
        {"id": 1, "sucursal_id": 1, "usuario_id": 2, "anotado_en": "2026-12-26T09:14:30",
         "accion": "cambiar-conteo", "detalle": "arroz", "antes": "8000", "despues": "9000"}
    ]
