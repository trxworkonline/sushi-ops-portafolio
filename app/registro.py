"""Contar, anotar recepciones, cantidades del salón e historial (v1.0).

Las reglas están en docs/relevamiento/decisiones-v1.0.md.
"""
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi import Path as EnRuta
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from app import aviso
from app.bitacora import registrar
from app.cargas import jornada_de
from app.db import conectar, listar_sucursales
from app.paginas import NOMBRES_AREA, fecha_larga, plantillas
from app.sesion import exigir_sucursal_existente, exigir_sucursal_propia, exigir_usuario, usuario_de_sesion

router = APIRouter()

POR_PAGINA = 100
# Desde aquí la pantalla pide confirmar: 100 kilos o litros, o 5000 unidades.
GRANDE = {"g": 100_000, "ml": 100_000, "un": 5_000}
PRIORIDADES_QUE_SE_CUENTAN = (1, 2)
ACCIONES = {
    "cambiar-conteo": "Cambió un conteo",
    "borrar-recepcion": "Borró una recepción",
    "cambiar-esperado": "Cambió la cantidad esperada",
    "marcar-dia-especial": "Marcó un día especial",
    "cambiar-dia-especial": "Cambió un día especial",
    "quitar-dia-especial": "Quitó un día especial",
}


class Escrito(BaseModel):
    insumo_id: str = Field(max_length=20)
    texto: str = Field(max_length=40)  # tal como lo escribió la persona


def _leer(texto: str, unidad: str) -> int:
    try:
        return aviso.leer(texto, unidad)
    except aviso.CantidadInvalida as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.get("/api/cantidad")
def vista_previa(request: Request, insumo_id: str, texto: str = Query(max_length=40)):
    """Lo que se guardaría, en palabras, antes de guardarlo."""
    exigir_usuario(request)
    conexion = conectar()
    try:
        insumo = aviso.insumo_de(conexion, insumo_id)
    finally:
        conexion.close()
    cantidad = _leer(texto, insumo["unidad"])
    return {
        "cantidad": cantidad,
        "en_palabras": aviso.en_palabras(cantidad, insumo["unidad"], insumo["por_paquete"]),
        "grande": cantidad >= GRANDE[insumo["unidad"]],
    }


# --- Conteo y recepciones ------------------------------------------------------------

def _anotar_escrito(request: Request, sucursal_id: int, datos: Escrito, es_recepcion: bool) -> dict:
    usuario = aviso.usuario_que_anota(request, sucursal_id)
    conexion = conectar()
    try:
        insumo = aviso.insumo_de(conexion, datos.insumo_id)
    finally:
        conexion.close()
    aviso.exigir_area(usuario, insumo["area"])
    cantidad = _leer(datos.texto, insumo["unidad"])
    if es_recepcion and cantidad == 0:
        raise HTTPException(status_code=422, detail="La recepción debe ser mayor que cero.")
    if es_recepcion:
        guardado = aviso.anotar_recepcion(
            sucursal_id, aviso.Recepcion(insumo_id=datos.insumo_id, cantidad=cantidad), request
        )
    else:
        guardado = aviso.anotar_conteo(
            sucursal_id, aviso.Conteo(insumo_id=datos.insumo_id, cantidad=cantidad), request
        )
    return {**guardado, "en_palabras": aviso.en_palabras(cantidad, insumo["unidad"], insumo["por_paquete"])}


@router.post("/api/sucursales/{sucursal_id}/conteos/escrito")
def anotar_conteo_escrito(sucursal_id: int, datos: Escrito, request: Request):
    return _anotar_escrito(request, sucursal_id, datos, es_recepcion=False)


@router.post("/api/sucursales/{sucursal_id}/recepciones/escrito")
def anotar_recepcion_escrita(sucursal_id: int, datos: Escrito, request: Request):
    return _anotar_escrito(request, sucursal_id, datos, es_recepcion=True)


def _recepciones_de_hoy(conexion, sucursal_id: int, rol: str) -> list[dict]:
    """Las no borradas de las áreas de ese rol, en el orden en que se anotaron."""
    filas = conexion.execute(
        "SELECT r.id, r.insumo_id, i.nombre, i.area, i.unidad, i.por_paquete, r.cantidad,"
        " r.anotado_en, u.nombre_usuario"
        " FROM recepcion r JOIN insumo i ON i.id = r.insumo_id JOIN usuario u ON u.id = r.usuario_id"
        " WHERE r.sucursal_id = ? AND r.jornada = ? AND r.borrada_en IS NULL ORDER BY r.id",
        (sucursal_id, jornada_de(aviso.ahora()).isoformat()),
    )
    return [
        {
            **dict(f),
            "en_palabras": aviso.en_palabras(f["cantidad"], f["unidad"], f["por_paquete"]),
            "hora": f["anotado_en"][11:16],
        }
        for f in filas
        if f["area"] in aviso.AREAS_DE_INSUMO[rol]
    ]


