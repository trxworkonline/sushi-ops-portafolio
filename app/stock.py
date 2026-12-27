insumos = [
    {"nombre": "arroz", "cantidad": 3, "minimo": 5},
    {"nombre": "alga", "cantidad": 20, "minimo": 10},
    {"nombre": "salmón", "cantidad": 4, "minimo": 4},
]

def insumos_bajos(lista):
    bajos = []
    for i in lista:
        if  i["cantidad"] < i["minimo"]:
            bajos.append(i)
    return bajos

print(insumos_bajos(insumos))