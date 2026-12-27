type insumo = {nombre: string, cantidad: number, minimo: number};

const insumos: insumo[] = [
    {nombre: "salmon", cantidad: 4, minimo: 4},
    {nombre: "arroz", cantidad: 3, minimo: 5 },
    {nombre: "alga", cantidad: 20, minimo: 10},
];

function listaCargar(lista: insumo[]){
    const newlist: insumo[] = [];
    for (const i of lista){
        if (i.cantidad < i.minimo){
            newlist.push(i)};}
        return newlist
    
  
}

console.log(listaCargar(insumos))