@router.get("/api/sucursales/{sucursal_id}/recepciones")
def ver_recepciones(sucursal_id: int, request: Request):
    usuario = aviso.usuario_que_anota(request, sucursal_id)
    conexion = conectar()
    try:
        return {"recepciones": _recepciones_de_hoy(conexion, sucursal_id, usuario["rol"])}
    finally:
        conexion.close()


@router.delete("/api/sucursales/{sucursal_id}/recepciones/{recepcion_id}")
def borrar_recepcion(sucursal_id: int, request: Request, recepcion_id: int = EnRuta(ge=1, le=2**62)):
    usuario = aviso.usuario_que_anota(request, sucursal_id)
    momento = aviso.ahora()
    conexion = conectar()
    try:
        with conexion:
            conexion.execute("BEGIN IMMEDIATE")  # dos toques seguidos no la borran dos veces
            fila = conexion.execute(
                "SELECT r.jornada, r.cantidad, r.borrada_en, i.nombre, i.area, i.unidad, i.por_paquete"
                " FROM recepcion r JOIN insumo i ON i.id = r.insumo_id"
                " WHERE r.id = ? AND r.sucursal_id = ?",
                (recepcion_id, sucursal_id),
            ).fetchone()
            if fila is None:
                raise HTTPException(status_code=404, detail="Recepción no encontrada")
            aviso.exigir_area(usuario, fila["area"])
            if fila["borrada_en"]:
                raise HTTPException(status_code=409, detail="Esa recepción ya estaba borrada")
            if fila["jornada"] != jornada_de(momento).isoformat():
                raise HTTPException(status_code=409, detail="Solo se borran las recepciones de hoy")
            conexion.execute(
                "UPDATE recepcion SET borrada_en = ?, borrada_por = ? WHERE id = ?",
                (momento.isoformat(timespec="seconds"), usuario["id"], recepcion_id),
            )
            registrar(
                conexion, sucursal_id=sucursal_id, usuario_id=usuario["id"], momento=momento,
                accion="borrar-recepcion", detalle=fila["nombre"],
                antes=aviso.en_palabras(fila["cantidad"], fila["unidad"], fila["por_paquete"]),
            )
    finally:
        conexion.close()
    return {"id": recepcion_id, "borrada": True}


# --- Cantidad esperada del salón (Encargado en su sucursal, Supervisor en todas) -------

def _usuario_que_gestiona(usuario: dict) -> None:
    if usuario["rol"] not in ("encargado", "supervisor"):
        raise HTTPException(status_code=403, detail="Solo el encargado y el supervisor entran aquí")


@router.put("/api/sucursales/{sucursal_id}/esperados")
def cambiar_esperado(sucursal_id: int, datos: Escrito, request: Request):
    usuario = aviso.usuario_de_la_sucursal(request, sucursal_id)
    _usuario_que_gestiona(usuario)
    momento = aviso.ahora()
    conexion = conectar()
    try:
        exigir_sucursal_existente(conexion, sucursal_id)
        insumo = aviso.insumo_de(conexion, datos.insumo_id)
        if insumo["area"] != "salon":
            raise HTTPException(status_code=422, detail="Solo los insumos del salón tienen cantidad esperada")
        cantidad = _leer(datos.texto, insumo["unidad"])
        if cantidad == 0:
            raise HTTPException(status_code=422, detail="La cantidad esperada debe ser mayor que cero.")
        palabras = aviso.en_palabras(cantidad, insumo["unidad"], insumo["por_paquete"])
        with conexion:
            conexion.execute("BEGIN IMMEDIATE")
            previo = conexion.execute(
                "SELECT cantidad FROM esperado WHERE sucursal_id = ? AND insumo_id = ?",
                (sucursal_id, datos.insumo_id),
            ).fetchone()
            if previo is None or previo["cantidad"] != cantidad:
                conexion.execute(
                    "INSERT INTO esperado (sucursal_id, insumo_id, cantidad, usuario_id, anotado_en)"
                    " VALUES (?, ?, ?, ?, ?)"
                    " ON CONFLICT (sucursal_id, insumo_id) DO UPDATE SET cantidad = excluded.cantidad,"
                    "   usuario_id = excluded.usuario_id, anotado_en = excluded.anotado_en",
                    (sucursal_id, datos.insumo_id, cantidad, usuario["id"],
                     momento.isoformat(timespec="seconds")),
                )
                registrar(
                    conexion, sucursal_id=sucursal_id, usuario_id=usuario["id"], momento=momento,
                    accion="cambiar-esperado", detalle=insumo["nombre"],
                    antes=previo and aviso.en_palabras(previo["cantidad"], insumo["unidad"], insumo["por_paquete"]),
                    despues=palabras,
                )
    finally:
        conexion.close()
    return {"insumo_id": datos.insumo_id, "cantidad": cantidad, "en_palabras": palabras}


