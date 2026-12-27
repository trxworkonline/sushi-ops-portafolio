"""El aviso "¿me alcanza?" (v1.0).

Lo que hay (conteo de la mañana más lo recibido) se compara con lo que se
suele gastar en un día como hoy. Reglas en docs/relevamiento/decisiones-v1.0.md.
"""
import re
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, StrictInt

from app.bitacora import registrar
from app.cargas import jornada_de
from app.db import conectar
from app.gasto import gasto_del_dia, leer_fecha
from app.mi_local import ahora
from app.sesion import exigir_fecha, exigir_sucursal_existente, exigir_sucursal_propia, exigir_usuario

MINIMO = 80   # % del promedio
MAXIMO = 120
TOPE_CANTIDAD = 10_000_000

# Qué insumos ve y anota cada rol.
AREAS_DE_INSUMO = {
    "trabajador": {"cocina", "ambas"},
    "barra": {"barra", "ambas"},
    "salon": {"salon"},
    "encargado": {"cocina", "barra", "salon", "ambas"},
    "supervisor": {"cocina", "barra", "salon", "ambas"},
}


def clasificar(hay: int | None, promedio: int) -> dict:
    """El nivel del aviso y cuánto falta para llegar al promedio, o cuánto sobra."""
    if hay is None:
        return {"nivel": "sin-contar", "diferencia": None}
    if hay < promedio:
        nivel = "falta" if hay * 100 < promedio * MINIMO else "poco"
        return {"nivel": nivel, "diferencia": promedio - hay}
    if hay * 100 <= promedio * MAXIMO:
        return {"nivel": "alcanza", "diferencia": 0}
    return {"nivel": "sobra", "diferencia": hay - promedio}


# --- Cantidades escritas a mano ----------------------------------------------------

class CantidadInvalida(ValueError):
    """El mensaje se le muestra tal cual a la persona."""


def leer(texto: str, unidad: str) -> int:
    """De lo que se escribe (kilos, litros o unidades) a lo que se guarda (g, ml, un).

    El punto y la coma son siempre decimales: "2.500" kilos son dos kilos y medio.
    """
    texto = texto.strip()
    if not texto:
        raise CantidadInvalida("Escribe una cantidad.")
    if texto.startswith("-"):
        raise CantidadInvalida("La cantidad no puede ser negativa.")
    if unidad == "un":
        if not re.fullmatch(r"[0-9]+", texto):
            if re.fullmatch(r"[0-9.,]+", texto):
                raise CantidadInvalida("Se cuenta en número entero: escríbelo sin puntos ni comas.")
            raise CantidadInvalida("Escribe solo un número.")
        cantidad = int(texto)
    else:
        if texto.count(".") + texto.count(",") > 1:
            raise CantidadInvalida("Usa un solo punto o coma, para los decimales (por ejemplo 2,5).")
        partes = re.fullmatch(r"([0-9]+)|([0-9]*)[.,]([0-9]+)", texto)
        if not partes:
            raise CantidadInvalida("Escribe solo un número, por ejemplo 2,5.")
        entero, antes, decimales = partes.groups()
        if decimales and len(decimales) > 3:
            raise CantidadInvalida("Usa como máximo 3 decimales.")
        cantidad = int(entero or antes or 0) * 1000 + int((decimales or "").ljust(3, "0"))
    if cantidad > TOPE_CANTIDAD:
        raise CantidadInvalida("Es demasiado grande: revisa el número.")
    return cantidad


def _contar(n: int, palabra: str, plural: str = "s") -> str:
    return f"{n} {palabra}" if n == 1 else f"{n} {palabra}{plural}"


def en_palabras(cantidad: int, unidad: str, por_paquete: int | None = None) -> str:
    """Sin puntos ni comas, para que no se pueda leer de dos maneras."""
    if unidad == "un":
        return _contar(cantidad, "hoja") if por_paquete else _contar(cantidad, "unidad", "es")
    grande, chica = ("kilo", "gramo") if unidad == "g" else ("litro", "mililitro")
    enteros, resto = divmod(cantidad, 1000)
    if not resto:
        return _contar(enteros, grande)
    if not enteros:
        return _contar(resto, chica)
    return f"{_contar(enteros, grande)} y {_contar(resto, chica)}"


def _existencias(conexion, sucursal_id: int, jornada: str) -> dict[str, int]:
    """Conteo más recepciones. Un insumo sin conteo no aparece."""
    filas = conexion.execute(
        "SELECT c.insumo_id, c.cantidad + COALESCE(SUM(r.cantidad), 0) AS hay"
        " FROM conteo c LEFT JOIN recepcion r ON r.sucursal_id = c.sucursal_id"
        "   AND r.jornada = c.jornada AND r.insumo_id = c.insumo_id AND r.borrada_en IS NULL"
        " WHERE c.sucursal_id = ? AND c.jornada = ? GROUP BY c.insumo_id",
        (sucursal_id, jornada),
    )
    return {f["insumo_id"]: f["hay"] for f in filas}


