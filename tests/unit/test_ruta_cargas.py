"""Pruebas de la ruta POST /api/cargas (el Encargado sube el Excel).

Se escribieron antes de la ruta. Usan una base temporal, nunca sushi.db.

Contrato:
    POST /api/cargas con el .xlsx como cuerpo (application/octet-stream)
      401 sin sesión · 403 si el rol es trabajador · 400 si el archivo no sirve
      413 si pesa más que el tope · 200 con el resumen de la carga
"""
from datetime import datetime, timedelta


from app import db as modulo_db
from app import ventas as modulo_ventas
from tests.unit.test_subida_ventas import excel, fila_ok

CLAVE = "clave-de-prueba"  # la misma que crea conftest.py

def entrar(cliente, usuario):
    r = cliente.post("/api/login", json={"usuario": usuario, "clave": CLAVE})
    assert r.status_code == 200


def subir(cliente, contenido):
    return cliente.post(
        "/api/cargas", content=contenido, headers={"Content-Type": "application/octet-stream"}
    )


def ayer():
    return datetime.now() - timedelta(days=1)


def venta(**cambios):
    fecha = ayer().strftime("%d/%m/%Y") + " 21:00:00"
    return fila_ok(**{"Sucursal": "Local Centro", "Fecha y Hora Venta": fecha, **cambios})


def ventas_guardadas():
    conexion = modulo_db.conectar()
    n = conexion.execute("SELECT COUNT(*) FROM venta").fetchone()[0]
    conexion.close()
    return n


def test_sin_sesion_responde_401(cliente):
    assert subir(cliente, excel([venta()])).status_code == 401
    assert ventas_guardadas() == 0


def test_el_trabajador_no_puede_subir(cliente):
    entrar(cliente, "trabajador")
    assert subir(cliente, excel([venta()])).status_code == 403
    assert ventas_guardadas() == 0


def test_el_encargado_sube_un_excel_valido(cliente):
    entrar(cliente, "encargado")
    r = subir(cliente, excel([venta(), venta(SKU="P05")]))
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["guardadas"] == 2
    assert cuerpo["incompleta"] is False
    assert ventas_guardadas() == 2


def test_el_supervisor_tambien_puede_subir(cliente):
    entrar(cliente, "supervisor")
    assert subir(cliente, excel([venta()])).status_code == 200


def test_un_archivo_que_no_es_excel_responde_400_con_el_motivo(cliente):
    entrar(cliente, "encargado")
    r = subir(cliente, b"esto no es un excel")
    assert r.status_code == 400
    assert "Excel" in r.json()["detail"]


def test_un_excel_sin_columnas_requeridas_responde_400(cliente):
    entrar(cliente, "encargado")
    r = subir(cliente, excel([venta()], columnas=["Sucursal", "SKU"]))
    assert r.status_code == 400
    assert "Faltan columnas" in r.json()["detail"]


def test_un_cuerpo_vacio_responde_400(cliente):
    entrar(cliente, "encargado")
    assert subir(cliente, b"").status_code == 400


def test_un_archivo_mas_grande_que_el_tope_responde_413(cliente, monkeypatch):
    monkeypatch.setattr(modulo_ventas, "MAX_BYTES", 100)
    entrar(cliente, "encargado")
    assert subir(cliente, excel([venta()])).status_code == 413
    assert ventas_guardadas() == 0


def test_la_respuesta_lista_lo_que_no_entro_con_su_fila(cliente):
    entrar(cliente, "encargado")
    r = subir(cliente, excel([venta(), venta(Cantidad=0)]))
    cuerpo = r.json()
    assert cuerpo["guardadas"] == 1
    assert cuerpo["lista_avisos"][0]["fila"] == 3


def test_la_respuesta_no_pasa_de_50_avisos(cliente):
    entrar(cliente, "encargado")
    filas = [venta(Cantidad=0, **{"Numero del documento": n}) for n in range(80)]
    cuerpo = subir(cliente, excel(filas)).json()
    assert cuerpo["avisos"] == 80
    assert len(cuerpo["lista_avisos"]) == 50


def test_la_carga_queda_a_nombre_de_quien_la_subio(cliente):
    entrar(cliente, "encargado")
    subir(cliente, excel([venta()]))
    conexion = modulo_db.conectar()
    fila = conexion.execute(
        "SELECT u.nombre_usuario FROM carga c JOIN usuario u ON u.id = c.usuario_id"
    ).fetchone()
    conexion.close()
    assert fila["nombre_usuario"] == "encargado"


# --- Página /subir -------------------------------------------------------

def test_la_pagina_de_subida_sin_sesion_lleva_al_login(cliente):
    r = cliente.get("/subir", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/login"


def test_la_pagina_de_subida_no_es_para_el_trabajador(cliente):
    entrar(cliente, "trabajador")
    r = cliente.get("/subir", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/inicio"


def test_el_encargado_ve_la_pagina_de_subida(cliente):
    entrar(cliente, "encargado")
    r = cliente.get("/subir")
    assert r.status_code == 200
    assert "Subir ventas del día" in r.text
    assert "Local Centro" in r.text