# --- Pantallas -------------------------------------------------------------------------

def _medida(unidad: str, por_paquete: int | None) -> str:
    """En qué se escribe."""
    if unidad == "un":
        return "hojas" if por_paquete else "unidades"
    return "kg" if unidad == "g" else "litros"


def _insumos_que_se_cuentan(conexion, rol: str) -> dict[str, list[dict]]:
    """Los insumos de prioridad 1 y 2 de las áreas de ese rol, agrupados por área."""
    insumos = conexion.execute(
        "SELECT id, nombre, unidad, area, prioridad, por_paquete FROM insumo"
        " WHERE prioridad IN (?, ?) ORDER BY prioridad, nombre",
        PRIORIDADES_QUE_SE_CUENTAN,
    ).fetchall()
    grupos = {area: [] for area in NOMBRES_AREA}
    for i in insumos:
        if i["area"] not in aviso.AREAS_DE_INSUMO[rol]:
            continue
        # Lo que comparten cocina y barra va con el área de quien mira.
        area = i["area"] if i["area"] != "ambas" else ("barra" if rol == "barra" else "cocina")
        grupos[area].append({**dict(i), "medida": _medida(i["unidad"], i["por_paquete"])})
    return grupos


def _mostrar_grupos(grupos: dict[str, list[dict]]) -> list[tuple[str, list[dict]]]:
    return [(NOMBRES_AREA[a], lista) for a, lista in grupos.items() if lista]


def _poner_en_palabras(grupos: dict[str, list[dict]], campo: str, cantidades: dict[str, int]) -> None:
    """Deja en cada insumo lo ya anotado hoy, o None."""
    for lista in grupos.values():
        for i in lista:
            i[campo] = (
                aviso.en_palabras(cantidades[i["id"]], i["unidad"], i["por_paquete"]) if i["id"] in cantidades else None
            )


def _quien_anota(request: Request) -> dict | None:
    """El usuario de las pantallas de anotar; None si no hay sesión. El supervisor no entra."""
    usuario = usuario_de_sesion(request)
    if usuario and usuario["rol"] == "supervisor":
        raise HTTPException(status_code=403, detail="El supervisor no cuenta ni anota recepciones")
    return usuario


def _pantalla_de_anotar(request: Request, plantilla: str, usuario: dict, jornada: str, grupos, **extra):
    return plantillas.TemplateResponse(
        request,
        plantilla,
        {
            "usuario": usuario,
            "sucursal_id": usuario["sucursal_id"],
            "sucursal_nombre": usuario["sucursal_nombre"],
            "dia_largo": fecha_larga(jornada),
            "grupos": _mostrar_grupos(grupos),
            **extra,
        },
    )


