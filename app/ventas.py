"""Lectura y validación del Excel "Detalle de ventas" de Bsale.

Lee 7 columnas por nombre (no por posición) y devuelve las ventas válidas
más la lista de filas rechazadas con su motivo. No toca la base de datos.
"""
import io
import zipfile
from dataclasses import dataclass, field
from datetime import datetime

import openpyxl

REQUERIDAS = [
    "Tipo Movimiento",
    "Numero del documento",
    "Fecha y Hora Venta",
    "Sucursal",
    "SKU",
    "Cantidad",
    "Precio Bruto Unitario",
]

FORMATO_FECHA = "%d/%m/%Y %H:%M:%S"

# Topes para que un archivo enorme o malicioso no tumbe el sistema.
# Un cierre real de un día tiene cientos de filas: 20.000 sobra.
MAX_BYTES = 5 * 1024 * 1024  # tamaño del archivo subido
MAX_DESCOMPRIMIDO = 50 * 1024 * 1024  # un xlsx es un zip: chico por fuera, enorme por dentro
MAX_FILAS = 20_000


class ErrorArchivo(Exception):
    """El archivo entero no sirve: no es un xlsx o le falta una columna requerida."""


class _FilaInvalida(Exception):
    """Una fila no sirve. El mensaje es el motivo que se le muestra a quien sube."""


@dataclass
class Resultado:
    ventas: list = field(default_factory=list)
    rechazadas: list = field(default_factory=list)


def _vacio(valor):
    return valor is None or (isinstance(valor, str) and not valor.strip())


def _numero(valor):
    """Devuelve el número como int si es entero, o None si no es un número."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    return int(valor) if float(valor).is_integer() else valor


def _texto(valor, nombre):
    if _vacio(valor):
        raise _FilaInvalida(f"Falta {nombre}")
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    return str(valor).strip()


def _fecha(valor):
    if isinstance(valor, datetime):
        return valor
    if isinstance(valor, str):
        try:
            return datetime.strptime(valor.strip(), FORMATO_FECHA)
        except ValueError:
            pass
    raise _FilaInvalida("Fecha y hora de venta inválida (se espera dd/mm/aaaa hh:mm:ss)")


def _cantidad(valor):
    numero = _numero(valor)
    if not isinstance(numero, int) or numero < 1:
        raise _FilaInvalida("Cantidad inválida: debe ser un entero de 1 o más")
    return numero


def _precio(valor):
    numero = _numero(valor)
    if numero is None or numero <= 0:
        raise _FilaInvalida("Precio inválido: debe ser un número mayor que 0")
    return numero


def _es_fila_total(fila):
    precio = fila["Precio Bruto Unitario"]
    return (
        _vacio(fila["Numero del documento"])
        and isinstance(precio, str)
        and precio.strip().lower() == "total"
    )


def _validar(fila):
    tipo = fila["Tipo Movimiento"]
    if not (isinstance(tipo, str) and tipo.strip().lower() == "venta"):
        raise _FilaInvalida("Tipo de movimiento distinto de venta")
    return {
        "documento": _texto(fila["Numero del documento"], "el número de documento"),
        "fecha_hora": _fecha(fila["Fecha y Hora Venta"]),
        "sucursal": _texto(fila["Sucursal"], "la sucursal"),
        "sku": _texto(fila["SKU"], "el SKU"),
        "cantidad": _cantidad(fila["Cantidad"]),
        "precio_bruto_unitario": _precio(fila["Precio Bruto Unitario"]),
    }


def _revisar_tamano(contenido):
    if len(contenido) > MAX_BYTES:
        raise ErrorArchivo("El archivo pesa demasiado")
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as zip_:
            if sum(i.file_size for i in zip_.infolist()) > MAX_DESCOMPRIMIDO:
                raise ErrorArchivo("El archivo es demasiado grande al descomprimirse")
    except zipfile.BadZipFile as error:
        raise ErrorArchivo("El archivo no es un Excel (.xlsx) válido") from error


def leer_ventas(contenido):
    """Lee el xlsx (bytes) y devuelve un Resultado."""
    _revisar_tamano(contenido)
    try:
        libro = openpyxl.load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
        hoja = libro.active
        # Bsale declara mal las dimensiones de la hoja (A1:A1): sin esto solo
        # se lee la primera columna.
        hoja.reset_dimensions()
        filas = hoja.iter_rows(values_only=True)
        encabezados = next(filas, None)
    except Exception as error:
        raise ErrorArchivo("El archivo no es un Excel (.xlsx) válido") from error

    nombres = [str(c).strip() if c is not None else "" for c in (encabezados or [])]
    faltan = [c for c in REQUERIDAS if c not in nombres]
    if faltan:
        raise ErrorArchivo("Faltan columnas requeridas: " + ", ".join(faltan))
    posicion = {c: nombres.index(c) for c in REQUERIDAS}

    resultado = Resultado()
    acumuladas = {}  # (sucursal, documento, sku) -> venta; las líneas repetidas se suman
    for numero_fila, celdas in enumerate(filas, start=2):
        if numero_fila - 1 > MAX_FILAS:
            raise ErrorArchivo(f"El archivo tiene más de {MAX_FILAS} filas")
        fila = {
            c: (celdas[i] if i < len(celdas) else None) for c, i in posicion.items()
        }
        if all(_vacio(v) for v in fila.values()) or _es_fila_total(fila):
            continue
        try:
            venta = _validar(fila)
        except _FilaInvalida as motivo:
            resultado.rechazadas.append({"fila": numero_fila, "motivo": str(motivo)})
            continue
        clave = (venta["sucursal"], venta["documento"], venta["sku"])
        if clave in acumuladas:
            acumuladas[clave]["cantidad"] += venta["cantidad"]
        else:
            acumuladas[clave] = venta

    resultado.ventas = list(acumuladas.values())
    return resultado
