"""Conteos y recepciones INVENTADOS de hoy, para mostrar los cuatro niveles del aviso.

Uso, desde la raíz del proyecto y con el entorno activado:
    python -m app.demo

Se puede repetir: reescribe los conteos de la demo y no vuelve a anotar recepciones.
No borra nada.
"""
import sqlite3
from datetime import datetime, timedelta

from app import historial
from app.cargas import jornada_de
from app.db import conectar, poner_esperados_iniciales
from app.gasto import gasto_del_dia
from app.mi_local import ahora

SUCURSALES = (1, 2)
SIN_CONTAR = 2  # por área, los primeros de la lista


def _a_contar(conexion, sucursal_id: int, hoy) -> list[tuple[str, int]]:
    """(insumo, cuánto debe haber) para que salga cada nivel en cada área."""
    _, gasto = gasto_del_dia(conexion, sucursal_id, hoy)
    salon = conexion.execute(
        "SELECT i.id, i.area, i.prioridad, i.nombre, e.cantidad AS promedio"
        " FROM esperado e JOIN insumo i ON i.id = e.insumo_id WHERE e.sucursal_id = ? AND i.area = 'salon'",
        (sucursal_id,),
    )
    areas: dict[str, list] = {}
    for i in sorted(gasto + [dict(f) for f in salon], key=lambda i: (i["prioridad"], i["nombre"])):
        areas.setdefault(i["area"], []).append((i["id"], round(i["promedio"])))

    contados = []
    for area, insumos in areas.items():
        # El salón tiene solo 4: en la sucursal 1 salen los cuatro niveles; en la 2 quedan 2 sin contar.
        saltar = 0 if area == "salon" and sucursal_id == 1 else SIN_CONTAR
        turno = 0
        for insumo_id, p in insumos[saltar:]:
            if p < 10:  # muy poco para repartir en niveles: alcanza justo
                contados.append((insumo_id, p))
                continue
            # falta (50 %), poco (90 %), alcanza (100 %), sobra (150 %)
            contados.append((insumo_id, (p // 2, -(-p * 9 // 10), p, p * 3 // 2)[turno % 4]))
            turno += 1
    return contados


def cargar(conexion: sqlite3.Connection, momento: datetime) -> int:
    """Devuelve cuántos conteos dejó anotados."""
    hoy = jornada_de(momento)
    # Rellena los días sin ventas hasta anteayer; los que ya tienen no se tocan.
    historial.generar(conexion, hasta=hoy - timedelta(days=2))
    with conexion:
        poner_esperados_iniciales(conexion)  # lo de la mesa, sin pisar lo cambiado
    anotado = momento.isoformat(timespec="seconds")
    total = 0
    for sucursal_id in SUCURSALES:
        usuario = conexion.execute(
            "SELECT id FROM usuario WHERE sucursal_id = ? AND rol = 'encargado'", (sucursal_id,)
        ).fetchone()["id"]
        contados = _a_contar(conexion, sucursal_id, hoy)
        with conexion:
            for n, (insumo_id, hay) in enumerate(contados):
                clave = (sucursal_id, hoy.isoformat(), insumo_id)
                suma = "SELECT COALESCE(SUM(cantidad), 0) FROM recepcion" \
                       " WHERE sucursal_id = ? AND jornada = ? AND insumo_id = ? AND borrada_en IS NULL"
                recibido = conexion.execute(suma, clave).fetchone()[0]
                if not recibido and n % 3 == 0 and hay >= 4:  # una parte llega como recepción
                    recibido = hay // 4
                    conexion.execute(
                        "INSERT INTO recepcion (sucursal_id, jornada, insumo_id, cantidad, usuario_id, anotado_en)"
                        " VALUES (?, ?, ?, ?, ?, ?)",
                        (*clave, recibido, usuario, anotado),
                    )
                conexion.execute(
                    "INSERT OR REPLACE INTO conteo"
                    " (sucursal_id, jornada, insumo_id, cantidad, usuario_id, anotado_en)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (*clave, max(0, hay - recibido), usuario, anotado),
                )
        total += len(contados)
    return total


if __name__ == "__main__":
    bd = conectar()
    momento = ahora()
    n = cargar(bd, momento)
    bd.close()
    print(f"Demo lista para hoy ({jornada_de(momento)}): {n} conteos. Abre /aviso.")
