"""Pantalla del supervisor: todas las sucursales de un vistazo (GET /supervisor).

Por ahora solo muestra lo gastado en el día, calculado por recetas.
"""
import sqlite3
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.cargas import jornada_de
from app.cierres import MOTIVOS, cierre_del_dia
from app.db import conectar
from app.paginas import NOMBRES_AREA, fecha_larga, plantillas
from app.paneles import AREAS, consumo_del_dia, ultimas_cargas
from app.sesion import exigir_fecha, usuario_de_sesion

router = APIRouter(include_in_schema=False)


def ahora() -> datetime:
    """La hora de hoy. Aparte para poder fijarla en las pruebas."""
    return datetime.now()


def _hoy() -> datetime:
    return ahora()


def jornadas_con_ventas(conexion: sqlite3.Connection) -> list[str]:
    """Días con consumo guardado en cualquier sucursal, el más nuevo primero."""
    filas = conexion.execute("SELECT DISTINCT jornada FROM consumo_diario ORDER BY jornada DESC")
    return [f["jornada"] for f in filas]


def _estado_de_ventas(conexion: sqlite3.Connection, sucursal_id: int, jornada: str) -> dict:
    """Cargadas, incompleta o sin ventas, según el consumo guardado y la última carga del día."""
    hay_consumo = conexion.execute(
        "SELECT 1 FROM consumo_diario WHERE sucursal_id = ? AND jornada = ? LIMIT 1",
        (sucursal_id, jornada),
    ).fetchone()
    if not hay_consumo:
        return {"estado": "sin_ventas", "usuario": None, "hora": None, "lineas": 0}
    carga = conexion.execute(
        "SELECT c.id, c.subida_en, c.incompleta, u.nombre_usuario"
        " FROM carga c JOIN usuario u ON u.id = c.usuario_id"
        " WHERE c.id = (SELECT MAX(carga_id) FROM venta WHERE sucursal_id = ? AND jornada = ?)",
        (sucursal_id, jornada),
    ).fetchone()
    if carga is None:  # el detalle de ventas ya se borró; queda el resumen de consumo
        return {"estado": "cargadas", "usuario": None, "hora": None, "lineas": 0}
    # Líneas de esta sucursal: una carga del supervisor puede traer varias sucursales.
    lineas = conexion.execute(
        "SELECT COUNT(*) FROM venta WHERE carga_id = ? AND sucursal_id = ?", (carga["id"], sucursal_id)
    ).fetchone()[0]
    return {
        "estado": "incompleta" if carga["incompleta"] else "cargadas",
        "usuario": carga["nombre_usuario"],
        "hora": carga["subida_en"][11:16],
        "lineas": lineas,
    }


def panorama(conexion: sqlite3.Connection, jornada: str, ahora: datetime | None = None) -> list[dict]:
    """Una entrada por sucursal: estado de las ventas del día y prioridad 1 de cada área."""
    momento = ahora or _hoy()
    ayer = (jornada_de(momento) - timedelta(days=1)).isoformat()
    resultado = []
    for s in conexion.execute("SELECT id, nombre, enfoque FROM sucursal ORDER BY id").fetchall():
        datos = {"id": s["id"], "nombre": s["nombre"], "enfoque": s["enfoque"]}
        datos.update(_estado_de_ventas(conexion, s["id"], jornada))
        datos["cierre"] = None
        if datos["estado"] == "sin_ventas":
            datos["cierre"] = cierre_del_dia(conexion, s["id"], jornada)
            if datos["cierre"]:
                datos["estado"] = "cerrado"
        datos["falta_ayer"] = datos["estado"] == "sin_ventas" and jornada == ayer
        datos["areas"] = []
        for area in AREAS:
            prioridad_1 = consumo_del_dia(conexion, s["id"], jornada, area)[1]
            if prioridad_1:
                datos["areas"].append(
                    {"area": area, "nombre": NOMBRES_AREA[area], "insumos": prioridad_1}
                )
        resultado.append(datos)
    return resultado


@router.get("/supervisor")
def pagina_supervisor(request: Request, jornada: str | None = None):
    usuario = usuario_de_sesion(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    if usuario["rol"] != "supervisor":
        raise HTTPException(status_code=403, detail="Esta pantalla es solo para el supervisor")
    if jornada is not None:
        exigir_fecha(jornada)

    conexion = conectar()
    try:
        dias = jornadas_con_ventas(conexion)
        ayer = (jornada_de(_hoy()) - timedelta(days=1)).isoformat()
        if jornada is None:
            # Si nadie vendió ayer se abre en ayer, para que salga el aviso (o el cierre).
            jornada = dias[0] if ayer in dias else ayer
        sucursales = panorama(conexion, jornada, ahora=_hoy())
        cargas = ultimas_cargas(conexion, None, limite=10)
    finally:
        conexion.close()

    opciones = sorted({*dias, ayer, jornada}, reverse=True)
    return plantillas.TemplateResponse(
        request,
        "supervisor.html",
        {
            "usuario": usuario,
            "jornada": jornada,
            "jornada_larga": fecha_larga(jornada),
            "jornadas": [(j, fecha_larga(j)) for j in opciones],
            "sucursales": sucursales,
            "motivos": MOTIVOS,
            "cargas": cargas,
        },
    )
