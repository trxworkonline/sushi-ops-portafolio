"""Páginas de v0.1: inicio de sesión y ficha del usuario."""
from datetime import date
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.db import conectar, listar_sucursales
from app.paneles import AREAS, consumo_del_dia, jornadas_disponibles, ultimas_cargas
from app.sesion import exigir_fecha, exigir_sucursal_propia, usuario_de_sesion

plantillas = Jinja2Templates(directory=Path(__file__).parent / "templates")
router = APIRouter(include_in_schema=False)  # no aparecen en /docs


@router.get("/")
def raiz(request: Request):
    destino = "/inicio" if usuario_de_sesion(request) else "/login"
    return RedirectResponse(destino, status_code=303)


@router.get("/login")
def pagina_login(request: Request):
    if usuario_de_sesion(request):
        return RedirectResponse("/inicio", status_code=303)
    return plantillas.TemplateResponse(request, "login.html", {})


@router.get("/inicio")
def pagina_inicio(request: Request):
    usuario = usuario_de_sesion(request)
    if usuario is None:
        # Sin sesión, la página lleva al inicio de sesión.
        return RedirectResponse("/login", status_code=303)
    conexion = conectar()
    sucursales = listar_sucursales(conexion)
    conexion.close()
    return plantillas.TemplateResponse(
        request, "inicio.html", {"usuario": usuario, "sucursales": sucursales}
    )


@router.get("/subir")
def pagina_subir(request: Request):
    usuario = usuario_de_sesion(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    if usuario["rol"] not in ("encargado", "supervisor"):
        return RedirectResponse("/inicio", status_code=303)  # el trabajador no sube ventas
    return plantillas.TemplateResponse(request, "subir.html", {"usuario": usuario})


# Qué áreas ve cada rol. La cocina no ve los tragos, la barra no ve la comida y el salón solo ve la mesa.
AREAS_POR_ROL = {
    "trabajador": ("cocina",),
    "barra": ("barra",),
    "salon": ("salon",),
    "encargado": ("cocina", "barra", "salon"),
    "supervisor": ("cocina", "barra", "salon"),
}

NOMBRES_AREA = {"cocina": "Cocina", "barra": "Barra", "salon": "Salón"}

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def fecha_larga(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]}"


@router.get("/panel")
def pagina_panel(
    request: Request,
    sucursal: int | None = None,
    jornada: str | None = None,
    area: str | None = None,
):
    """Consumo de insumos de un día. Cada rol ve lo suyo: la sucursal propia, o todas si es supervisor,
    y el área que le toca (cocina, barra o las dos)."""
    usuario = usuario_de_sesion(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    es_supervisor = usuario["rol"] == "supervisor"
    exigir_sucursal_propia(usuario, sucursal)
    if area is not None and area not in AREAS:
        raise HTTPException(status_code=400, detail="El área debe ser cocina, barra o salon")
    areas_permitidas = AREAS_POR_ROL[usuario["rol"]]
    if area is None:
        area = areas_permitidas[0]
    elif area not in areas_permitidas:
        raise HTTPException(status_code=403, detail="No tienes acceso a esa área")
    if jornada is not None:
        exigir_fecha(jornada)

    conexion = conectar()
    try:
        sucursales = listar_sucursales(conexion)
        sucursal_id = usuario["sucursal_id"] or sucursal or sucursales[0]["id"]
        if sucursal_id not in {s["id"] for s in sucursales}:
            raise HTTPException(status_code=404, detail="Sucursal no encontrada")
        jornadas = jornadas_disponibles(conexion, sucursal_id)
        jornada = jornada or (jornadas[0] if jornadas else None)
        grupos = consumo_del_dia(conexion, sucursal_id, jornada, area) if jornada else None
        cargas = []
        if usuario["rol"] in ("encargado", "supervisor"):
            cargas = ultimas_cargas(conexion, None if es_supervisor else sucursal_id, limite=10)
    finally:
        conexion.close()

    return plantillas.TemplateResponse(
        request,
        "panel.html",
        {
            "usuario": usuario,
            "sucursales": sucursales,
            "sucursal_id": sucursal_id,
            "sucursal_nombre": next(s["nombre"] for s in sucursales if s["id"] == sucursal_id),
            "jornada": jornada,
            "jornada_larga": fecha_larga(jornada) if jornada else None,
            "jornadas": [(j, fecha_larga(j)) for j in jornadas],
            "grupos": grupos,
            "cargas": cargas,
            "ultima_incompleta": bool(cargas and cargas[0]["incompleta"]),
            "es_supervisor": es_supervisor,
            "area": area,
            "nombres_area": NOMBRES_AREA,
            "areas": areas_permitidas,
            "puede_subir": usuario["rol"] in ("encargado", "supervisor"),
        },
    )
