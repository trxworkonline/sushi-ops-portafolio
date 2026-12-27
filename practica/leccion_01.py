# Lección 1: lo que ya leíste, practicando
# Hecha con IA (Claude). Datos inventados.
#
# Cómo se usa: reemplaza cada None por tu respuesta, guarda y ejecuta:
#     python practica/leccion_01.py 1     (solo el reto 1)
#     python practica/leccion_01.py       (todos)
# Haz un reto a la vez.

import sys

# Número de reto escrito al final del comando (si no hay, se muestran todos).
ELEGIDO = sys.argv[1] if len(sys.argv) > 1 else None


def revisar(numero, respuesta, esperado):
    if ELEGIDO and ELEGIDO != str(numero):
        return
    if respuesta is None:
        print(f"Reto {numero}: pendiente")
    elif respuesta == esperado:
        print(f"Reto {numero}: CORRECTO")
    else:
        print(f"Reto {numero}: revisa. Tu respuesta dio {respuesta!r}")


# --- Reto 1: lista ---------------------------------------------
# Varios valores en orden. Se piden por posición y se cuenta desde 0.
insumos = ["arroz", "alga", "palta"]

# Ejemplo: insumos[0] da "arroz"
# Tu turno: obtén "palta" desde la lista.
reto1 = insumos[2]

revisar(1, reto1, "palta")


# --- Reto 2: diccionario ---------------------------------------
# Datos de UNA cosa. Se piden por su nombre (la clave).
arroz = {"cantidad": 3, "minimo": 5}

# Ejemplo: arroz["minimo"] da 5
# Tu turno: obtén la cantidad que queda de arroz.
reto2 = arroz["cantidad"]

revisar(2, reto2, 3)


# --- Reto 3: comparar ------------------------------------------
# Una comparación responde True (sí) o False (no).

# Ejemplo: 10 > 4 da True
# Tu turno: escribe la comparación "¿la cantidad de arroz es menor que su mínimo?"
# Usa arroz["..."] a ambos lados.
reto3 = arroz["cantidad"] < arroz["minimo"]

revisar(3, reto3, True)


# --- Reto 4: if ------------------------------------------------
# Hace algo solo si la comparación da True. La sangría marca qué va dentro.
salmon = {"cantidad": 4, "minimo": 4}
reto4 = False

# Tu turno: cambia los dos None.
# Si al salmón le falta (cantidad menor que el mínimo), reto4 = "pedir".
# Si no, reto4 = "ok".
#
# Quita el # de estas cuatro líneas y completa la condición:
if salmon["cantidad"] < salmon["minimo"]:
 reto4 = "pedir"
else:
     reto4 = "ok"

revisar(4, reto4, "ok")


# --- Reto 5: for -----------------------------------------------
# Repite lo de dentro una vez por cada elemento de la lista.
cajas = [2, 5, 3]
total = 0

# Tu turno: quita el # y reemplaza None para sumar todas las cajas.
for c in cajas:
     total = total + c
     print (total)


revisar(5, total or None, 10)
