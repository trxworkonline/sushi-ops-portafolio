"""Pruebas de caja negra de la subida del Excel de ventas (Bsale).

Caja negra: probamos lo que entra y lo que sale, sin mirar cómo está escrito
el código. Se escribieron ANTES de app/ventas.py, así que al principio fallan.

Contrato que fijan estas pruebas:

    leer_ventas(contenido: bytes) -> Resultado
        Resultado.ventas      lista de dicts con 6 campos: documento, fecha_hora,
                              sucursal, sku, cantidad, precio_bruto_unitario
        Resultado.rechazadas  lista de dicts {"fila": n, "motivo": texto}
    ErrorArchivo              se lanza si el archivo entero no sirve
                              (no es xlsx, o falta una columna requerida)

Una fila mala se rechaza y se avisa. Las demás se leen igual.
"""
import io
from datetime import datetime

import openpyxl
import pytest

from app.ventas import ErrorArchivo, leer_ventas

# Las 7 columnas que el sistema lee, con el nombre exacto que trae Bsale.
REQUERIDAS = [
    "Tipo Movimiento",
    "Numero del documento",
    "Fecha y Hora Venta",
    "Sucursal",
    "SKU",
    "Cantidad",
    "Precio Bruto Unitario",
]


def fila_ok(**cambios):
    """Una fila de venta válida. Cada prueba cambia solo lo que quiere probar."""
    fila = {
        "Tipo Movimiento": "venta",
        "Numero del documento": 1001,
        "Fecha y Hora Venta": "20/12/2026 21:15:00",
        "Sucursal": "Centro",
        "SKU": "P02",
        "Cantidad": 1,
        "Precio Bruto Unitario": 12990,
    }
    fila.update(cambios)
    return fila


def excel(filas, columnas=None, extras=None):
    """Arma un .xlsx en memoria y devuelve sus bytes.

    columnas: lista de encabezados. Por defecto, las 7 requeridas.
    extras: encabezados que sobran, para probar que se ignoran.
    """
    columnas = list(columnas if columnas is not None else REQUERIDAS)
    columnas += extras or []
    libro = openpyxl.Workbook()
    hoja = libro.active
    hoja.title = "Sheet1"
    hoja.append(columnas)
    for fila in filas:
        hoja.append([fila.get(c) for c in columnas])
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


# --- Cantidad: entero >= 1, sin tope -------------------------------------
# Particiones: válida (>=1), cero, negativa, decimal, texto, vacía.
# Valores límite: 0 (rechazo) y 1 (aceptado).

@pytest.mark.parametrize("cantidad", [1, 2, 50, 1000])
def test_cantidad_entera_desde_1_se_acepta_sin_tope(cantidad):
    r = leer_ventas(excel([fila_ok(Cantidad=cantidad)]))
    assert [v["cantidad"] for v in r.ventas] == [cantidad]
    assert r.rechazadas == []


def test_cantidad_entera_guardada_como_decimal_de_excel_se_acepta():
    # Excel a veces entrega 2.0 en vez de 2: es un entero igual.
    r = leer_ventas(excel([fila_ok(Cantidad=2.0)]))
    assert r.ventas[0]["cantidad"] == 2


@pytest.mark.parametrize("cantidad", [0, -1, -50, 1.5, 0.5, "dos", "", None])
def test_cantidad_invalida_se_rechaza_y_se_avisa(cantidad):
    r = leer_ventas(excel([fila_ok(Cantidad=cantidad)]))
    assert r.ventas == []
    assert len(r.rechazadas) == 1
    assert "cantidad" in r.rechazadas[0]["motivo"].lower()


# --- Precio bruto unitario: mayor que 0 ----------------------------------
# Valor límite: 0 (rechazo) y 1 (aceptado).

@pytest.mark.parametrize("precio", [1, 4990, 21490])
def test_precio_mayor_que_cero_se_acepta(precio):
    r = leer_ventas(excel([fila_ok(**{"Precio Bruto Unitario": precio})]))
    assert [v["precio_bruto_unitario"] for v in r.ventas] == [precio]


@pytest.mark.parametrize("precio", [0, -100, "gratis", "", None])
def test_precio_invalido_se_rechaza_y_se_avisa(precio):
    r = leer_ventas(excel([fila_ok(**{"Precio Bruto Unitario": precio})]))
    assert r.ventas == []
    assert len(r.rechazadas) == 1
    assert "precio" in r.rechazadas[0]["motivo"].lower()


# --- Archivo: columnas, formato, extras ----------------------------------

@pytest.mark.parametrize("faltante", REQUERIDAS)
def test_archivo_sin_una_columna_requerida_se_rechaza_entero(faltante):
    columnas = [c for c in REQUERIDAS if c != faltante]
    with pytest.raises(ErrorArchivo) as error:
        leer_ventas(excel([fila_ok()], columnas=columnas))
    assert faltante in str(error.value)