# --- Rutas -----------------------------------------------------------------------

router = APIRouter()


class Conteo(BaseModel):
    insumo_id: str
    cantidad: StrictInt = Field(ge=0, le=TOPE_CANTIDAD)


class Recepcion(BaseModel):
    insumo_id: str
    cantidad: StrictInt = Field(ge=1, le=TOPE_CANTIDAD)


class DiaEspecial(BaseModel):
    dia: date
    motivo: Literal["feriado", "promocion"]


def usuario_de_la_sucursal(request: Request, sucursal_id: int) -> dict:
    """Con sesión (401) y de esa sucursal, o supervisor (403)."""
    usuario = exigir_usuario(request)
    exigir_sucursal_propia(usuario, sucursal_id)
    return usuario


def usuario_que_anota(request: Request, sucursal_id: int) -> dict:
    """El área y el Encargado de esa sucursal. El Supervisor no cuenta."""
    usuario = usuario_de_la_sucursal(request, sucursal_id)
    if usuario["rol"] == "supervisor":
        raise HTTPException(status_code=403, detail="El supervisor no cuenta ni anota recepciones")
    return usuario


def insumo_de(conexion, insumo_id: str):
    insumo = conexion.execute(
        "SELECT nombre, unidad, area, por_paquete FROM insumo WHERE id = ?", (insumo_id,)
    ).fetchone()
    if insumo is None:
        raise HTTPException(status_code=404, detail="Insumo no encontrado")
    return insumo


def exigir_area(usuario: dict, area: str) -> None:
    if area not in AREAS_DE_INSUMO[usuario["rol"]]:
        raise HTTPException(status_code=403, detail="Ese insumo no es de tu área")


def _anotar(request: Request, sucursal_id: int, datos, sentencia: str, es_conteo: bool = False) -> dict:
    usuario = usuario_que_anota(request, sucursal_id)
    momento = ahora()
    jornada = jornada_de(momento).isoformat()
    conexion = conectar()
    try:
        exigir_sucursal_existente(conexion, sucursal_id)
        insumo = insumo_de(conexion, datos.insumo_id)
        exigir_area(usuario, insumo["area"])
        with conexion:
            conexion.execute("BEGIN IMMEDIATE")  # que nadie cambie el valor entre leerlo y guardarlo
            previo = conexion.execute(
                "SELECT cantidad FROM conteo WHERE sucursal_id = ? AND jornada = ? AND insumo_id = ?",
                (sucursal_id, jornada, datos.insumo_id),
            ).fetchone() if es_conteo else None
            conexion.execute(
                sentencia,
                (sucursal_id, jornada, datos.insumo_id, datos.cantidad, usuario["id"],
                 momento.isoformat(timespec="seconds")),
            )
            if previo and previo["cantidad"] != datos.cantidad:
                registrar(
                    conexion, sucursal_id=sucursal_id, usuario_id=usuario["id"], momento=momento,
                    accion="cambiar-conteo", detalle=insumo["nombre"],
                    antes=en_palabras(previo["cantidad"], insumo["unidad"], insumo["por_paquete"]),
                    despues=en_palabras(datos.cantidad, insumo["unidad"], insumo["por_paquete"]),
                )
    finally:
        conexion.close()
    return {"insumo_id": datos.insumo_id, "cantidad": datos.cantidad, "jornada": jornada}


@router.post("/api/sucursales/{sucursal_id}/conteos")
def anotar_conteo(sucursal_id: int, datos: Conteo, request: Request):
    return _anotar(
        request, sucursal_id, datos,
        "INSERT INTO conteo (sucursal_id, jornada, insumo_id, cantidad, usuario_id, anotado_en)"
        " VALUES (?, ?, ?, ?, ?, ?)"
        " ON CONFLICT (sucursal_id, jornada, insumo_id) DO UPDATE SET"
        "   cantidad = excluded.cantidad, usuario_id = excluded.usuario_id, anotado_en = excluded.anotado_en",
        es_conteo=True,
    )


@router.post("/api/sucursales/{sucursal_id}/recepciones")
def anotar_recepcion(sucursal_id: int, datos: Recepcion, request: Request):
    return _anotar(
        request, sucursal_id, datos,
        "INSERT INTO recepcion (sucursal_id, jornada, insumo_id, cantidad, usuario_id, anotado_en)"
        " VALUES (?, ?, ?, ?, ?, ?)",
    )


