"""Datos del panel de consumo: qué se gastó en una sucursal un día."""
import sqlite3


def _con_miles(numero: float) -> str:
    """Formato chileno: punto para los miles y coma para el decimal."""
    if abs(numero - round(numero)) < 1e-9:
        return f"{round(numero):,}".replace(",", ".")
    return f"{numero:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatear_cantidad(
    cantidad: float, unidad: str, por_paquete: int | None = None
) -> tuple[str, str]:
    """Texto para mostrar: 8400 g se ve como 8,4 kg, 2500 ml como 2,5 L y 130 hojas de nori
    (paquetes de 50) como 2,6 paq."""
    if por_paquete:
        return _con_miles(cantidad / por_paquete), "paq"
    if unidad == "g" and cantidad >= 1000:
        return _con_miles(cantidad / 1000), "kg"
    if unidad == "ml" and cantidad >= 1000:
        return _con_miles(cantidad / 1000), "L"
    return _con_miles(cantidad), unidad


AREAS = ("cocina", "barra", "salon")


def consumo_del_dia(
    conexion: sqlite3.Connection, sucursal_id: int, jornada: str, area: str | None = None
) -> dict:
    """Los insumos agrupados por prioridad (1, 2 y 3), con lo gastado ese día.

    Con `area` ("cocina", "barra" o "salon") trae los de esa área (cocina y barra incluyen los de "ambas");
    sin `area`, todos. Incluye los que no se gastaron (cantidad 0). Dentro de cada
    grupo van primero los que más se gastaron.
    """
    if area is not None and area not in AREAS:
        raise ValueError(f"Área desconocida: {area!r}")
    filas = conexion.execute(
        "SELECT i.id, i.nombre, i.unidad, i.prioridad, i.por_paquete, COALESCE(c.cantidad, 0) AS cantidad"
        " FROM insumo i LEFT JOIN consumo_diario c"
        "   ON c.insumo_id = i.id AND c.sucursal_id = ? AND c.jornada = ?"
        " WHERE (? IS NULL OR i.area = ? OR (i.area = 'ambas' AND ? IN ('cocina', 'barra')))"
        " ORDER BY i.prioridad, cantidad DESC, i.nombre",
        (sucursal_id, jornada, area, area, area),
    ).fetchall()
    grupos = {1: [], 2: [], 3: []}
    for f in filas:
        valor, medida = formatear_cantidad(f["cantidad"], f["unidad"], f["por_paquete"])
        grupos[f["prioridad"]].append(
            {
                "id": f["id"],
                "nombre": f["nombre"],
                "cantidad": f["cantidad"],
                "valor": valor,
                "medida": medida,
            }
        )
    return grupos


def jornadas_disponibles(conexion: sqlite3.Connection, sucursal_id: int) -> list[str]:
    """Días con consumo guardado para la sucursal, el más nuevo primero."""
    filas = conexion.execute(
        "SELECT DISTINCT jornada FROM consumo_diario WHERE sucursal_id = ? ORDER BY jornada DESC",
        (sucursal_id,),
    )
    return [f["jornada"] for f in filas]


def ultimas_cargas(
    conexion: sqlite3.Connection, sucursal_id: int | None = None, limite: int = 10
) -> list[dict]:
    """Últimas subidas de Excel. Con sucursal, solo las de sus usuarios."""
    filas = conexion.execute(
        "SELECT c.id, c.subida_en, c.lineas_guardadas, c.lineas_repetidas, c.incompleta,"
        "       u.nombre_usuario"
        " FROM carga c JOIN usuario u ON u.id = c.usuario_id"
        " WHERE (? IS NULL OR u.sucursal_id = ?)"
        " ORDER BY c.id DESC LIMIT ?",
        (sucursal_id, sucursal_id, limite),
    )
    return [dict(f) for f in filas]
