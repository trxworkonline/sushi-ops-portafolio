# Estructura del Excel "Detalle de ventas" de Bsale

Cómo luce el archivo que exporta Bsale, para copiar su estructura en la base de `sushi-ops`. Me basé en la hoja de Excel de un negocio. Ese archivo no está en el repositorio y este documento no copia ningún dato suyo: solo describe columnas y formato.

## Forma general

- Un libro con una hoja (`Sheet1`). La primera fila son los encabezados y hay 36 columnas.
- **Una fila por producto vendido en cada boleta.** Una boleta con tres productos ocupa tres filas con el mismo número de documento.
- La última fila es un total: la palabra `Total` en la columna `Precio Bruto Unitario` y las sumas al lado. No es una venta y hay que ignorarla.
- Las fechas vienen como texto (`20/12/2026` y `20/12/2026 10:27:36`), no como fecha de Excel. Los números (cantidad y precios) sí vienen como número.

## Columnas

| Columna | Qué trae | Para `sushi-ops` |
|---|---|---|
| Tipo Movimiento | `venta` en todas las filas del ejemplo | Aceptar solo `venta`; ver "Lo que no sabemos" |
| Tipo de Documento | Boleta electrónica | Se guarda para identificar la boleta |
| Numero del documento | Número de la boleta, repetido en cada fila de esa boleta | Clave para no cargar dos veces la misma venta |
| Fecha de Emisión | Fecha en texto | No se usa; se usa la fecha y hora de venta |
| Tracking number | Código largo por boleta | No se guarda |
| Fecha y Hora Venta | Fecha y hora en texto | Define la jornada (corte a las 05:00) |
| Sucursal | Nombre de la sucursal | Une la fila con una sucursal de `sushi-ops` |
| Vendedor | Nombre de la persona que vendió | No se guarda: es un dato personal y no hace falta |
| Nombre Cliente, Cliente RUT, Email Cliente, Cliente Dirección, Comuna, Ciudad, Teléfono | En el ejemplo: `Sin cliente` y el resto vacío | No se guardan. Un archivo real puede traer datos de clientes |
| Lista de Precio | Lista usada (base, liquidación, socios, apps de delivery) | Opcional; sirve para separar ventas de delivery |
| Tipo de entrega, Moneda | `Entrega inmediata` y `CLP` | No se usan |
| Tipo de producto / Servicio | Categoría del producto | Equivale a la categoría de la carta |
| SKU | Código del producto | Llave para cruzar con el plato |
| Producto / Servicio | Nombre del producto | Nombre del plato |
| Variante | Sabor, tamaño u otra variante, a veces vacía | Va junto al nombre |
| Otros Atributos, Marca | Casi siempre vacías o de marca | No se usan |
| Detalle de Productos/Servicios Pack/Promo | En un pack, la lista de lo que contiene separada por comas | Un combo viene como una sola fila; ver abajo |
| Precio de Lista, Precio Neto Unitario, Precio Bruto Unitario | Precio de lista, sin IVA y con IVA | Se guarda el bruto unitario, que es lo que paga el cliente |
| Cantidad | Número entero | Cantidad vendida |
| Venta Total Neta, Total Impuestos, Venta Total Bruta | Totales de la línea | Sirven para revisar que cuadre |
| Nombre de dcto, Descuento Neto, Descuento Bruto, % Descuento | Descuentos aplicados | No se usan en v0.2 |

## Cosas que esta estructura cambia

1. **La cantidad viene en su propia columna.** No hay una línea de texto como `2 5 gyosas de pollo`: el producto está en una columna y el número en otra. El sistema lee columnas, no interpreta texto.
2. **El plato se identifica por SKU, no solo por nombre.** El nombre viene partido en Producto y Variante. Con el SKU el cruce con el catálogo es exacto y los nombres con faltas dejan de ser un problema. Cada plato del catálogo necesita su SKU de Bsale.
3. **Un pack es una sola fila.** Su nombre es el del pack y su precio va en esa fila. La lista de lo que contiene viene en otra columna. Igual que los combos del catálogo, se descuenta con la receta del combo, no con la lista.
4. **Un archivo puede traer varias sucursales.** El sistema debe separar las filas por la columna Sucursal. Una de ellas puede no corresponder a quien sube el archivo.
5. **La hora viene con la venta.** La jornada se calcula con la fecha y hora de venta, no con la fecha de emisión.
6. **Hay que ignorar la fila de total** y las filas que no sean `venta`.
7. **Cargar dos veces el mismo archivo no debe duplicar ventas.** La combinación número de documento más SKU identifica una línea.

## Lo que no sabemos

- Cómo se ve una devolución o una nota de crédito. En el ejemplo todas las filas son `venta`. Hasta tener un ejemplo, las filas de otro tipo se rechazan y se avisa.
- Cómo se ven los pagos mixtos o las anulaciones.
- Los pasos exactos de la exportación en Bsale (menú, reporte y filtros). Se anotan aquí cuando se tengan.
