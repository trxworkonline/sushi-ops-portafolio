"""Pantalla del encargado ("Mi local"): estado de las ventas y lo gastado en el día.

Por ahora solo muestra lo GASTADO según las recetas. El conteo de apertura y el
"tiene / debería tener" son de la versión 1.0.
"""
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.cargas import jornada_de
from app.cierres import cierre_del_dia
from app.db import conectar
from app.paginas import NOMBRES_AREA, fecha_larga, plantillas
from app.paneles import AREAS, consumo_del_dia, jornadas_disponibles, ultimas_cargas
from app.sesion import exigir_fecha, usuario_de_sesion

router = APIRouter(include_in_schema=False)

CARGAS_A_MOSTRAR = 5


def ahora() -> datetime:
    """La hora de hoy. Aparte para poder fijarla en las pruebas."""
    return datetime.now()


def _carga_del_dia(conexion, sucursal_id: int, jornada: str) -> dict | None:
    """La última carga que guardó ventas de ese día en esa sucursal."""
    fila = conexion.execute(
        "SELECT c.id, c.subida_en, c.lineas_guardadas, c.incompleta, u.nombre_usuario"
        " FROM carga c JOIN usuario u ON u.id = c.usuario_id"
        " WHERE c.id = (SELECT MAX(carga_id) FROM venta WHERE sucursal_id = ? AND jornada = ?)",
        (sucursal_id, jornada),
    ).fetchone()
    return dict(fila) if fila else None


@router.get("/encargado")
def pagina_encargado(request: Request, jornada: str | None = None):
    usuario = usuario_de_sesion(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    if usuario["rol"] != "encargado":
        raise HTTPException(status_code=403, detail="Esta pantalla es del encargado")
    if jornada is not None:
        exigir_fecha(jornada)

    sucursal_id = usuario["sucursal_id"]
    ayer = (jornada_de(ahora()) - timedelta(days=1)).isoformat()

    conexion = conectar()
    try:
        con_ventas = jornadas_disponibles(conexion, sucursal_id)
        # Si ayer no tiene ventas, se abre en ayer para que salga el aviso (o el cierre).
        jornada = jornada or (con_ventas[0] if ayer in con_ventas else ayer)
        hay_ventas = jornada in con_ventas
        # El selector lista los días con ventas, más ayer y el día elegido aunque no tengan.
        dias = sorted({*con_ventas, ayer, jornada}, reverse=True)

        cargas = ultimas_cargas(conexion, sucursal_id, limite=CARGAS_A_MOSTRAR)
        cierre = None if hay_ventas else cierre_del_dia(conexion, sucursal_id, jornada)
        if not hay_ventas:
            estado, carga = ("cerrado" if cierre else "sin-ventas"), None
        elif cargas and cargas[0]["incompleta"]:
            estado, carga = "incompleta", cargas[0]
        else:
            estado = "cargadas"
            carga = _carga_del_dia(conexion, sucursal_id, jornada) or (cargas[0] if cargas else None)

        areas = []
        for area in AREAS:
            insumos = consumo_del_dia(conexion, sucursal_id, jornada, area)[1]
            if insumos:
                areas.append({"clave": area, "nombre": NOMBRES_AREA[area], "insumos": insumos})
    finally:
        conexion.close()

    return plantillas.TemplateResponse(
        request,
        "encargado.html",
        {
            "usuario": usuario,
            "sucursal_nombre": usuario["sucursal_nombre"],
            "jornada": jornada,
            "jornada_larga": fecha_larga(jornada),
            "dias": [(d, fecha_larga(d)) for d in dias],
            "estado": estado,
            "carga": carga,
            "cierre": cierre,
            "falta_ayer": estado == "sin-ventas" and jornada == ayer,
            "areas": areas,
            "cargas": cargas,
        },
    )
