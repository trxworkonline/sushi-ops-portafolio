"""Quién hace la petición (según la cookie de sesión) y lo que las rutas revisan de ella."""
import sqlite3
from datetime import date

from fastapi import HTTPException, Request

from app.db import conectar


def usuario_de_sesion(request: Request) -> dict | None:
    """Devuelve el usuario de la sesión, o None si no hay sesión válida."""
    usuario_id = request.session.get("usuario_id")
    if usuario_id is None:
        return None
    conexion = conectar()
    fila = conexion.execute(
        "SELECT u.id, u.nombre_usuario, u.rol, u.sucursal_id, s.nombre AS sucursal_nombre,"
        " s.enfoque AS sucursal_enfoque"
        " FROM usuario u LEFT JOIN sucursal s ON s.id = u.sucursal_id WHERE u.id = ?",
        (usuario_id,),
    ).fetchone()
    conexion.close()
    if fila is None:
        request.session.clear()
        return None
    return dict(fila)


def exigir_usuario(request: Request) -> dict:
    """Sin sesión válida: 401 (autenticación)."""
    usuario = usuario_de_sesion(request)
    if usuario is None:
        raise HTTPException(status_code=401, detail="Debes iniciar sesión")
    return usuario


def exigir_sucursal_propia(usuario: dict, sucursal_id: int | None) -> None:
    """El supervisor entra a todas; los demás, solo a la suya (403). None: no pidieron ninguna."""
    if usuario["rol"] != "supervisor" and sucursal_id not in (None, usuario["sucursal_id"]):
        raise HTTPException(status_code=403, detail="No tienes acceso a esa sucursal")


def exigir_sucursal_existente(conexion: sqlite3.Connection, sucursal_id: int) -> None:
    if not conexion.execute("SELECT 1 FROM sucursal WHERE id = ?", (sucursal_id,)).fetchone():
        raise HTTPException(status_code=404, detail="Sucursal no encontrada")


def exigir_fecha(texto: str) -> date:
    """Solo AAAA-MM-DD: las jornadas se comparan como texto en la base."""
    try:
        fecha = date.fromisoformat(texto)  # también acepta 20261227 y 2026-W52-7
    except ValueError:
        fecha = None
    if fecha is None or fecha.isoformat() != texto:
        raise HTTPException(status_code=400, detail="La fecha debe ser AAAA-MM-DD")
    return fecha
