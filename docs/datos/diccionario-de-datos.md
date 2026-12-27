# Diccionario de datos

Guía para leer los datos de `sushi-ops`, pensada para una persona o para un agente de IA que necesita entender qué significa cada dato antes de usarlo. Todo es inventado: la cadena, los platos, las recetas y los precios.

Fuente de los datos: [`catalogo-inventado.md`](catalogo-inventado.md). Una fila del catálogo es una fila de una tabla; los ids (`I01`, `P35`) son la llave que une las tablas.

## Cómo se relacionan

```
insumo (I01…I102)  <── receta ──>  plato (P01…P100)
                                     │
                                     └── venta (una fila del Excel de Bsale: fecha, plato, cantidad, precio)
```

Un plato se hace con varios insumos. Un insumo está en muchos platos (el arroz está en 49 y la palta en 41). Por eso el consumo de un día se calcula así:

`consumo del insumo = suma, sobre los platos vendidos, de (cantidad vendida × cantidad del insumo en la receta)`

## Tabla `insumo`

| Columna | Tipo | Qué significa | Valores posibles |
|---|---|---|---|
| `id` | texto | Identificador. Empieza con `I`. | `I01` a `I102` |
| `nombre` | texto | Nombre en la cocina. | Los preparados (salsas, pastas) cuentan como un insumo más. |
| `unidad` | texto | En qué se mide el insumo en **todas** las recetas. | `g` gramos, `ml` mililitros, `un` unidades |
| `prioridad` | entero | Qué tan rápido se resuelve una falta. | `1` no se resuelve en el momento: lo que se deja procesado y listo antes de abrir (salmón procesado, queso crema), no los crudos ni los congelados; `2` se resuelve con un pedido corto o en unas horas; `3` se resuelve en el momento (camarón apanado, cebollín) |
| `vida_util_dias` | entero | Días que dura el insumo guardado. | De 2 (pescado blanco) a 365 |
| `por_paquete` | entero o vacío | Si el insumo se cuenta por paquete, cuántas unidades trae uno. La receta sigue en la unidad del insumo y el panel muestra paquetes. | `50` (alga nori: 50 hojas) |
| `area` | texto | Dónde se usa: `cocina`, `barra`, `ambas` (cocina y barra) o `salon` (la mesa). Viene del catálogo, y el sistema rechaza el catálogo si un insumo de cocina lo usa un trago, uno de barra lo usa la comida o uno de salón lleva receta. | `barra` (pisco), `ambas` (limón), `salon` (soya de mesa) |

Para qué sirve cada columna: `unidad` evita sumar gramos con unidades; `prioridad` ordena qué falta es grave; `vida_util_dias` pone el tope del máximo (no comprar para más días de los que dura).

## Tabla `plato`

| Columna | Tipo | Qué significa | Valores posibles |
|---|---|---|---|
| `id` | texto | Identificador. Empieza con `P`. | `P01` a `P100` |
| `nombre` | texto | Nombre como sale en la carta y en el Excel de ventas. | Único |
| `sku` | texto | Código del plato en Bsale. Cada variante tiene el suyo. En el catálogo inventado es igual al `id`. | Único |
| `categoria` | texto | Sección de la carta. | Para picar, Sashimi/nigiri/ceviche, Rolls fríos, Rolls calientes, Rolls sin arroz, Hand rolls, Poke/gohan/platos calientes, Combos, Postres, Bebidas, Tragos y vinos |
| `precio` | entero | Precio de carta en pesos chilenos (CLP), sin decimales. | Mayor que 0 |

Un combo es un plato más, con la receta ya sumada de los rolls que lo forman. Bsale lo registra como una sola fila.

## Tabla `receta` (una fila por insumo de cada plato)

| Columna | Tipo | Qué significa |
|---|---|---|
| `plato_id` | texto | A qué plato pertenece (`P35`). |
| `insumo_id` | texto | Qué insumo usa (`I01`). |
| `cantidad` | número | Cuánto del insumo lleva **una unidad vendida** del plato, en la unidad del insumo. Puede ser decimal (`1.5` hojas de nori). |

En el catálogo se escribe en una sola celda: `I01 120 · I02 1 · I04 40` significa arroz 120 g, nori 1 un, palta 40 g. El orden va del arroz o la base, a las proteínas, los vegetales, las salsas y el relleno frito.

## Tabla `venta` (v0.2)

Una fila por producto de cada boleta, leída del Excel que el Encargado descarga de Bsale. Las columnas del archivo están en [`estructura-excel-bsale.md`](estructura-excel-bsale.md). De ahí se guarda solo esto:

| Columna | Origen en el Excel | Qué significa |
|---|---|---|
| `carga_id` | | La subida a la que pertenece (ver `carga`). |
| `documento` | Numero del documento | Número de la boleta. |
| `fecha_hora` | Fecha y Hora Venta | Momento de la venta. |
| `jornada` | Calculada | Día de venta con corte a las 05:00. Una venta a las 02:30 del 21 cuenta para el 20. |
| `sucursal_id` | Sucursal | Sucursal de la venta, cruzada por nombre. |
| `sku` | SKU | Código del plato en Bsale. Se cruza con `plato.sku`. |
| `cantidad` | Cantidad | Unidades vendidas. Entero mayor o igual a 1, sin tope. |
| `precio_bruto_unitario` | Precio Bruto Unitario | Precio con IVA que pagó el cliente, en CLP. Mayor que 0. |

La clave es `sucursal_id` + `documento` + `sku`: la misma boleta en otra sucursal es otra venta, y subir dos veces el mismo archivo no duplica nada. El detalle se conserva 90 días y después se borra. No se guarda el archivo ni el vendedor ni los datos del cliente.

## Tabla `carga`

Cada vez que alguien sube un Excel queda una fila: quién lo subió (`usuario_id`), cuándo (`subida_en`), cuántas líneas entraron (`lineas_guardadas`), cuántas ya estaban (`lineas_repetidas`) y si el día quedó incompleto por platos que no están en el catálogo (`incompleta`).

## Tabla `carga_aviso`

Lo que no entró en una carga, con la fila del Excel cuando se conoce y el motivo: error de formato, plato no reconocido, sucursal que no existe o fila de otra sucursal.

## Tabla `consumo_diario` (resumen permanente)

Insumo gastado por sucursal y jornada: `sucursal_id`, `jornada`, `insumo_id` y `cantidad`. Se calcula con las ventas y las recetas, y se rehace desde `venta` en cada carga, así que repetir una carga no lo altera. No se borra: ocupa como máximo 96 filas por sucursal por día. Es lo que usarán v0.3 y v1.0.

## Tabla `dia_cerrado` (v0.2)

| Columna | Tipo | Qué guarda |
|---|---|---|
| `sucursal_id` y `jornada` | entero y texto | La sucursal y el día (`AAAA-MM-DD`, con el corte de las 05:00) que no abrió. Juntos son la clave. |
| `motivo` | texto | `feriado` (Feriado no laborable) o `fuerza_mayor` (Cierre por fuerza mayor). |
| `usuario_id` y `marcado_en` | entero y texto | El supervisor que lo marcó y cuándo. |

Un día con ventas no se puede marcar como cerrado. Sirve para quitar el aviso "Falta subir las ventas de ayer" cuando el local no abrió.

## Ejemplo resuelto

Se vendieron 3 `P02 Camarones apanados (10 un)`.

1. La receta de P02 es `I08 200 · I13 40`: 200 g de camarón apanado (10 camarones de 20 g) y 40 ml de salsa agridulce.
2. Consumo de `I08 Camarón apanado`: 3 × 200 = **600 g**.
3. Consumo de `I13 Salsa agridulce`: 3 × 40 = **120 ml**.
4. Ingreso: 3 × 12.990 = **38.970 CLP**.

Este caso es la prueba a mano contra la que se compara el cálculo del sistema.

## Reglas de cocina que cambian las cantidades

- Un roll normal de 10 piezas lleva 150 g de arroz. Un roll frito (calientes con panko o tempura) lleva 120 g. Un hand roll lleva 50 g.
- Los rolls sin arroz llevan 1,5 hojas de nori.
- Los combos suman las recetas ya corregidas.

## Qué no hace este modelo

- No tiene recetas dentro de recetas: una salsa preparada es un insumo.
- No considera el rendimiento al descongelar.
- No guarda mínimo ni máximo por insumo todavía. Se definen después de calcular promedios, como días de cobertura.
- No guarda el costo de cada insumo. Entra más adelante, para medir el ahorro.

## Reglas para un agente de IA que lea estos datos

1. Usa siempre los ids para cruzar tablas, no los nombres.
2. No inventes insumos, platos ni cantidades. Si un plato del Excel no está en `plato`, repórtalo como no reconocido y no lo adivines.
3. No sumes cantidades de insumos con distinta `unidad`.
4. Los promedios se calculan por tipo de día (suave, normal, fuerte), no con todos los días mezclados.
5. Todos los datos son ficticios. Nunca los presentes como datos reales de una cadena.