def test_archivo_que_no_es_xlsx_se_rechaza():
    with pytest.raises(ErrorArchivo):
        leer_ventas(b"esto no es un excel")


def test_columnas_que_sobran_se_ignoran():
    # Bsale trae 36 columnas; el sistema solo usa 7.
    r = leer_ventas(
        excel(
            [fila_ok(**{"Nombre Cliente": "Sin cliente", "Vendedor": "Ana"})],
            extras=["Nombre Cliente", "Vendedor"],
        )
    )
    assert len(r.ventas) == 1
    assert set(r.ventas[0]) == {
        "documento",
        "fecha_hora",
        "sucursal",
        "sku",
        "cantidad",
        "precio_bruto_unitario",
    }


def test_el_orden_de_las_columnas_no_importa():
    r = leer_ventas(excel([fila_ok()], columnas=list(reversed(REQUERIDAS))))
    assert len(r.ventas) == 1
    assert r.ventas[0]["sku"] == "P02"


def test_archivo_solo_con_encabezados_da_cero_ventas():
    r = leer_ventas(excel([]))
    assert r.ventas == []
    assert r.rechazadas == []


# --- Filas que no son venta ----------------------------------------------

def test_la_fila_de_total_se_ignora_sin_contarla_como_rechazo():
    total = {"Precio Bruto Unitario": "Total", "Cantidad": 94}
    r = leer_ventas(excel([fila_ok(), total]))
    assert len(r.ventas) == 1
    assert r.rechazadas == []


@pytest.mark.parametrize("tipo", ["devolucion", "nota de credito", "anulacion", ""])
def test_tipo_de_movimiento_distinto_de_venta_se_rechaza_y_se_avisa(tipo):
    r = leer_ventas(excel([fila_ok(**{"Tipo Movimiento": tipo})]))
    assert r.ventas == []
    assert len(r.rechazadas) == 1


def test_el_aviso_dice_en_que_fila_del_excel_esta_el_problema():
    # La fila 1 son los encabezados; la primera venta es la fila 2.
    filas = [fila_ok(), fila_ok(Cantidad=0), fila_ok(SKU="P05")]
    r = leer_ventas(excel(filas))
    assert len(r.ventas) == 2
    assert r.rechazadas[0]["fila"] == 3


# --- Fecha y hora --------------------------------------------------------

def test_la_fecha_y_hora_en_texto_de_bsale_se_convierte():
    r = leer_ventas(excel([fila_ok(**{"Fecha y Hora Venta": "20/12/2026 10:27:36"})]))
    assert r.ventas[0]["fecha_hora"] == datetime(2026, 12, 20, 10, 27, 36)


@pytest.mark.parametrize("fecha", ["32/12/2026 10:00:00", "ayer", "", None])
def test_fecha_invalida_se_rechaza_y_se_avisa(fecha):
    r = leer_ventas(excel([fila_ok(**{"Fecha y Hora Venta": fecha})]))
    assert r.ventas == []
    assert "fecha" in r.rechazadas[0]["motivo"].lower()


# --- Mismo documento y SKU repetidos -------------------------------------
# Decisión del 21-12: las líneas repetidas se suman.

def test_mismo_documento_y_sku_dos_veces_se_suman():
    filas = [fila_ok(Cantidad=2), fila_ok(Cantidad=3)]
    r = leer_ventas(excel(filas))
    assert len(r.ventas) == 1
    assert r.ventas[0]["cantidad"] == 5


def test_mismo_sku_en_documentos_distintos_no_se_suma():
    filas = [fila_ok(**{"Numero del documento": 1}), fila_ok(**{"Numero del documento": 2})]
    r = leer_ventas(excel(filas))
    assert len(r.ventas) == 2


def test_mismo_documento_con_skus_distintos_son_lineas_distintas():
    filas = [fila_ok(SKU="P02"), fila_ok(SKU="P05")]
    r = leer_ventas(excel(filas))
    assert sorted(v["sku"] for v in r.ventas) == ["P02", "P05"]


# --- Formato real de Bsale -----------------------------------------------

def test_archivo_con_dimensiones_mal_declaradas_se_lee_completo():
    # El Excel de Bsale declara la hoja como A1 y solo se leía una columna.
    import re
    import zipfile

    original = excel([fila_ok()])
    entrada = zipfile.ZipFile(io.BytesIO(original))
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w") as nuevo:
        for item in entrada.namelist():
            datos = entrada.read(item)
            if item == "xl/worksheets/sheet1.xml":
                datos = re.sub(rb'<dimension ref="[^"]*"\s*/>', b'<dimension ref="A1"/>', datos)
            nuevo.writestr(item, datos)
    r = leer_ventas(salida.getvalue())
    assert len(r.ventas) == 1


def test_misma_boleta_y_sku_en_dos_sucursales_no_se_suman():
    filas = [fila_ok(Sucursal="Centro"), fila_ok(Sucursal="Costanera")]
    r = leer_ventas(excel(filas, extras=[]))
    assert len(r.ventas) == 2