def exigir_supervisor(usuario: dict) -> None:
    if usuario["rol"] != "supervisor":
        raise HTTPException(status_code=403, detail="Solo el supervisor marca feriados y promociones")


def _cambiar_dia(request: Request, sucursal_id: int, dia: str, motivo: str | None) -> None:
    """Marca, cambia o (con motivo None) quita el día, y lo anota en la bitácora, todo junto."""
    usuario = usuario_de_la_sucursal(request, sucursal_id)
    exigir_supervisor(usuario)
    momento = ahora()
    conexion = conectar()
    try:
        exigir_sucursal_existente(conexion, sucursal_id)
        with conexion:
            conexion.execute("BEGIN IMMEDIATE")  # nadie cambia el día entre leerlo y escribirlo
            fila = conexion.execute(
                "SELECT motivo FROM dia_especial WHERE sucursal_id = ? AND jornada = ?", (sucursal_id, dia)
            ).fetchone()
            antes = fila["motivo"] if fila else None
            if motivo is None and antes is None:
                raise HTTPException(status_code=404, detail="Ese día no estaba marcado")
            if motivo == antes:
                return  # repetir lo mismo no cambia quién lo marcó ni cuándo
            if motivo is None:
                accion = "quitar-dia-especial"
                conexion.execute(
                    "DELETE FROM dia_especial WHERE sucursal_id = ? AND jornada = ?", (sucursal_id, dia)
                )
            else:
                accion = "marcar-dia-especial" if antes is None else "cambiar-dia-especial"
                conexion.execute(
                    "INSERT INTO dia_especial (sucursal_id, jornada, motivo, usuario_id, marcado_en)"
                    " VALUES (?, ?, ?, ?, ?)"
                    " ON CONFLICT (sucursal_id, jornada) DO UPDATE SET"
                    "   motivo = excluded.motivo, usuario_id = excluded.usuario_id,"
                    "   marcado_en = excluded.marcado_en",
                    (sucursal_id, dia, motivo, usuario["id"], momento.isoformat(timespec="seconds")),
                )
            registrar(
                conexion, sucursal_id=sucursal_id, usuario_id=usuario["id"], momento=momento,
                accion=accion, detalle=f"Día especial {dia}", antes=antes, despues=motivo,
            )
    finally:
        conexion.close()


@router.post("/api/sucursales/{sucursal_id}/dias-especiales")
def marcar_dia(sucursal_id: int, datos: DiaEspecial, request: Request):
    _cambiar_dia(request, sucursal_id, datos.dia.isoformat(), datos.motivo)
    return {"sucursal_id": sucursal_id, "dia": datos.dia.isoformat(), "motivo": datos.motivo}


@router.delete("/api/sucursales/{sucursal_id}/dias-especiales/{dia}")
def quitar_dia(sucursal_id: int, dia: str, request: Request):
    fecha = exigir_fecha(dia).isoformat()
    _cambiar_dia(request, sucursal_id, fecha, None)
    return {"sucursal_id": sucursal_id, "dia": fecha}


@router.get("/api/sucursales/{sucursal_id}/alcanza")
def ver_aviso(sucursal_id: int, request: Request, dia: str | None = None):
    usuario = usuario_de_la_sucursal(request, sucursal_id)
    fecha = leer_fecha(dia)
    conexion = conectar()
    try:
        exigir_sucursal_existente(conexion, sucursal_id)
        tipo, gasto = gasto_del_dia(conexion, sucursal_id, fecha)
        hay = _existencias(conexion, sucursal_id, fecha.isoformat())
        # El salón no sale de ninguna venta: su promedio es la cantidad esperada puesta a mano.
        salon = [
            {**dict(f), "confiable": True}
            for f in conexion.execute(
                "SELECT i.id, i.nombre, i.unidad, i.area, i.prioridad, e.cantidad AS promedio"
                " FROM esperado e JOIN insumo i ON i.id = e.insumo_id"
                " WHERE e.sucursal_id = ? AND i.area = 'salon'",
                (sucursal_id,),
            )
        ]
    finally:
        conexion.close()

    insumos = []
    for i in sorted(gasto + salon, key=lambda i: (i["prioridad"], i["nombre"])):
        if i["area"] not in AREAS_DE_INSUMO[usuario["rol"]]:
            continue
        promedio = round(i["promedio"])
        insumos.append(
            {
                "id": i["id"],
                "nombre": i["nombre"],
                "unidad": i["unidad"],
                "area": i["area"],
                "prioridad": i["prioridad"],
                "hay": hay.get(i["id"]),
                "promedio": promedio,
                "confiable": i["confiable"],
                **clasificar(hay.get(i["id"]), promedio),
            }
        )
    return {"sucursal_id": sucursal_id, "dia": fecha.isoformat(), "tipo": tipo, "insumos": insumos}
