"""Base de datos SQLite: conexión y tablas de la versión v0.1.

El archivo `sushi.db` se crea en la raíz del proyecto. Está en .gitignore:
no se sube a GitHub, se recrea con `python -m app.seed`.
"""
import sqlite3
from pathlib import Path

RUTA_BD = Path(__file__).resolve().parent.parent / "sushi.db"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS sucursal (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre  TEXT NOT NULL UNIQUE,
    enfoque TEXT NOT NULL CHECK (enfoque IN ('sala', 'delivery', 'mixto'))
);

CREATE TABLE IF NOT EXISTS usuario (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_usuario TEXT NOT NULL UNIQUE,
    clave_hash     TEXT NOT NULL,
    rol            TEXT NOT NULL CHECK (rol IN ('trabajador', 'barra', 'salon', 'encargado', 'supervisor')),
    sucursal_id    INTEGER REFERENCES sucursal(id),
    -- el supervisor ve todas las sucursales: no pertenece a una sola
    CHECK ((rol = 'supervisor' AND sucursal_id IS NULL)
        OR (rol <> 'supervisor' AND sucursal_id IS NOT NULL))
);

-- Catálogo (v0.2). Se carga desde docs/datos/catalogo-inventado.md.
CREATE TABLE IF NOT EXISTS insumo (
    id             TEXT PRIMARY KEY,
    nombre         TEXT NOT NULL UNIQUE,
    unidad         TEXT NOT NULL CHECK (unidad IN ('g', 'ml', 'un')),
    prioridad      INTEGER NOT NULL CHECK (prioridad IN (1, 2, 3)),
    vida_util_dias INTEGER NOT NULL CHECK (vida_util_dias > 0),
    -- viene del catálogo; 'ambas' es cocina y barra, 'salon' es la mesa
    area           TEXT NOT NULL CHECK (area IN ('cocina', 'barra', 'ambas', 'salon')),
    -- unidades por paquete, si el insumo se cuenta por paquete (alga nori: 50 hojas)
    por_paquete    INTEGER CHECK (por_paquete IS NULL OR por_paquete > 0)
);

CREATE TABLE IF NOT EXISTS plato (
    id        TEXT PRIMARY KEY,
    sku       TEXT NOT NULL UNIQUE,  -- código de Bsale; en el catálogo inventado es igual al id
    nombre    TEXT NOT NULL UNIQUE,
    categoria TEXT NOT NULL,
    precio    INTEGER NOT NULL CHECK (precio > 0)  -- pesos chilenos, sin decimales
);

-- Una fila por insumo de cada plato: cantidad por UNA unidad vendida.
CREATE TABLE IF NOT EXISTS receta (
    plato_id  TEXT NOT NULL REFERENCES plato(id),
    insumo_id TEXT NOT NULL REFERENCES insumo(id),
    cantidad  REAL NOT NULL CHECK (cantidad > 0),
    PRIMARY KEY (plato_id, insumo_id)
);

-- Ventas (v0.2). Cada subida de un Excel es una carga.
-- venta.sku e insumo_id no llevan FOREIGN KEY: recargar el catálogo borra y
-- recrea esas tablas, y no debe fallar porque haya ventas guardadas.
CREATE TABLE IF NOT EXISTS carga (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id       INTEGER NOT NULL REFERENCES usuario(id),
    subida_en        TEXT NOT NULL,
    lineas_guardadas INTEGER NOT NULL DEFAULT 0,
    lineas_repetidas INTEGER NOT NULL DEFAULT 0,
    incompleta       INTEGER NOT NULL DEFAULT 0 CHECK (incompleta IN (0, 1))
);

-- Detalle por boleta y plato. Se conserva 90 días; después solo queda
-- el resumen de consumo_diario.
CREATE TABLE IF NOT EXISTS venta (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    carga_id              INTEGER NOT NULL REFERENCES carga(id),
    sucursal_id           INTEGER NOT NULL REFERENCES sucursal(id),
    documento             TEXT NOT NULL,
    fecha_hora            TEXT NOT NULL,  -- ISO: 2026-12-21T21:15:00
    jornada               TEXT NOT NULL,  -- día con corte a las 05:00: 2026-12-21
    sku                   TEXT NOT NULL,
    cantidad              INTEGER NOT NULL CHECK (cantidad >= 1),
    precio_bruto_unitario INTEGER NOT NULL CHECK (precio_bruto_unitario > 0),
    UNIQUE (sucursal_id, documento, sku)
);
CREATE INDEX IF NOT EXISTS idx_venta_sucursal_jornada ON venta (sucursal_id, jornada);

-- Lo que no entró en una carga: filas con error, platos no reconocidos, etc.
CREATE TABLE IF NOT EXISTS carga_aviso (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    carga_id INTEGER NOT NULL REFERENCES carga(id),
    fila     INTEGER,  -- fila del Excel, si se conoce
    motivo   TEXT NOT NULL
);

-- Un día que una sucursal no abrió (feriado o fuerza mayor). Lo marca el supervisor.
CREATE TABLE IF NOT EXISTS dia_cerrado (
    sucursal_id INTEGER NOT NULL REFERENCES sucursal(id),
    jornada     TEXT NOT NULL,
    motivo      TEXT NOT NULL CHECK (motivo IN ('feriado', 'fuerza_mayor')),
    usuario_id  INTEGER NOT NULL REFERENCES usuario(id),
    marcado_en  TEXT NOT NULL,
    PRIMARY KEY (sucursal_id, jornada)
);

