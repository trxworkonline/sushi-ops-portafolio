"""Restaura los datos de prueba (todos inventados).

Uso, desde la raíz del proyecto y con el entorno activado:
    python -m app.seed

Borra lo que haya en la base y vuelve a cargar los datos de abajo.
Las claves de este archivo son de prueba, no de personas reales.
"""
from app.catalogo import cargar_catalogo
from app.db import conectar, crear_tablas, poner_esperados_iniciales
from app.seguridad import hashear_clave

SUCURSALES = [
    ("Local Centro", "sala"),
    ("Local Costanera", "delivery"),
]

# (nombre_usuario, clave de prueba, rol, número de sucursal; None = todas)
USUARIOS = [
    ("trabajador.centro", "prueba-trabajador-1", "trabajador", 1),
    ("barra.centro", "prueba-barra-1", "barra", 1),
    ("salon.centro", "prueba-salon-1", "salon", 1),
    ("encargado.centro", "prueba-encargado-1", "encargado", 1),
    ("encargado.costanera", "prueba-encargado-2", "encargado", 2),
    ("supervisor", "prueba-supervisor-1", "supervisor", None),
]


def restaurar() -> None:
    conexion = conectar()
    crear_tablas(conexion)
    with conexion:
        for tabla in ("bitacora", "esperado", "conteo", "recepcion", "dia_especial", "dia_cerrado", "consumo_diario", "venta", "carga_aviso", "carga"):
            conexion.execute(f"DELETE FROM {tabla}")
        conexion.execute("DELETE FROM usuario")
        conexion.execute("DELETE FROM sucursal")
        conexion.execute("DELETE FROM sqlite_sequence WHERE name IN ('usuario', 'sucursal')")
        for nombre, enfoque in SUCURSALES:
            conexion.execute(
                "INSERT INTO sucursal (nombre, enfoque) VALUES (?, ?)", (nombre, enfoque)
            )
        for nombre_usuario, clave, rol, sucursal_id in USUARIOS:
            conexion.execute(
                "INSERT INTO usuario (nombre_usuario, clave_hash, rol, sucursal_id)"
                " VALUES (?, ?, ?, ?)",
                (nombre_usuario, hashear_clave(clave), rol, sucursal_id),
            )
        poner_esperados_iniciales(conexion)
    n_insumos, n_platos, _ = cargar_catalogo(conexion)
    conexion.close()
    print(
        f"Datos restaurados: {len(SUCURSALES)} sucursales, {len(USUARIOS)} usuarios, "
        f"{n_insumos} insumos y {n_platos} platos."
    )


if __name__ == "__main__":
    restaurar()
