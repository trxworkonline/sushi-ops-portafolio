# Repaso del bloque 0: return, comparaciones y listas
# Hecho con IA (Claude). Datos inventados.
#
# Cómo se usa: completa cada reto, guarda con Ctrl+S y ejecuta:
#     python practica/repaso_bloque_0.py 1     (solo el reto 1)
#     python practica/repaso_bloque_0.py       (todos)
# Haz un reto a la vez.

import sys

ELEGIDO = sys.argv[1] if len(sys.argv) > 1 else None


def revisar(numero, respuesta, esperado):
    if ELEGIDO and ELEGIDO != str(numero):
        return
    if respuesta is None:
        print(f"Reto {numero}: pendiente (return entrega el valor; print solo lo muestra)")
    elif respuesta == esperado:
        print(f"Reto {numero}: CORRECTO")
    else:
        print(f"Reto {numero}: revisa. Tu respuesta dio {respuesta!r}")


# --- Reto 1: return --------------------------------------------
# print MUESTRA un valor en pantalla y no lo guarda.
# return ENTREGA el valor a quien llamó la función, para usarlo después.
#
# Ejemplo:
def triple(n):
    return n * 3
# Con esto se puede hacer:  resultado = triple(2)   y resultado vale 6.
#
# Tu turno: haz que doble ENTREGUE el doble de n (con return, no con print).
def doble(n):
    i= n * 2
    return i
print(doble(4))


revisar(1, doble(4), 8)


# --- Reto 2: leer < --------------------------------------------
# "a < b" se lee: "a es menor que b".
# "a >= b" se lee: "a es mayor o igual que b".
cantidad = 6
minimo = 5

# Tu turno: escribe True o False en cada una, sin ejecutar nada antes.
a = False # cantidad < minimo
b = True  # cantidad >= minimo
c = True  # cantidad == 6

revisar(2, [a, b, c], [cantidad < minimo, cantidad >= minimo, cantidad == 6])


# --- Reto 3: return dentro de un for ---------------------------
# return termina la función en el momento en que se ejecuta.
# Esta función debería devolver TODOS los insumos bajo su mínimo,
# pero no lo hace. Tu turno: arréglala (cambia solo lo necesario).
arroz = {"nombre": "arroz", "cantidad": 3, "minimo": 5}
palta = {"nombre": "palta", "cantidad": 1, "minimo": 2}
alga = {"nombre": "alga", "cantidad": 20, "minimo": 10}


def bajos(lista):
    resultado = []
    for i in lista:
        if i["cantidad"] < i["minimo"]:
            resultado.append(i)
    return resultado
print (bajos([arroz,palta,alga]))

revisar(3, bajos([arroz, palta, alga]), [arroz, palta])
