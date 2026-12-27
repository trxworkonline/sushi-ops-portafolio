"""Crea un Excel de ventas INVENTADO con la forma del de Bsale, para probar la subida.

Uso, desde la raíz del proyecto y con el entorno activado:
    python -m app.ejemplo_ventas

Escribe docs/datos/ejemplo-ventas-inventado.xlsx. No tiene datos reales.
Trae a propósito una fila con cantidad 0, un SKU que no existe y la fila
de total, para ver cómo responde el sistema.
"""
from pathlib import Path

import openpyxl

SALIDA = Path(__file__).resolve().parent.parent / "docs" / "datos" / "ejemplo-ventas-inventado.xlsx"

ENCABEZADOS = [
    "Tipo Movimiento", "Numero del documento", "Fecha y Hora Venta", "Sucursal",
    "Vendedor", "Nombre Cliente", "SKU", "Producto / Servicio",
    "Precio Bruto Unitario", "Cantidad", "Venta Total Bruta",
]

# (boleta, fecha y hora, sucursal, SKU, plato, precio, cantidad)
VENTAS = [
    (2001, "20/12/2026 13:05:10", "Local Centro", "P02", "Camarón apanado", 12990, 2),
    (2001, "20/12/2026 13:05:10", "Local Centro", "P05", "Roll", 8990, 1),
    (2002, "20/12/2026 13:40:22", "Local Centro", "P35", "Roll", 9490, 3),
    (2003, "20/12/2026 20:15:03", "Local Centro", "P93", "Gyozas de pollo (5 un)", 4990, 2),
    (2003, "20/12/2026 20:15:03", "Local Centro", "P84", "Mojito clásico", 6900, 2),
    (2004, "20/12/2026 21:30:41", "Local Centro", "P95", "Combo 30 piezas A", 19990, 1),
    (2005, "21/12/2026 00:45:12", "Local Centro", "P02", "Camarón apanado", 12990, 1),
    (2006, "20/12/2026 14:10:55", "Local Costanera", "P02", "Camarón apanado", 12990, 4),
    (2006, "20/12/2026 14:10:55", "Local Costanera", "P94", "Gyozas de camarón (5 un)", 5490, 1),
    (2007, "20/12/2026 19:20:30", "Local Costanera", "P96", "Combo 30 piezas B", 20490, 2),
    (2008, "20/12/2026 22:05:09", "Local Costanera", "P98", "Mojito de maracuyá", 7900, 3),
    # A propósito, para ver los avisos:
    (2009, "20/12/2026 21:00:00", "Local Centro", "P05", "Roll", 8990, 0),
    (2010, "20/12/2026 21:10:00", "Local Centro", "ZZ-999", "Plato que no existe", 5000, 1),
]


def crear(ruta: Path = SALIDA) -> Path:
    libro = openpyxl.Workbook()
    hoja = libro.active
    hoja.title = "Sheet1"
    hoja.append(ENCABEZADOS)
    for boleta, fecha, sucursal, sku, plato, precio, cantidad in VENTAS:
        hoja.append(
            ["venta", boleta, fecha, sucursal, "Vendedor inventado", "Sin cliente",
             sku, plato, precio, cantidad, precio * cantidad]
        )
    hoja.append([None] * 8 + ["Total", None, sum(v[5] * v[6] for v in VENTAS)])
    ruta.parent.mkdir(parents=True, exist_ok=True)
    libro.save(ruta)
    return ruta


if __name__ == "__main__":
    print(f"Creado: {crear()}")
