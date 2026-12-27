"""Límite de intentos de inicio de sesión, por usuario y por IP, con espera creciente.

Los contadores viven en la memoria del proceso: sirve para un solo servidor y se
pierden al reiniciar.
"""
import math
import time
from threading import Lock

ahora = time.monotonic  # las pruebas lo cambian por un reloj falso

# Fallos sin espera. La IP tiene más margen porque todo un local puede salir por la misma.
FALLOS_LIBRES = {"usuario": 5, "ip": 20}
ESPERA_INICIAL, ESPERA_MAXIMA = 30, 5 * 60  # segundos; se duplica con cada fallo nuevo
OLVIDO = 60 * 60  # sin fallos durante este tiempo, la cuenta vuelve a cero

_fallos: dict[tuple[str, str], tuple[int, float]] = {}  # (tipo, valor) -> (cuántos, el último)
# (usuario, ip) que ya entraron bien. A ellos no los frenan los fallos que otros
# hagan con su nombre: así un atacante no deja fuera al dueño de la cuenta.
_conocidas: set[tuple[str, str]] = set()
_candado = Lock()


def olvidar_todo() -> None:
    _fallos.clear()
    _conocidas.clear()


def _espera(tipo: str, cuantos: int) -> int:
    sobran = cuantos - FALLOS_LIBRES[tipo]
    return 0 if sobran < 0 else min(ESPERA_INICIAL * 2 ** min(sobran, 10), ESPERA_MAXIMA)


def intentar(usuario: str, ip: str) -> int:
    """Segundos que faltan para poder probar. Con 0 se puede, y el intento queda anotado.

    Se anota como fallo antes de comprobar la clave, para que muchas peticiones
    a la vez no se salten el límite; si la clave era buena, `acierto` lo deshace.
    """
    with _candado:
        t = ahora()
        for clave in [c for c, (_, ultimo) in _fallos.items() if t - ultimo >= OLVIDO]:
            del _fallos[clave]
        claves = [("usuario", usuario), ("ip", ip)]
        revisar = claves[1:] if (usuario, ip) in _conocidas else claves
        faltan = 0
        for clave in revisar:
            cuantos, ultimo = _fallos.get(clave, (0, t))
            faltan = max(faltan, ultimo + _espera(clave[0], cuantos) - t)
        if faltan > 0:
            return math.ceil(faltan)
        for clave in claves:
            _fallos[clave] = (_fallos.get(clave, (0, t))[0] + 1, t)
        return 0


def acierto(usuario: str, ip: str) -> None:
    with _candado:
        _conocidas.add((usuario, ip))
        _fallos.pop(("usuario", usuario), None)
        # La IP conserva sus fallos (tener una cuenta no sirve para borrarlos), pero
        # quien acaba de entrar no deja una espera nueva a sus compañeros.
        cuantos, _ = _fallos.get(("ip", ip), (1, 0))
        _fallos[("ip", ip)] = (cuantos - 1, ahora() - ESPERA_MAXIMA)
