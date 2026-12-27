"""Catálogo inventado: lee el documento y lo carga en la base.

Uso, desde la raíz del proyecto y con el entorno activado:
    python -m app.catalogo

La fuente de verdad es docs/datos/catalogo-inventado.md. Si cambias el documento,
vuelve a correr el comando: borra el catálogo de la base y lo carga de nuevo.
"""
import re
import sqlite3
from pathlib import Path

from app.db import conectar, crear_tablas

RUTA_CATALOGO = Path(__file__).resolve().parent.parent / "docs" / "datos" / "catalogo-inventado.md"

FILA_INSUMO = re.compile(r"^\| (I\d+) \| (.+?) \| (g|ml|un) \| ([123]) \| (\d+) \| (\w+) \|(?: (\d+|-) \|)?$")
AREAS_INSUMO = ("cocina", "barra", "ambas", "salon")
CATEGORIAS_BARRA = ("Bebidas", "Tragos y vinos")
FILA_PLATO = re.compile(r"^\| (P\d+) \| (.+?) \| ([\d.]+) \| (.+) \|$")
INGREDIENTE = re.compile(r"^(I\d+) ([\d.]+)$")


class ErrorCatalogo(ValueError):
    """El documento del catálogo tiene un dato que no cuadra."""


def leer_catalogo(ruta: Path = RUTA_CATALOGO):
    """Devuelve (insumos, platos, recetas) leídos del documento.

    insumos: (id, nombre, unidad, prioridad, vida_util_dias, area, por_paquete o None)
    platos:  (id, sku, nombre, categoria, precio)
    recetas: (plato_id, insumo_id, cantidad)
    """
    insumos, platos, recetas = [], [], []
    categoria = None
    en_platos = False
    for numero, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), start=1):
        if linea.startswith("## "):
            en_platos = linea.startswith("## Platos")
        elif linea.startswith("### ") and en_platos:
            # "### Combos (cada uno suma...)" -> categoría "Combos"
            categoria = re.sub(r"\s*\(.*\)$", "", linea[4:]).strip()

        m = FILA_INSUMO.match(linea)
        if m:
            i, nombre, unidad, prioridad, vida, area, paquete = m.groups()
            if area not in AREAS_INSUMO:
                raise ErrorCatalogo(f"línea {numero}: el insumo {i} tiene un área desconocida: {area!r}")
            por_paquete = int(paquete) if paquete and paquete != "-" else None
            insumos.append((i, nombre, unidad, int(prioridad), int(vida), area, por_paquete))
            continue

        m = FILA_PLATO.match(linea)
        if m and en_platos:
            i, nombre, precio, receta = m.groups()
            if categoria is None:
                raise ErrorCatalogo(f"línea {numero}: plato {i} sin categoría")
            platos.append((i, i, nombre, categoria, int(precio.replace(".", ""))))
            for parte in receta.split(" · "):
                ing = INGREDIENTE.match(parte)
                if not ing:
                    raise ErrorCatalogo(f"línea {numero}: receta de {i} ilegible: {parte!r}")
                recetas.append((i, ing.group(1), float(ing.group(2))))

    area_de = {fila[0]: fila[5] for fila in insumos}
    categoria_de = {fila[0]: fila[3] for fila in platos}
    for plato_id, insumo_id, _ in recetas:
        if insumo_id not in area_de:
            raise ErrorCatalogo(f"el plato {plato_id} usa {insumo_id}, que no existe")
        area = area_de[insumo_id]
        es_trago = categoria_de[plato_id] in CATEGORIAS_BARRA
        if area == "salon":
            raise ErrorCatalogo(f"{insumo_id} es del salón y no puede llevar receta ({plato_id})")
        if es_trago and area == "cocina":
            raise ErrorCatalogo(f"{insumo_id} es de cocina y lo usa el trago {plato_id}")
        if not es_trago and area == "barra":
            raise ErrorCatalogo(f"{insumo_id} es de barra y lo usa el plato de comida {plato_id}")
    return insumos, platos, recetas


def cargar_catalogo(conexion: sqlite3.Connection, ruta: Path = RUTA_CATALOGO) -> tuple[int, int, int]:
    """Borra el catálogo de la base y lo carga de nuevo. Devuelve los conteos."""
    insumos, platos, recetas = leer_catalogo(ruta)
    crear_tablas(conexion)
    with conexion:
        conexion.execute("DELETE FROM receta")
        conexion.execute("DELETE FROM plato")
        conexion.execute("DELETE FROM insumo")
        conexion.executemany("INSERT INTO insumo VALUES (?, ?, ?, ?, ?, ?, ?)", insumos)
        conexion.executemany("INSERT INTO plato VALUES (?, ?, ?, ?, ?)", platos)
        conexion.executemany("INSERT INTO receta VALUES (?, ?, ?)", recetas)
    return len(insumos), len(platos), len(recetas)


if __name__ == "__main__":
    con = conectar()
    n_insumos, n_platos, n_lineas = cargar_catalogo(con)
    print(f"Catálogo cargado: {n_insumos} insumos, {n_platos} platos, {n_lineas} líneas de receta.")
    con.close()
