"""Servidor de sushi-ops: inicio de sesión, roles y subida de ventas (v0.2)."""
import os
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware

from app import limite_login
from app import ventas as modulo_ventas
from app.aviso import router as router_aviso
from app.cargas import guardar_carga
from app.db import conectar
from app.cierres import router as router_cierres
from app.gasto import router as router_gasto
from app.mi_local import router as router_mi_local
from app.paginas import router as router_paginas
from app.registro import router as router_registro
from app.seguridad import HASH_DE_RELLENO, clave_correcta
from app.sesion import exigir_sucursal_propia, exigir_usuario
from app.todas_sucursales import router as router_supervisor
from app.vista_aviso import router as router_vista_aviso
from app.ventas import ErrorArchivo, leer_ventas

app = FastAPI(title="sushi-ops")

# La sesión viaja en una cookie firmada con un secreto. El secreto NO va en el
# código: se lee de la variable de entorno SUSHI_SECRETO. Si no existe (por
# ejemplo en tu PC), se inventa uno al arrancar y las sesiones se cierran
# cada vez que reinicias el servidor.
# Con SUSHI_COOKIE_SEGURA=1 la cookie solo viaja por HTTPS. Apagado por defecto
# porque en local se usa HTTP y el navegador no la devolvería.
COOKIE_SEGURA = os.environ.get("SUSHI_COOKIE_SEGURA", "").strip().lower() not in ("", "0", "false", "no")

app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get("SUSHI_SECRETO") or secrets.token_hex(32),
    same_site="lax",
    https_only=COOKIE_SEGURA,
    max_age=8 * 60 * 60,  # la sesión dura 8 horas
)

# Ninguna petición necesita más que esto, salvo la subida del Excel, que tiene su propio tope.
MAX_CUERPO = 64 * 1024
RUTA_SUBIDA = "/api/cargas"