@router.get("/contar", include_in_schema=False)
def pagina_contar(request: Request):
    usuario = _quien_anota(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    jornada = jornada_de(aviso.ahora()).isoformat()

    conexion = conectar()
    try:
        grupos = _insumos_que_se_cuentan(conexion, usuario["rol"])
        contado = {
            f["insumo_id"]: f["cantidad"]
            for f in conexion.execute(
                "SELECT insumo_id, cantidad FROM conteo WHERE sucursal_id = ? AND jornada = ?",
                (usuario["sucursal_id"], jornada),
            )
        }
    finally:
        conexion.close()

    _poner_en_palabras(grupos, "contado", contado)
    return _pantalla_de_anotar(request, "contar.html", usuario, jornada, grupos)


@router.get("/recepciones", include_in_schema=False)
def pagina_recepciones(request: Request):
    usuario = _quien_anota(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    jornada = jornada_de(aviso.ahora()).isoformat()

    conexion = conectar()
    try:
        grupos = _insumos_que_se_cuentan(conexion, usuario["rol"])
        recepciones = _recepciones_de_hoy(conexion, usuario["sucursal_id"], usuario["rol"])
    finally:
        conexion.close()

    recibido = {}
    for r in recepciones:
        recibido[r["insumo_id"]] = recibido.get(r["insumo_id"], 0) + r["cantidad"]
    _poner_en_palabras(grupos, "recibido", recibido)
    return _pantalla_de_anotar(
        request, "recepciones.html", usuario, jornada, grupos, recepciones=recepciones
    )


@router.get("/cantidades", include_in_schema=False)
def pagina_cantidades(request: Request, sucursal: int | None = None):
    usuario = usuario_de_sesion(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    _usuario_que_gestiona(usuario)
    es_supervisor = usuario["rol"] == "supervisor"
    exigir_sucursal_propia(usuario, sucursal)

    conexion = conectar()
    try:
        sucursales = listar_sucursales(conexion)
        sucursal_id = usuario["sucursal_id"] or (sucursal if sucursal is not None else sucursales[0]["id"])
        nombre = next((s["nombre"] for s in sucursales if s["id"] == sucursal_id), None)
        if nombre is None:
            raise HTTPException(status_code=404, detail="Sucursal no encontrada")
        insumos = [
            {
                **dict(f),
                "medida": _medida(f["unidad"], f["por_paquete"]),
                "esperado": None if f["cantidad"] is None
                else aviso.en_palabras(f["cantidad"], f["unidad"], f["por_paquete"]),
            }
            for f in conexion.execute(
                "SELECT i.id, i.nombre, i.unidad, i.por_paquete, e.cantidad FROM insumo i"
                " LEFT JOIN esperado e ON e.insumo_id = i.id AND e.sucursal_id = ?"
                " WHERE i.area = 'salon' ORDER BY i.prioridad, i.nombre",
                (sucursal_id,),
            )
        ]
    finally:
        conexion.close()

    return plantillas.TemplateResponse(
        request,
        "cantidades.html",
        {
            "usuario": usuario,
            "sucursales": sucursales,
            "sucursal_id": sucursal_id,
            "sucursal_nombre": nombre,
            "es_supervisor": es_supervisor,
            "insumos": insumos,
        },
    )


@router.get("/historial", include_in_schema=False)
def pagina_historial(
    request: Request, sucursal: int | None = None, pagina: int = Query(1, ge=1, le=1_000_000)
):
    usuario = usuario_de_sesion(request)
    if usuario is None:
        return RedirectResponse("/login", status_code=303)
    _usuario_que_gestiona(usuario)
    es_supervisor = usuario["rol"] == "supervisor"
    exigir_sucursal_propia(usuario, sucursal)
    sucursal_id = sucursal if es_supervisor else usuario["sucursal_id"]  # None: todas

    conexion = conectar()
    try:
        sucursales = listar_sucursales(conexion)
        if sucursal_id is not None and sucursal_id not in {s["id"] for s in sucursales}:
            raise HTTPException(status_code=404, detail="Sucursal no encontrada")
        filas = conexion.execute(
            "SELECT b.anotado_en, b.accion, b.detalle, b.antes, b.despues, u.nombre_usuario,"
            " s.nombre AS sucursal FROM bitacora b"
            " JOIN usuario u ON u.id = b.usuario_id JOIN sucursal s ON s.id = b.sucursal_id"
            " WHERE (? IS NULL OR b.sucursal_id = ?) ORDER BY b.id DESC LIMIT ? OFFSET ?",
            (sucursal_id, sucursal_id, POR_PAGINA + 1, (pagina - 1) * POR_PAGINA),
        ).fetchall()
    finally:
        conexion.close()

    lineas = [
        {
            **dict(f),
            "accion": ACCIONES.get(f["accion"], f["accion"]),
            "cuando": f"{fecha_larga(f['anotado_en'][:10])}, {f['anotado_en'][11:16]}",
        }
        for f in filas[:POR_PAGINA]
    ]
    return plantillas.TemplateResponse(
        request,
        "historial.html",
        {
            "usuario": usuario,
            "sucursales": sucursales,
            "sucursal_id": sucursal_id,
            "sucursal_nombre": usuario["sucursal_nombre"],
            "es_supervisor": es_supervisor,
            "lineas": lineas,
            "pagina": pagina,
            "hay_mas": len(filas) > POR_PAGINA,
        },
    )
