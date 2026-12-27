"""Contraseñas: se guardan como hash, nunca en texto.

Un hash es una huella de la contraseña: de la clave se llega a la huella,
pero de la huella no se puede volver a la clave. Para comprobar un inicio
de sesión se calcula la huella de lo que escribieron y se compara.
La "sal" es un texto al azar que se mezcla antes, para que dos personas con
la misma clave no tengan la misma huella.
"""
import hashlib
import hmac
import secrets

# scrypt viene con Python: no hace falta instalar nada.
_N, _R, _P = 2**14, 8, 1


def hashear_clave(clave: str) -> str:
    sal = secrets.token_bytes(16)
    huella = hashlib.scrypt(clave.encode(), salt=sal, n=_N, r=_R, p=_P)
    return f"scrypt${sal.hex()}${huella.hex()}"


def clave_correcta(clave: str, guardado: str) -> bool:
    try:
        _, sal_hex, huella_hex = guardado.split("$")
        sal = bytes.fromhex(sal_hex)
        esperada = bytes.fromhex(huella_hex)
    except ValueError:
        return False
    huella = hashlib.scrypt(clave.encode(), salt=sal, n=_N, r=_R, p=_P)
    return hmac.compare_digest(huella, esperada)


# Hash de relleno: si el usuario no existe, igual se hace el cálculo, así
# la respuesta tarda lo mismo y no delata si el usuario existe o no.
HASH_DE_RELLENO = hashear_clave(secrets.token_hex(8))
