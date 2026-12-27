"""Semanas de ventas INVENTADAS, para poder ver los promedios de v0.3.

Uso, desde la raíz del proyecto y con el entorno activado:
    python -m app.historial

No borra nada. Salta los días que ya tienen ventas. `python -m app.seed` lo quita.
"""
import random
import sqlite3
from datetime import date, datetime, time, timedelta

from app.cargas import guardar_carga, jornada_de
from app.db import conectar
from app.ventas import Resultado

SEMANAS = 8
# Unidades aproximadas por día, de lunes a domingo, en un local mediano.
UNIDADES = [150, 160, 170, 200, 270, 300, 250]


def generar(conexion: sqlite3.Connection, hasta: date, semanas: int = SEMANAS) -> int:
    """Crea ventas hasta `hasta` (incluido). Devuelve cuántas líneas guardó."""
    skus = [f["sku"] for f in conexion.execute("SELECT sku FROM plato ORDER BY sku")]
    supervisor = conexion.execute("SELECT * FROM usuario WHERE rol = 'supervisor'").fetchone()
    ocupados = {
        (f["sucursal_id"], f["jornada"])
        for f in conexion.execute("SELECT DISTINCT sucursal_id, jornada FROM consumo_diario")
    }
    azar = random.Random(23)  # siempre las mismas cifras
    ventas = []
    for sucursal in conexion.execute("SELECT id, nombre FROM sucursal ORDER BY id").fetchall():
        for atras in range(semanas * 7 - 1, -1, -1):
            dia = hasta - timedelta(days=atras)
            total = round(UNIDADES[dia.weekday()] * azar.uniform(0.9, 1.1))
            platos = azar.choices(skus, k=total)
            if (sucursal["id"], dia.isoformat()) in ocupados:
                continue
            for sku in set(platos):
                ventas.append(
                    {
                        "documento": f"INV-{sucursal['id']}-{dia}",
                        "fecha_hora": datetime.combine(dia, time(20, 0)),
                        "sucursal": sucursal["nombre"],
                        "sku": sku,
                        "cantidad": platos.count(sku),
                        "precio_bruto_unitario": 5000,
                    }
                )
    if not ventas:
        return 0
    ahora = datetime.combine(hasta + timedelta(days=1), time(12, 0))
    return guardar_carga(conexion, Resultado(ventas=ventas), supervisor, ahora=ahora)["guardadas"]


if __name__ == "__main__":
    bd = conectar()
    lineas = generar(bd, hasta=jornada_de(datetime.now()) - timedelta(days=2))
    bd.close()
    print(f"Historial inventado: {lineas} líneas nuevas. Ayer quedó sin subir a propósito.")
