"""Endurecimiento del inicio de sesión: límite de intentos y cookie solo por HTTPS.

Reglas del límite:
  5 fallos por usuario (o 20 por IP) -> 429 con espera de 30 s, que se duplica hasta 5 minutos.
  La respuesta es la misma exista o no el usuario.
  Una IP desde la que el usuario ya entró no queda bloqueada por los fallos de otras.
  Tras 1 hora sin fallos la cuenta se olvida.
"""
import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import limite_login
from app.main import app
from tests.unit.conftest import CLAVE

ATACANTE = "203.0.113.9"
LOCAL = "198.51.100.7"


@pytest.fixture(autouse=True)
def reloj(monkeypatch):
    """Reloj falso: reloj[0] += segundos. Cada prueba parte sin intentos anotados."""
    hora = [1000.0]
    monkeypatch.setattr(limite_login, "ahora", lambda: hora[0])
    limite_login.olvidar_todo()
    yield hora
    limite_login.olvidar_todo()


def entrar(usuario="encargado", clave=CLAVE, ip=ATACANTE):
    cliente = TestClient(app, client=(ip, 5000))
    return cliente.post("/api/login", json={"usuario": usuario, "clave": clave})


def fallar(veces, usuario="encargado", ip=ATACANTE):
    for _ in range(veces):
        assert entrar(usuario, "mala", ip).status_code == 401


def test_al_sexto_intento_responde_429_aunque_la_clave_sea_buena(cliente):
    fallar(5)
    r = entrar()
    assert r.status_code == 429
    assert r.headers["retry-after"] == "30"


def test_la_respuesta_no_delata_si_el_usuario_existe(cliente):
    fallar(5, "encargado", "192.0.2.1")
    fallar(5, "nadie", "192.0.2.2")
    existe = entrar("encargado", "mala", "192.0.2.3")
    no_existe = entrar("nadie", "mala", "192.0.2.4")
    assert existe.status_code == no_existe.status_code == 429
    assert existe.json() == no_existe.json()
    assert existe.headers["retry-after"] == no_existe.headers["retry-after"]


def test_la_espera_crece_y_tiene_tope(cliente, reloj):
    fallar(5)
    for espera in (30, 60, 120, 240, 300, 300):
        assert entrar(clave="mala").headers["retry-after"] == str(espera)
        reloj[0] += espera
        fallar(1)


def test_insistir_bloqueado_no_alarga_la_espera(cliente, reloj):
    fallar(5)
    reloj[0] += 20
    for _ in range(10):
        assert entrar().headers["retry-after"] == "10"
    reloj[0] += 10
    assert entrar().status_code == 200


def test_el_limite_por_ip_frena_el_probar_muchos_usuarios(cliente):
    for n in range(20):
        fallar(1, f"usuario{n}")
    assert entrar("supervisor").status_code == 429
    assert entrar("supervisor", ip=LOCAL).status_code == 200


def test_un_atacante_no_deja_fuera_al_usuario_en_su_ip_de_siempre(cliente, reloj):
    assert entrar(ip=LOCAL).status_code == 200
    fallar(5)
    for _ in range(8):  # el atacante vuelve a bloquear apenas vence cada espera
        reloj[0] += 300
        fallar(1)
    assert entrar(ip="192.0.2.50").status_code == 429
    assert entrar(ip=LOCAL).status_code == 200


def test_tras_una_hora_sin_fallos_se_empieza_de_cero(cliente, reloj):
    fallar(5)
    reloj[0] += 3601
    fallar(5)


def test_acertar_borra_los_fallos_del_usuario(cliente):
    fallar(4)
    assert entrar().status_code == 200
    fallar(5)


def test_acertar_no_borra_los_fallos_de_la_ip_ni_suma(cliente):
    for _ in range(30):
        assert entrar("supervisor").status_code == 200
    for n in range(19):
        fallar(1, f"usuario{n}")
    assert entrar("supervisor").status_code == 200
    fallar(1, "otro")
    assert entrar("supervisor", "mala", ip=ATACANTE).status_code == 429


def test_los_intentos_simultaneos_cuentan_antes_de_saber_el_resultado():
    esperas = [limite_login.intentar("encargado", ATACANTE) for _ in range(6)]
    assert esperas == [0, 0, 0, 0, 0, 30]


@pytest.mark.parametrize("valor, segura", [(None, False), ("0", False), ("1", True), ("true", True)])
def test_cookie_solo_por_https_segun_la_variable(cliente, monkeypatch, valor, segura):
    if valor is None:
        monkeypatch.delenv("SUSHI_COOKIE_SEGURA", raising=False)
    else:
        monkeypatch.setenv("SUSHI_COOKIE_SEGURA", valor)
    # Se carga una copia de app/main.py para que lea la variable de nuevo.
    spec = importlib.util.spec_from_file_location("main_copia", Path(limite_login.__file__).with_name("main.py"))
    copia = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(copia)
    r = TestClient(copia.app).post("/api/login", json={"usuario": "encargado", "clave": CLAVE})
    assert r.status_code == 200
    assert ("secure" in r.headers["set-cookie"].lower().split("; ")) is segura


def test_tras_esperar_un_acierto_no_vuelve_a_bloquear_la_ip(cliente, reloj):
    for n in range(20):
        fallar(1, f"usuario{n}")
    reloj[0] += 30
    assert entrar("supervisor").status_code == 200
    assert entrar("encargado").status_code == 200


def test_la_pantalla_de_login_muestra_el_mensaje_del_servidor(cliente):
    """También en el 429: antes solo lo hacía en el 401 y si no decía "código 429"."""
    texto = cliente.get("/login").text
    assert 'typeof datos?.detail === "string" ? datos.detail' in texto
    assert "estado === 401" not in texto
