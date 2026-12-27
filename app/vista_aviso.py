"""Pantalla del aviso y días especiales (v1.0).

El aviso no se calcula aquí: se le pide a la misma función de GET /alcanza.
"""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from app import aviso
from app.cargas import jornada_de
from app.db import conectar, listar_sucursales
from app.paginas import AREAS_POR_ROL, NOMBRES_AREA, fecha_larga, plantillas
from app.paneles import formatear_cantidad
from app.sesion import exigir_sucursal_propia, usuario_de_sesion

# La palabra y el signo dicen el nivel aunque no se distingan los colores.
NIVELES = {
    "falta": ("✖", "Falta"),
    "poco": ("▲", "Falta poco"),
    "sin-contar": ("?", "Sin contar"),
    "sobra": ("■", "No hagas más"),
    "alcanza": ("✓", "Alcanza"),
}
ORDEN = list(NIVELES)  # primero lo que pide hacer algo
MOTIVOS_ESPECIALES = {"feriado": "Feriado", "promocion": "Promoción"}

router = APIRouter(include_in_schema=False)


def _texto(cantidad: int, unidad: str, hacia_arriba: bool = False) -> str:
    """Gramos y ml se ven en kg y L con máximo 2 decimales. Lo que hay y lo que sobra se
    cortan (7999 g no son "8 kg"); lo que falta sube (1 g no es "0 kg")."""
    if unidad not in ("g", "ml"):
        return " ".join(formatear_cantidad(cantidad, unidad))
    centesimas = -(-cantidad // 10) if hacia_arriba else cantidad // 10
    entero, resto = divmod(centesimas, 100)
    numero = f"{entero:,}".replace(",", ".")
    if resto:
        numero += "," + f"{resto:02d}".rstrip("0")
    return f"{numero} {'kg' if unidad == 'g' else 'L'}"


def _tarjeta(insumo: dict) -> dict:
    nivel, unidad = insumo["nivel"], insumo["unidad"]
    signo, palabra = NIVELES[nivel]
    cuanto = None
    if nivel in ("falta", "poco"):
        cuanto = f"Faltan {_texto(insumo['diferencia'], unidad, hacia_arriba=True)}"
    elif nivel == "sobra":
        cuanto = f"Sobran {_texto(insumo['diferencia'], unidad)}"
    return {
        **insumo,
        "signo": signo,
        "palabra": palabra,
        "cuanto": cuanto,
        "hay_texto": None if insumo["hay"] is None else _texto(insumo["hay"], unidad),
        "se_usa": _texto(insumo["promedio"], unidad),
    }


def _por_area(insumos: list[dict], areas: tuple[str, ...]) -> list[dict]:
    """Como en el panel: los insumos de 'ambas' salen en cocina y en barra."""
    grupos = []
    for area in areas:
        tarjetas = sorted(
            (
                _tarjeta(i) for i in insumos
                if i["area"] == area or (i["area"] == "ambas" and area in ("cocina", "barra"))
            ),
            key=lambda i: (ORDEN.index(i["nivel"]), i["prioridad"], i["nombre"]),
        )
        if not tarjetas:
            continue
        # La prioridad 3 no se cuenta cada mañana: queda plegada salvo que alguien la haya contado.
        aparte = [i for i in tarjetas if i["prioridad"] == 3 and i["nivel"] == "sin-contar"]
        grupos.append(
            {
                "clave": area,
                "nombre": NOMBRES_AREA[area],
                "insumos": [i for i in tarjetas if i not in aparte],
                "aparte": aparte,
            }
        )
    return grupos


def _sucursales() -> list[dict]:
    conexion = conectar()
    try:
        return listar_sucursales(conexion)
    finally:
        conexion.close()


@router.get("/aviso")
def pagina_aviso(request: Request, sucursal: str = ""):
    usuario = usuario_de_sesion(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    es_supervisor = usuario["rol"] == "supervisor"
    # Vacío es "todas": así lo manda el selector del supervisor.
    if sucursal and not sucursal.isdecimal():
        raise HTTPException(status_code=404, detail="Sucursal no encontrada")
    pedida = int(sucursal) if sucursal else None
    exigir_sucursal_propia(usuario, pedida)
    sucursales = _sucursales()
    elegida = pedida if es_supervisor else usuario["sucursal_id"]
    if elegida is not None and elegida not in {s["id"] for s in sucursales}:
        raise HTTPException(status_code=404, detail="Sucursal no encontrada")

    # Siempre hoy: el conteo y las recepciones son del día.
    hoy = jornada_de(aviso.ahora()).isoformat()
    locales = []
    for s in sucursales:
        if elegida not in (None, s["id"]):
            continue
        datos = aviso.ver_aviso(s["id"], request, hoy)
        locales.append(
            {**s, "tipo": datos["tipo"], "areas": _por_area(datos["insumos"], AREAS_POR_ROL[usuario["rol"]])}
        )

    return plantillas.TemplateResponse(
        request,
        "aviso.html",
        {
            "usuario": usuario,
            "es_supervisor": es_supervisor,
            "sucursales": sucursales,
            "elegida": elegida,
            "locales": locales,
            "dia_largo": fecha_larga(hoy),
        },
    )


# --- Feriados y promociones (solo el supervisor) --------------------------------

@router.get("/dias-especiales")
def pagina_dias_especiales(request: Request):
    usuario = usuario_de_sesion(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    aviso.exigir_supervisor(usuario)
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT d.sucursal_id, d.jornada, d.motivo, s.nombre AS sucursal, u.nombre_usuario AS usuario"
            " FROM dia_especial d JOIN sucursal s ON s.id = d.sucursal_id"
            " JOIN usuario u ON u.id = d.usuario_id ORDER BY d.jornada DESC, d.sucursal_id"
        ).fetchall()
    finally:
        conexion.close()
    dias = [
        {**dict(f), "dia_largo": fecha_larga(f["jornada"]), "texto": MOTIVOS_ESPECIALES[f["motivo"]]}
        for f in filas
    ]
    return plantillas.TemplateResponse(
        request,
        "dias_especiales.html",
        {
            "usuario": usuario,
            "sucursales": _sucursales(),
            "motivos": MOTIVOS_ESPECIALES,
            "hoy": jornada_de(aviso.ahora()).isoformat(),
            "dias": dias,
        },
    )