class TopeDeCuerpo:
    """413 si el cuerpo pasa de MAX_CUERPO, antes de juntarlo en memoria (también sin sesión)."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] == RUTA_SUBIDA:
            return await self.app(scope, receive, send)
        total = 0

        async def recibir():
            nonlocal total
            mensaje = await receive()
            total += len(mensaje.get("body", b""))
            if total > MAX_CUERPO:
                raise HTTPException(status_code=413, detail="La petición es demasiado grande")
            return mensaje

        await self.app(scope, recibir, send)


app.add_middleware(TopeDeCuerpo)

# Solo se restringe lo que no afecta a las pantallas: hay scripts escritos dentro de las plantillas.
CABECERAS_DE_SEGURIDAD = {
    "Content-Security-Policy": "frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
}
if COOKIE_SEGURA:  # hay HTTPS: que el navegador no vuelva a entrar por HTTP
    CABECERAS_DE_SEGURIDAD["Strict-Transport-Security"] = "max-age=31536000"


@app.middleware("http")
async def poner_cabeceras_de_seguridad(request: Request, call_next):
    respuesta = await call_next(request)
    respuesta.headers.update(CABECERAS_DE_SEGURIDAD)
    return respuesta


app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(router_paginas)
app.include_router(router_mi_local)
app.include_router(router_supervisor)
app.include_router(router_cierres)
app.include_router(router_gasto)
app.include_router(router_aviso)
app.include_router(router_registro)
app.include_router(router_vista_aviso)

MENSAJE_LOGIN_FALLIDO = "Usuario o clave incorrectos"
MENSAJE_DEMASIADOS_INTENTOS = "Demasiados intentos. Espera un momento y vuelve a probar"


class DatosLogin(BaseModel):
    usuario: str = Field(min_length=1, max_length=60)
    clave: str = Field(min_length=1, max_length=200)


@app.get("/salud")
def obtener_estado():
    return {"estado": "ok"}


@app.post("/api/login")
def iniciar_sesion(datos: DatosLogin, request: Request):
    ip = request.client.host if request.client else ""
    espera = limite_login.intentar(datos.usuario, ip)
    if espera:
        raise HTTPException(
            status_code=429, detail=MENSAJE_DEMASIADOS_INTENTOS, headers={"Retry-After": str(espera)}
        )

    conexion = conectar()
    fila = conexion.execute(
        "SELECT id, nombre_usuario, clave_hash, rol, sucursal_id"
        " FROM usuario WHERE nombre_usuario = ?",
        (datos.usuario,),
    ).fetchone()
    conexion.close()

    # Se comprueba la clave aunque el usuario no exista, y el mensaje es el mismo
    # en los dos casos: así no se revela qué usuarios existen.
    guardado = fila["clave_hash"] if fila else HASH_DE_RELLENO
    if not clave_correcta(datos.clave, guardado) or fila is None:
        raise HTTPException(status_code=401, detail=MENSAJE_LOGIN_FALLIDO)

    limite_login.acierto(datos.usuario, ip)
    request.session.clear()
    request.session["usuario_id"] = fila["id"]
    return {
        "usuario": fila["nombre_usuario"],
        "rol": fila["rol"],
        "sucursal_id": fila["sucursal_id"],
    }


@app.post("/api/logout")
def cerrar_sesion(request: Request):
    request.session.clear()
    return {"estado": "sesión cerrada"}


@app.get("/api/yo")
def quien_soy(usuario: dict = Depends(exigir_usuario)):
    return usuario


def exigir_sucursal(sucursal_id: int, usuario: dict = Depends(exigir_usuario)) -> int:
    """Autorización: el supervisor entra a todas; los demás, solo a la suya (403)."""
    exigir_sucursal_propia(usuario, sucursal_id)
    return sucursal_id


@app.get("/api/sucursales/{sucursal_id}")
def ver_sucursal(sucursal_id: int = Depends(exigir_sucursal)):
    """Ruta de prueba de v0.1: sirve para comprobar quién puede entrar a qué sucursal."""
    conexion = conectar()
    fila = conexion.execute(
        "SELECT id, nombre, enfoque FROM sucursal WHERE id = ?", (sucursal_id,)
    ).fetchone()
    conexion.close()
    if fila is None:
        raise HTTPException(status_code=404, detail="Sucursal no encontrada")
    return dict(fila)


MAX_AVISOS_EN_RESPUESTA = 50


async def _leer_cuerpo(request: Request) -> bytes:
    """Lee el archivo subido sin pasar del tope de tamaño, ni siquiera a medias."""
    tope = modulo_ventas.MAX_BYTES
    if int(request.headers.get("content-length") or 0) > tope:
        raise HTTPException(status_code=413, detail="El archivo pesa demasiado")
    partes, total = [], 0
    async for trozo in request.stream():
        total += len(trozo)
        if total > tope:
            raise HTTPException(status_code=413, detail="El archivo pesa demasiado")
        partes.append(trozo)
    return b"".join(partes)


def _procesar_carga(contenido: bytes, usuario: dict) -> dict:
    conexion = conectar()
    try:
        resumen = guardar_carga(conexion, leer_ventas(contenido), usuario)
    finally:
        conexion.close()
    resumen["lista_avisos"] = resumen["lista_avisos"][:MAX_AVISOS_EN_RESPUESTA]
    return resumen


@app.post(RUTA_SUBIDA)
async def subir_carga(request: Request, usuario: dict = Depends(exigir_usuario)):
    """El Encargado (o el Supervisor) sube el Excel de ventas de Bsale como cuerpo de la petición."""
    if usuario["rol"] not in ("encargado", "supervisor"):
        raise HTTPException(status_code=403, detail="Tu rol no puede subir ventas")
    contenido = await _leer_cuerpo(request)
    if not contenido:
        raise HTTPException(status_code=400, detail="No llegó ningún archivo")
    try:
        return await run_in_threadpool(_procesar_carga, contenido, usuario)
    except ErrorArchivo as error:
        raise HTTPException(status_code=400, detail=str(error))
