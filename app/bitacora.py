"""Quién cambió o borró qué, y cuándo. Las filas solo se agregan."""
import sqlite3
from datetime import datetime


def registrar(
    conexion: sqlite3.Connection, *, sucursal_id: int, usuario_id: int, momento: datetime,
    accion: str, detalle: str, antes=None, despues=None,
) -> None:
    """Se llama dentro de la misma transacción que hace el cambio."""
    conexion.execute(
        "INSERT INTO bitacora (sucursal_id, usuario_id, anotado_en, accion, detalle, antes, despues)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (sucursal_id, usuario_id, momento.isoformat(timespec="seconds"), accion, detalle,
         None if antes is None else str(antes), None if despues is None else str(despues)),
    )
