"""Pruebas de v1.0: cómo se lee y se muestra una cantidad escrita a mano."""
import importlib

import pytest


def cantidades():
    return importlib.import_module("app.aviso")


@pytest.mark.parametrize(
    "texto, unidad, guardado",
    [
        ("2,5", "g", 2500),
        ("2.5", "g", 2500),
        ("2.500", "g", 2500),   # el punto es decimal: dos kilos y medio, no 2500 kilos
        ("2,500", "ml", 2500),
        (" 8 ", "g", 8000),
        ("0,001", "g", 1),
        (",5", "ml", 500),
        ("0", "g", 0),
        ("12", "un", 12),
    ],
)
def test_lee_kilos_litros_y_unidades(texto, unidad, guardado):
    assert cantidades().leer(texto, unidad) == guardado


@pytest.mark.parametrize(
    "texto, unidad, pista",
    [
        ("", "g", "Escribe"),
        ("mucho", "g", "número"),
        ("-1", "g", "negativ"),
        ("1.000,5", "g", "un solo"),
        ("2,5000", "g", "3 decimales"),
        ("2,", "g", "número"),
        ("1e3", "g", "número"),
        ("١٢", "un", "número"),
        ("2.500", "un", "entero"),
        ("2,5", "un", "entero"),
        ("10001", "g", "demasiado"),
        ("9" * 400, "g", "demasiado"),
    ],
)
def test_rechaza_con_un_mensaje_claro(texto, unidad, pista):
    with pytest.raises(cantidades().CantidadInvalida) as error:
        cantidades().leer(texto, unidad)
    assert pista in str(error.value)


@pytest.mark.parametrize(
    "cantidad, unidad, por_paquete, palabras",
    [
        (2500, "g", None, "2 kilos y 500 gramos"),
        (1000, "g", None, "1 kilo"),
        (250, "g", None, "250 gramos"),
        (0, "g", None, "0 kilos"),
        (2500000, "g", None, "2500 kilos"),
        (1001, "ml", None, "1 litro y 1 mililitro"),
        (0, "ml", None, "0 litros"),
        (1, "un", None, "1 unidad"),
        (12, "un", None, "12 unidades"),
        (120, "un", 50, "120 hojas"),
    ],
)
def test_en_palabras_no_usa_separadores(cantidad, unidad, por_paquete, palabras):
    assert cantidades().en_palabras(cantidad, unidad, por_paquete) == palabras
