"""Cabeceras de seguridad y tope al cuerpo de las peticiones."""
import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main
from tests.unit.conftest import CLAVE


@pytest.mark.parametrize("ruta", ["/login", "/salud", "/static/estilo.css", "/no-existe", "/api/yo"])
def test_toda_respuesta_lleva_las_cabeceras_de_seguridad(cliente, ruta):
    cabeceras = cliente.get(ruta).headers
    assert cabeceras["x-content-type-options"] == "nosniff"
    assert cabeceras["x-frame-options"] == "DENY"
    assert cabeceras["referrer-policy"] == "same-origin"
    assert "frame-ancestors 'none'" in cabeceras["content-security-policy"]


@pytest.mark.parametrize("valor, con_hsts", [("0", False), ("1", True)])
def test_hsts_solo_cuando_hay_https(cliente, monkeypatch, valor, con_hsts):
    monkeypatch.setenv("SUSHI_COOKIE_SEGURA", valor)
    # Se carga una copia de app/main.py para que lea la variable de nuevo.
    spec = importlib.util.spec_from_file_location("main_copia", Path(main.__file__))
    copia = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(copia)
    cabeceras = TestClient(copia.app).get("/salud").headers
    assert ("strict-transport-security" in cabeceras) is con_hsts


def _cuerpo_de_login(relleno: int) -> bytes:
    return b'{"usuario": "encargado", "clave": "' + CLAVE.encode() + b'", "x": "' + b"a" * relleno + b'"}'


def test_un_cuerpo_enorme_responde_413_sin_sesion(cliente):
    r = cliente.post(
        "/api/login", content=_cuerpo_de_login(main.MAX_CUERPO), headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 413


def test_el_tope_cuenta_los_bytes_aunque_no_se_anuncie_el_tamano(cliente):
    def trozos():
        cuerpo = _cuerpo_de_login(main.MAX_CUERPO)
        for i in range(0, len(cuerpo), 4096):
            yield cuerpo[i : i + 4096]

    r = cliente.post("/api/login", content=trozos(), headers={"Content-Type": "application/json"})
    assert r.status_code == 413


def test_la_subida_de_ventas_conserva_su_propio_tope(cliente):
    cliente.post("/api/login", json={"usuario": "encargado", "clave": CLAVE})
    r = cliente.post("/api/cargas", content=b"a" * (main.MAX_CUERPO * 2))
    assert r.status_code == 400  # llega entero y se rechaza por no ser un Excel