-- Resumen permanente: insumo gastado por sucursal y jornada.
CREATE TABLE IF NOT EXISTS consumo_diario (
    sucursal_id INTEGER NOT NULL REFERENCES sucursal(id),
    jornada     TEXT NOT NULL,
    insumo_id   TEXT NOT NULL,
    cantidad    REAL NOT NULL CHECK (cantidad > 0),
    PRIMARY KEY (sucursal_id, jornada, insumo_id)
);

CREATE TABLE IF NOT EXISTS conteo (
    sucursal_id INTEGER NOT NULL REFERENCES sucursal(id),
    jornada     TEXT NOT NULL,
    insumo_id   TEXT NOT NULL REFERENCES insumo(id),
    cantidad    INTEGER NOT NULL CHECK (cantidad >= 0),
    usuario_id  INTEGER NOT NULL REFERENCES usuario(id),
    anotado_en  TEXT NOT NULL,
    PRIMARY KEY (sucursal_id, jornada, insumo_id)
);

CREATE TABLE IF NOT EXISTS recepcion (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    sucursal_id INTEGER NOT NULL REFERENCES sucursal(id),
    jornada     TEXT NOT NULL,
    insumo_id   TEXT NOT NULL REFERENCES insumo(id),
    cantidad    INTEGER NOT NULL CHECK (cantidad >= 1),
    usuario_id  INTEGER NOT NULL REFERENCES usuario(id),
    anotado_en  TEXT NOT NULL,
    -- borrada: deja de sumar, pero la fila se queda
    borrada_en  TEXT,
    borrada_por INTEGER REFERENCES usuario(id)
);

-- Lo que debe haber en la mesa (v1.0): se usa como promedio de los insumos del salón.
-- usuario_id y anotado_en quedan vacíos en los valores iniciales.
CREATE TABLE IF NOT EXISTS esperado (
    sucursal_id INTEGER NOT NULL REFERENCES sucursal(id),
    insumo_id   TEXT NOT NULL,  -- sin FOREIGN KEY, igual que en venta
    cantidad    INTEGER NOT NULL CHECK (cantidad >= 1),
    usuario_id  INTEGER REFERENCES usuario(id),
    anotado_en  TEXT,
    PRIMARY KEY (sucursal_id, insumo_id)
);

-- Feriado o promoción: el local abre y se prepara como día fuerte.
CREATE TABLE IF NOT EXISTS dia_especial (
    sucursal_id INTEGER NOT NULL REFERENCES sucursal(id),
    jornada     TEXT NOT NULL,
    motivo      TEXT NOT NULL CHECK (motivo IN ('feriado', 'promocion')),
    usuario_id  INTEGER NOT NULL REFERENCES usuario(id),
    marcado_en  TEXT NOT NULL,
    PRIMARY KEY (sucursal_id, jornada)
);
-- Trazabilidad (v1.0): cada cambio o borrado. No se edita ni se borra.
CREATE TABLE IF NOT EXISTS bitacora (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    sucursal_id INTEGER NOT NULL REFERENCES sucursal(id),
    usuario_id  INTEGER NOT NULL REFERENCES usuario(id),
    anotado_en  TEXT NOT NULL,
    accion      TEXT NOT NULL,
    detalle     TEXT NOT NULL,
    antes       TEXT,
    despues     TEXT
);
"""


def conectar() -> sqlite3.Connection:
    conexion = sqlite3.connect(RUTA_BD)
    conexion.row_factory = sqlite3.Row  # las filas se leen por nombre de columna
    conexion.execute("PRAGMA foreign_keys = ON")
    crear_tablas(conexion)  # una base creada con una versión anterior se pone al día sola
    return conexion


def listar_sucursales(conexion: sqlite3.Connection) -> list[dict]:
    return [dict(f) for f in conexion.execute("SELECT id, nombre FROM sucursal ORDER BY id")]


# Valores iniciales inventados, en g o ml: jengibre, soya, teriyaki y wasabi de mesa.
ESPERADO_INICIAL = {"I99": 500, "I100": 2000, "I101": 1000, "I102": 200}


def poner_esperados_iniciales(conexion: sqlite3.Connection) -> None:
    """Para cada sucursal, sin pisar lo que ya se haya cambiado."""
    for insumo_id, cantidad in ESPERADO_INICIAL.items():
        conexion.execute(
            "INSERT OR IGNORE INTO esperado (sucursal_id, insumo_id, cantidad)"
            " SELECT id, ?, ? FROM sucursal",
            (insumo_id, cantidad),
        )


def _columnas(conexion, tabla: str) -> set[str]:
    return {f[1] for f in conexion.execute(f"PRAGMA table_info({tabla})")}


def crear_tablas(conexion: sqlite3.Connection) -> None:
    sin_esperados = not _columnas(conexion, "esperado")
    conexion.executescript(ESQUEMA)
    # CREATE TABLE IF NOT EXISTS no agrega columnas a una tabla que ya existe.
    if "borrada_en" not in _columnas(conexion, "recepcion"):
        with conexion:
            conexion.execute("ALTER TABLE recepcion ADD COLUMN borrada_en TEXT")
            conexion.execute("ALTER TABLE recepcion ADD COLUMN borrada_por INTEGER REFERENCES usuario(id)")
    if sin_esperados:
        with conexion:
            poner_esperados_iniciales(conexion)
