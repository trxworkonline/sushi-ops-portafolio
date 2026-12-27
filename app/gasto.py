"""Gasto de insumos (v0.3): tipo de día y cuánto se suele gastar.

Las reglas están en docs/relevamiento/decisiones-v0.3.md. Nada se guarda
calculado: el promedio se saca cada vez de las ventas ya subidas.
"""
import sqlite3
from datetime import date, timedelta
from statistics import median

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.cargas import jornada_de
from app.db import conectar, listar_sucursales
from app.mi_local import ahora
from app.paginas import NOMBRES_AREA, fecha_larga, plantillas
from app.paneles import AREAS, formatear_cantidad
from app.sesion import exigir_fecha, exigir_sucursal_existente, exigir_usuario, usuario_de_sesion

VENTANA = 6              # cuántos días entran en el promedio
RECIENTES = 3            # de esos, cuántos cuentan doble
MINIMO_CONFIABLE = 4
DIAS_DEL_TIPICO = 42     # 6 semanas
VIERNES = 4              # date.weekday(): lunes es 0


def promedio_ponderado(valores: list[float]) -> dict:
    """`valores` va del más viejo al más nuevo. Sin datos el promedio es None, no cero."""
    ultimos = valores[-VENTANA:]
    dias = len(ultimos)
    if not dias:
        return {"promedio": None, "dias": 0, "confiable": False}
    pesos = [2 if i >= dias - RECIENTES else 1 for i in range(dias)]
    promedio = sum(v * p for v, p in zip(ultimos, pesos)) / sum(pesos)
    return {"promedio": promedio, "dias": dias, "confiable": dias >= MINIMO_CONFIABLE}


def tipo_por_unidades(unidades: float, tipico: float) -> str:
    """Suave bajo el 85 % del día típico; fuerte desde el 125 %."""
    if unidades * 100 < tipico * 85:
        return "suave"
    if unidades * 100 >= tipico * 125:
        return "fuerte"
    return "normal"


def _unidades_por_dia(conexion, sucursal_id: int, antes_de: date) -> dict[date, int]:
    filas = conexion.execute(
        "SELECT jornada, SUM(cantidad) AS unidades FROM venta"
        " WHERE sucursal_id = ? AND jornada < ? GROUP BY jornada ORDER BY jornada",
        (sucursal_id, antes_de.isoformat()),
    )
    return {date.fromisoformat(f["jornada"]): f["unidades"] for f in filas}


def _dia_tipico(unidades: dict[date, int], dia: date, especiales: set[date]) -> float | None:
    desde = dia - timedelta(days=DIAS_DEL_TIPICO)
    valores = [u for d, u in unidades.items() if d >= desde and d not in especiales]
    return median(valores) if valores else None


def tipo_de_dia(conexion: sqlite3.Connection, sucursal_id: int, dia: date, especiales: set[date]) -> str:
    """Con qué tipo se prepara `dia`. `especiales` son los feriados y promociones."""
    if dia in especiales or dia.weekday() >= VIERNES:
        return "fuerte"
    unidades = _unidades_por_dia(conexion, sucursal_id, dia)
    iguales = promedio_ponderado(
        [u for d, u in unidades.items() if d.weekday() == dia.weekday() and d not in especiales]
    )
    tipico = _dia_tipico(unidades, dia, especiales)
    if not iguales["confiable"] or tipico is None:
        return "normal"
    return tipo_por_unidades(iguales["promedio"], tipico)


def _consumo_por_dia(conexion, sucursal_id: int, antes_de: date) -> dict[date, dict[str, float]]:
    """Del más viejo al más nuevo. Un día sin ventas cargadas no aparece."""
    consumo: dict[date, dict[str, float]] = {}
    for f in conexion.execute(
        "SELECT jornada, insumo_id, cantidad FROM consumo_diario"
        " WHERE sucursal_id = ? AND jornada < ? ORDER BY jornada",
        (sucursal_id, antes_de.isoformat()),
    ):
        consumo.setdefault(date.fromisoformat(f["jornada"]), {})[f["insumo_id"]] = f["cantidad"]
    return consumo


