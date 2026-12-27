"""Cierre de un día: una sucursal que no abrió (feriado o fuerza mayor).

Sin esto, "Falta subir las ventas de ayer" no tendría salida cuando el local no abrió.
Lo marca el supervisor. Si ese día llega a tener ventas, mandan las ventas.
"""
import sqlite3
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.db import conectar
from app.sesion import exigir_fecha, exigir_sucursal_existente, usuario_de_sesion

MOTIVOS = {"feriado": "Feriado no laborable", "fuerza_mayor": "Cierre por fuerza mayor"}


class DiaConVentas(ValueError):
    """Ese día ya tiene ventas en esa sucursal: no se puede marcar como cerrado."""


def cierre_del_dia(conexion: sqlite3.Connection, sucursal_id: int, jornada: str) -> dict | None:
    fila = conexion.execute(
        "SELECT d.motivo, d.marcado_en, u.nombre_usuario"
        " FROM dia_cerrado d JOIN usuario u ON u.id = d.usuario_id"
        " WHERE d.sucursal_id = ? AND d.jornada = ?",
        (sucursal_id, jornada),
    ).fetchone()
    if fila is None:
        return None
    return {
        "motivo": fila["motivo"],
        "texto": MOTIVOS[fila["motivo"]],
        "usuario": fila["nombre_usuario"],
        "marcado_en": fila["marcado_en"],
    }


def _tiene_ventas(conexion: sqlite3.Connection, sucursal_id: int, jornada: str) -> bool:
    for tabla in ("venta", "consumo_diario"):
        fila = conexion.execute(
            f"SELECT 1 FROM {tabla} WHERE sucursal_id = ? AND jornada = ? LIMIT 1",
            (sucursal_id, jornada),
        ).fetchone()
        if fila:
            return True
    return False


def marcar_cierre(
    conexion: sqlite3.Connection,
    sucursal_id: int,
    jornada: str,
    motivo: str,
    usuario_id: int,
    ahora: datetime | None = None,
) -> None:
    """Marca el día como cerrado. Si ya lo estaba, cambia el motivo."""
    if motivo not in MOTIVOS:
        raise ValueError(f"Motivo desconocido: {motivo!r}")
    if _tiene_ventas(conexion, sucursal_id, jornada):
        raise DiaConVentas(f"La sucursal {sucursal_id} ya tiene ventas el {jornada}")
    marcado = (ahora or datetime.now()).isoformat(timespec="seconds")
    with conexion:
        conexion.execute(
            "INSERT INTO dia_cerrado (sucursal_id, jornada, motivo, usuario_id, marcado_en)"
            " VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT (sucursal_id, jornada) DO UPDATE SET"
            "   motivo = excluded.motivo, usuario_id = excluded.usuario_id, marcado_en = excluded.marcado_en",
            (sucursal_id, jornada, motivo, usuario_id, marcado),
        )


def quitar_cierre(conexion: sqlite3.Connection, sucursal_id: int, jornada: str) -> bool:
    with conexion:
        cursor = conexion.execute(
            "DELETE FROM dia_cerrado WHERE sucursal_id = ? AND jornada = ?", (sucursal_id, jornada)
        )
    return cursor.rowcount > 0


# --- Rutas (solo el supervisor) -------------------------------------------------

router = APIRouter()


class DatosCierre(BaseModel):
    sucursal_id: int
    jornada: str
    motivo: str


def _supervisor(request: Request) -> dict:
    usuario = usuario_de_sesion(request)
    if usuario is None:
        raise HTTPException(status_code=401, detail="Inicia sesión")
    if usuario["rol"] != "supervisor":
        raise HTTPException(status_code=403, detail="Solo el supervisor puede marcar un día como cerrado")
    return usuario


@router.post("/api/cierres")
def marcar(datos: DatosCierre, request: Request):
    usuario = _supervisor(request)
    exigir_fecha(datos.jornada)
    if datos.motivo not in MOTIVOS:
        raise HTTPException(status_code=400, detail="El motivo debe ser feriado o fuerza_mayor")
    conexion = conectar()
    try:
        exigir_sucursal_existente(conexion, datos.sucursal_id)
        try:
            marcar_cierre(conexion, datos.sucursal_id, datos.jornada, datos.motivo, usuario["id"])
        except DiaConVentas:
            raise HTTPException(status_code=409, detail="Ese día ya tiene ventas: no se puede marcar como cerrado")
    finally:
        conexion.close()
    return {"sucursal_id": datos.sucursal_id, "jornada": datos.jornada, "motivo": datos.motivo}


@router.delete("/api/cierres/{sucursal_id}/{jornada}")
def quitar(sucursal_id: int, jornada: str, request: Request):
    _supervisor(request)
    exigir_fecha(jornada)
    conexion = conectar()
    try:
        if not quitar_cierre(conexion, sucursal_id, jornada):
            raise HTTPException(status_code=404, detail="Ese día no estaba marcado como cerrado")
    finally:
        conexion.close()
    return {"sucursal_id": sucursal_id, "jornada": jornada}
