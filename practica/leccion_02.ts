// Lección 2: tipos básicos de TypeScript
// Hecha con IA (Claude). Datos inventados.
//
// Cómo se usa: reemplaza el null (o el false) de cada reto, guarda y ejecuta:
//     node practica/leccion_02.ts 1     (solo el reto 1)
//     node practica/leccion_02.ts       (todos)
// Haz un reto a la vez.

export {};

// --- Revisor (no hace falta tocarlo) ---------------------------
declare const process: any;
const ELEGIDO: string | undefined = process.argv[2];

function revisar(numero: number, respuesta: unknown, esperado: unknown): void {
  if (ELEGIDO && ELEGIDO !== String(numero)) return;
  const dada = JSON.stringify(respuesta);
  if (respuesta === null || dada.includes("null") || dada === "[]") {
    console.log(`Reto ${numero}: pendiente`);
  } else if (dada === JSON.stringify(esperado)) {
    console.log(`Reto ${numero}: CORRECTO`);
  } else {
    console.log(`Reto ${numero}: revisa. Tu respuesta dio ${dada}`);
  }
}


// --- Reto 1: number --------------------------------------------
// Después del nombre se escribe : y el tipo. number es un número.

// Ejemplo: const mesas: number = 8;
// Tu turno: guarda que quedan 12 cajas.
const cajas: number = 12;

revisar(1, cajas, 12);


// --- Reto 2: string y boolean ----------------------------------
// string es texto (entre comillas). boolean es true o false.

// Ejemplo: const local: string = "centro";
// Ejemplo: const abierto: boolean = true;
// Tu turno: el producto es "palta" y NO está disponible.
const producto: string = "palta";
const disponible: boolean = false;

revisar(2, [producto, disponible], ["palta", false]);


// --- Reto 3: tipo propio ---------------------------------------
// type describe la forma de un dato: qué claves tiene y de qué tipo.
type Insumo = { nombre: string; cantidad: number; minimo: number };

// Ejemplo: const arroz: Insumo = { nombre: "arroz", cantidad: 3, minimo: 5 };
const arroz: Insumo = { nombre: "arroz", cantidad: 3, minimo: 5 };
// Tu turno: crea el alga: quedan 20 y su mínimo es 10.
const alga: Insumo = {nombre: "alga", cantidad: 20, minimo: 10}

revisar(3, alga, { nombre: "alga", cantidad: 20, minimo: 10 });


// --- Reto 4: función con tipos ---------------------------------
// Se indica el tipo de lo que entra y de lo que sale.
// En TypeScript un dato se pide con punto: arroz.cantidad
const salmon: Insumo = { nombre: "salmón", cantidad: 4, minimo: 4 };

// Tu turno: cambia null por la comparación "¿le falta a este insumo?".
function leFalta(insumo: Insumo): boolean {
  return  insumo.cantidad < insumo.minimo ;
}

revisar(4, [leFalta(arroz), leFalta(salmon)], [true, false]);


// --- Reto 5: for y push ----------------------------------------
// string[] es una lista de textos. push agrega al final.
const lista: Insumo[] = [arroz, alga, salmon];
const nombres: string[] = [];

// Tu turno: quita el // de estas tres líneas y cambia null
// para guardar el NOMBRE de cada insumo.
 for (const insumo of lista) {
   nombres.push(insumo.nombre);
 }

revisar(5, nombres, ["arroz", "alga", "salmón"]);