def promedios_por_insumo(
    conexion: sqlite3.Connection, sucursal_id: int, dia: date, especiales: set[date]
) -> dict[str, dict]:
    """Cuánto se suele gastar de cada insumo en un día como `dia`."""
    consumo = _consumo_por_dia(conexion, sucursal_id, dia)
    if dia in especiales:
        # Grupo de días fuertes: feriados, promociones y los que salieron fuertes por unidades.
        unidades = _unidades_por_dia(conexion, sucursal_id, dia)
        tipico = _dia_tipico(unidades, dia, especiales)
        dias = [
            d for d in consumo
            if d in especiales
            or (tipico is not None and d in unidades and tipo_por_unidades(unidades[d], tipico) == "fuerte")
        ]
    else:
        dias = [d for d in consumo if d.weekday() == dia.weekday() and d not in especiales]
    dias = dias[-VENTANA:]
    insumos = {i for d in dias for i in consumo[d]}
    # En un día con ventas, el insumo que no se usó cuenta como cero.
    return {i: promedio_ponderado([consumo[d].get(i, 0) for d in dias]) for i in insumos}


# --- Ruta (Encargado en su sucursal, Supervisor en todas) -------------------------

router = APIRouter()


def leer_fecha(dia: str | None) -> date:
    return exigir_fecha(dia) if dia else jornada_de(ahora())


def dias_especiales(conexion, sucursal_id: int) -> set[date]:
    filas = conexion.execute("SELECT jornada FROM dia_especial WHERE sucursal_id = ?", (sucursal_id,))
    return {date.fromisoformat(f["jornada"]) for f in filas}


def gasto_del_dia(conexion, sucursal_id: int, fecha: date) -> tuple[str, list[dict]]:
    """El tipo de día y los insumos con su promedio, por prioridad y nombre."""
    especiales = dias_especiales(conexion, sucursal_id)
    tipo = tipo_de_dia(conexion, sucursal_id, fecha, especiales)
    promedios = promedios_por_insumo(conexion, sucursal_id, fecha, especiales)
    insumos = [
        {**dict(f), **promedios[f["id"]]}
        for f in conexion.execute(
            "SELECT id, nombre, unidad, area, prioridad, por_paquete FROM insumo ORDER BY prioridad, nombre"
        )
        if f["id"] in promedios
    ]
    return tipo, insumos


@router.get("/promedios", include_in_schema=False)
def pagina_promedios(request: Request, sucursal: int | None = None, dia: str | None = None, area: str = "cocina"):
    usuario = usuario_de_sesion(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    es_supervisor = usuario["rol"] == "supervisor"
    if not es_supervisor and (usuario["rol"] != "encargado" or sucursal not in (None, usuario["sucursal_id"])):
        raise HTTPException(status_code=403, detail="No tienes acceso a los promedios")
    if area not in AREAS:
        raise HTTPException(status_code=400, detail="El área debe ser cocina, barra o salon")
    fecha = leer_fecha(dia)

    conexion = conectar()
    try:
        sucursales = listar_sucursales(conexion)
        sucursal_id = usuario["sucursal_id"] or sucursal or sucursales[0]["id"]
        nombre = next((s["nombre"] for s in sucursales if s["id"] == sucursal_id), None)
        if nombre is None:
            raise HTTPException(status_code=404, detail="Sucursal no encontrada")
        tipo, insumos = gasto_del_dia(conexion, sucursal_id, fecha)
    finally:
        conexion.close()

    grupos = {1: [], 2: [], 3: []}
    for i in insumos:
        if i["area"] == area or (i["area"] == "ambas" and area in ("cocina", "barra")):
            valor, medida = formatear_cantidad(round(i["promedio"]), i["unidad"], i["por_paquete"])
            grupos[i["prioridad"]].append({**i, "valor": valor, "medida": medida})

    return plantillas.TemplateResponse(
        request,
        "promedios.html",
        {
            "sucursales": sucursales,
            "sucursal_id": sucursal_id,
            "sucursal_nombre": nombre,
            "es_supervisor": es_supervisor,
            "dia": fecha.isoformat(),
            "dia_largo": fecha_larga(fecha.isoformat()),
            "tipo": tipo,
            "grupos": grupos,
            "area": area,
            "nombres_area": NOMBRES_AREA,
        },
    )


@router.get("/api/sucursales/{sucursal_id}/gasto")
def ver_gasto(sucursal_id: int, request: Request, dia: str | None = None):
    usuario = exigir_usuario(request)
    if usuario["rol"] != "supervisor" and (
        usuario["rol"] != "encargado" or usuario["sucursal_id"] != sucursal_id
    ):
        raise HTTPException(status_code=403, detail="No tienes acceso al gasto de esa sucursal")
    fecha = leer_fecha(dia)
    conexion = conectar()
    try:
        exigir_sucursal_existente(conexion, sucursal_id)
        tipo, insumos = gasto_del_dia(conexion, sucursal_id, fecha)
    finally:
        conexion.close()
    return {"sucursal_id": sucursal_id, "dia": fecha.isoformat(), "tipo": tipo, "insumos": insumos}
