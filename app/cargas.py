"""Guardar en la base las ventas ya leídas y validadas de un Excel.

Todo ocurre en una sola transacción: si algo falla a la mitad, no queda
una carga a medias. Las ventas se insertan en lotes, no de una vez.
"""
import sqlite3
from datetime import date, datetime, timedelta

from app.ventas import Resultado

TAMANO_LOTE = 500
DIAS_DE_DETALLE = 90
HORA_DE_CORTE = 5  # el día de venta cambia a las 05:00


def jornada_de(fecha_hora: datetime) -> date:
    """Día de venta: lo vendido entre las 00:00 y las 04:59 cuenta para el día anterior."""
    return (fecha_hora - timedelta(hours=HORA_DE_CORTE)).date()


def _lotes(lista, tamano):
    for i in range(0, len(lista), tamano):
        yield lista[i : i + tamano]


def guardar_carga(
    conexion: sqlite3.Connection, resultado: Resultado, usuario, ahora: datetime | None = None
) -> dict:
    """Guarda las ventas de una carga y devuelve un resumen.

    El Encargado solo guarda filas de su sucursal; el Supervisor, de todas.
    """
    ahora = ahora or datetime.now()
    limite = jornada_de(ahora) - timedelta(days=DIAS_DE_DETALLE)
    sucursales = {
        f["nombre"].strip().lower(): f["id"]
        for f in conexion.execute("SELECT id, nombre FROM sucursal")
    }
    skus = {f["sku"] for f in conexion.execute("SELECT sku FROM plato")}

    avisos = [(r["fila"], r["motivo"]) for r in resultado.rechazadas]
    incompleta = False
    validas = []  # (sucursal_id, venta, jornada)
    for v in resultado.ventas:
        donde = f"boleta {v['documento']}, SKU {v['sku']}"
        sucursal_id = sucursales.get(v["sucursal"].strip().lower())
        if sucursal_id is None:
            avisos.append((None, f"Sucursal no reconocida «{v['sucursal']}» ({donde})"))
        elif usuario["rol"] != "supervisor" and sucursal_id != usuario["sucursal_id"]:
            avisos.append((None, f"Fila de otra sucursal, no se guardó ({donde})"))
        elif v["sku"] not in skus:
            incompleta = True
            avisos.append((None, f"SKU {v['sku']} no está en el catálogo (boleta {v['documento']})"))
        elif jornada_de(v["fecha_hora"]) < limite:
            avisos.append((None, f"Venta de hace más de {DIAS_DE_DETALLE} días, no se guardó ({donde})"))
        else:
            validas.append((sucursal_id, v, jornada_de(v["fecha_hora"])))

    with conexion:
        carga_id = conexion.execute(
            "INSERT INTO carga (usuario_id, subida_en) VALUES (?, ?)",
            (usuario["id"], ahora.isoformat(timespec="seconds")),
        ).lastrowid

        antes = conexion.total_changes
        for lote in _lotes(validas, TAMANO_LOTE):
            conexion.executemany(
                "INSERT OR IGNORE INTO venta (carga_id, sucursal_id, documento, fecha_hora,"
                " jornada, sku, cantidad, precio_bruto_unitario) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        carga_id,
                        sucursal_id,
                        v["documento"],
                        v["fecha_hora"].isoformat(timespec="seconds"),
                        jornada.isoformat(),
                        v["sku"],
                        v["cantidad"],
                        v["precio_bruto_unitario"],
                    )
                    for sucursal_id, v, jornada in lote
                ],
            )
        guardadas = conexion.total_changes - antes
        repetidas = len(validas) - guardadas

        conexion.executemany(
            "INSERT INTO carga_aviso (carga_id, fila, motivo) VALUES (?, ?, ?)",
            [(carga_id, fila, motivo) for fila, motivo in avisos],
        )
        conexion.execute(
            "UPDATE carga SET lineas_guardadas = ?, lineas_repetidas = ?, incompleta = ?"
            " WHERE id = ?",
            (guardadas, repetidas, int(incompleta), carga_id),
        )
        for sucursal_id, jornada in {(s, j.isoformat()) for s, _, j in validas}:
            _recalcular_consumo(conexion, sucursal_id, jornada)
        _borrar_antiguas(conexion, jornada_de(ahora), DIAS_DE_DETALLE)

    return {
        "carga_id": carga_id,
        "guardadas": guardadas,
        "repetidas": repetidas,
        "avisos": len(avisos),
        "lista_avisos": [{"fila": fila, "motivo": motivo} for fila, motivo in avisos],
        "incompleta": incompleta,
    }


def _recalcular_consumo(conexion, sucursal_id, jornada):
    """Rehace el resumen de un día desde sus ventas: repetir una carga no lo altera."""
    conexion.execute(
        "DELETE FROM consumo_diario WHERE sucursal_id = ? AND jornada = ?", (sucursal_id, jornada)
    )
    conexion.execute(
        "INSERT INTO consumo_diario (sucursal_id, jornada, insumo_id, cantidad)"
        " SELECT v.sucursal_id, v.jornada, r.insumo_id, SUM(v.cantidad * r.cantidad)"
        " FROM venta v JOIN plato p ON p.sku = v.sku JOIN receta r ON r.plato_id = p.id"
        " WHERE v.sucursal_id = ? AND v.jornada = ?"
        " GROUP BY r.insumo_id",
        (sucursal_id, jornada),
    )


def _borrar_antiguas(conexion, hoy: date, dias: int) -> int:
    corte = (hoy - timedelta(days=dias)).isoformat()
    return conexion.execute("DELETE FROM venta WHERE jornada < ?", (corte,)).rowcount


def purgar_ventas_antiguas(
    conexion: sqlite3.Connection, hoy: date, dias: int = DIAS_DE_DETALLE
) -> int:
    """Borra el detalle de ventas de hace más de `dias` días. El resumen diario se queda."""
    with conexion:
        return _borrar_antiguas(conexion, hoy, dias)
