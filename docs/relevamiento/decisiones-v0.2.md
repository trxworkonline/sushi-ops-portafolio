# Decisiones de la versión v0.2 (ventas)

Dictadas por mí el 17-12-2026 y ordenadas con IA (Claude). Corrigen el plan donde dice "registrar ventas a mano".

## Cómo entran las ventas

- Al final de la noche se descarga de Bsale el Excel con el detalle de las ventas del día.
- El Encargado lo **sube** a la app. La app lee la fecha del archivo, extrae los datos, los ordena y los guarda.
- No se escribe cantidad por cantidad. No es una caja registradora ni un sistema para confirmar pedidos.
- Con los días acumulados la app saca promedios de venta y de consumo de insumos.
- Por unidad: aunque el pedido venga como "10 + 10", se guarda 20.
- **La app no acepta un archivo cuya fecha no sea la actual.**
- Una carga se puede borrar hasta 24 h después de subida. Pasadas las 24 h, **solo el Supervisor** puede borrarla.

## Cada rol tiene su propio panel

No es una pantalla única con botones bloqueados. Cada rol entra a **su** panel (iconos en una barra vertical a la derecha, para Supervisor y Encargado) y no ve el de los otros.

### Supervisor (todas las sucursales)
- Sucursales y sus ventas diarias.
- Consumo de insumos por ventas.
- Promedio de insumos que necesita cada día.
- Total de insumos del mes, con filtro por período de **hasta 3 meses**.
- Registro de ventas subidas por día: la app le muestra qué sucursal **no subió** su archivo, para que avise.
- Puede borrar cargas.
- Puede dejar un mensaje anclado para el Jefe de cocina.

### Encargado (solo su sucursal)
- Insumos promedio por día y para feriados y otros días especiales.
- Registro de archivos cargados del mes, y de meses anteriores.
- Panel para cargar las ventas del día.
- Puede dejar un mensaje anclado para el Jefe de cocina.

### Jefe de cocina y cocineros
- Solo ven los insumos necesarios para días normales y feriados.
- En la parte principal ven el mensaje anclado del Supervisor o del Encargado. Ejemplo: "Jefe de cocina libre, revisen que todos los insumos del día cumplan con el promedio, no deberían estar en el mínimo".
- No ven ventas, ni cargas, ni nada del Supervisor.

## Reglas acordadas el 17-12 (segunda parte)

- **Jornada:** cada sucursal tiene su hora de apertura y de cierre. La fecha de una venta es la de la jornada, no la del reloj. Hora de corte propuesta: 05:00.
- **Correcciones:** solo el Supervisor puede borrar o corregir una carga, y puede subir o corregir cualquier día pasado. El Encargado sube únicamente la del día. Si el archivo parece modificado o no tiene el formato esperado, la app lo rechaza.
- **Registro de quién hizo qué:** quién subió, quién borró y cuándo.
- **Roles:** Trabajador (incluye al jefe de cocina y a los cocineros), Encargado y Supervisor. Los mensajes anclados le llegan a todos los Trabajadores.
- **Tipos de día:** suave, normal y fuerte. El feriado y la promoción fuerte entran en "fuerte".
- **Mínimo, promedio y máximo por insumo:**
  - El promedio lo calcula la app; es lo justo para el día.
  - El mínimo es el margen de seguridad; no se debería quedar siempre ahí.
  - El máximo es el tope para no preparar de más y que se eche a perder.
- **Prioridad de insumos:** primero lo que no se resuelve en el momento. Ejemplo: sin arroz se atiende primero el arroz, porque su proceso es largo; el camarón se apana en el momento si ya está descongelado.
- **Datos de contexto para la IA:** un catálogo inventado ordenado (platos, insumos, recetas) y un documento que explica cómo se lee cada tabla, cada fila y cada plato.

## Qué se guarda

- Ventas por plato y cantidad (como dice el plan).
- Precio de venta, y precio por insumo (ahí se verá el ahorro). El costo por insumo entra probablemente en v0.3.

## Pruebas (casos de v0.2)

La teoría de caja negra se aplica a las **filas del archivo**:

- Cantidad válida: entero desde 1, sin tope hacia arriba (58 rolls al final del día es normal).
- Cantidad inválida: 0, negativa, decimal o texto.
- Archivo vacío, archivo que no es Excel, columna faltante.
- Fecha del archivo distinta de la actual.
- Mismo día subido dos veces.
- Sin sesión: 401. El cocinero no tiene pantalla de subida, así que el 403 es solo la red de seguridad del servidor.

## Pendiente

- Columnas reales del Excel de Bsale (usar un archivo inventado que se le parezca; nunca datos reales).
- Qué hacer con un plato del Excel que no existe en el sistema.
- Antes de publicar el repo: revisar la subida de archivos con `cyber-neo`.

## Decisiones del 21-12

- **Formato de la lista (corregido tras ver un Excel real):** el ejemplo escrito como `2 5 gyosas de pollo` era una aproximación. El Excel de Bsale trae una fila por producto con la cantidad en su propia columna, el SKU y el precio. Ver [estructura-excel-bsale.md](../datos/estructura-excel-bsale.md).
- **Líneas repetidas:** si el mismo plato aparece en dos líneas, se suman.
- **Plato no reconocido (opción A):** el sistema guarda las líneas que reconoce, marca el día como incompleto y muestra al Encargado qué líneas no reconoció. Esto pasa solo cuando se vende un plato que nadie cargó al catálogo.
- **Lectura exacta:** el sistema lee las columnas tal como las entrega Bsale y cruza cada fila con el catálogo por SKU. Cada plato del catálogo necesita el SKU que usa Bsale.
- **SKU por variante:** cada variante de un plato es un plato distinto con su propio SKU y su propia receta (por ejemplo, bacon cheese de carne y de pollo, gyozas de pollo, de camarón y de cerdo, combinación A, B y C de 30 piezas, mojito de maracuyá y de mango). En el catálogo inventado el SKU es el id del plato (P01 a P100).
- **Columnas:** el Excel de Bsale trae 36 columnas y no se puede cambiar. El sistema lee por nombre de columna solo las que necesita (documento, fecha y hora, sucursal, SKU, cantidad, precio bruto y tipo de movimiento) e ignora las demás. Si falta alguna de esas, rechaza el archivo. Quien revisa la carga (Encargado o Supervisor) ve una tabla corta con esas columnas, no el Excel completo.
- **Precio 0 se rechaza:** una fila con precio bruto 0 no entra y se avisa en qué fila está. Si algún día el restaurante regala platos, se revisa esta regla, porque lo regalado igual gasta insumos.
- **Validación hecha:** `app/ventas.py` se probó con la hoja de Excel de un negocio, que no se publica, y pasa las pruebas de `tests/unit/test_subida_ventas.py`. Bsale declara mal el tamaño de la hoja y hay que reiniciarlo al leer, si no solo se lee la primera columna.
- **Base de datos de ventas:** tablas `carga`, `venta`, `carga_aviso` y `consumo_diario`. La sucursal es obligatoria en cada venta y la clave anti-duplicado es sucursal + documento + SKU (antes era solo documento + SKU: la misma boleta en dos sucursales se habría pisado).
- **Retención de 90 días:** el detalle de `venta` se borra pasados 90 días; `consumo_diario` se queda para siempre. Se eligió con una base gratuita en mente. Con una base de pago se podría conservar más. Una venta de hace más de 90 días no se carga.
- **La subida no puede colapsar el sistema:** tope de 5 MB por archivo, 50 MB al descomprimirlo (un xlsx es un zip y un zip chico puede ser enorme por dentro) y 20.000 filas. Las ventas se guardan en lotes de 500, todo dentro de una sola transacción: si algo falla, no queda una carga a medias. Esto cubre uno de los medios de la revisión de seguridad.
- **Quién guarda qué:** el Encargado solo guarda filas de su sucursal; el Supervisor, de todas. Las filas de otra sucursal se avisan y no se guardan.

## Ideas para después (21-12)

- **Estado de cada aviso de insumo (v1.0):** cuando un insumo quede bajo lo que debería haber, aparece en rojo. El jefe de cocina o el cocinero lo marca como hecho cuando ya repuso la cantidad. Queda registrado quién lo marcó y cuándo. Lo ven el Encargado de la sucursal y el Supervisor (todas las sucursales). Va en v1.0 porque necesita saber cuánto hay y cuánto debería haber, y eso llega con v0.3 y v1.0. Cambia lo escrito antes ("no es un sistema de confirmación"): ese límite vale para v0.2.
- **Panel del jefe de cocina:** un tablero por prioridad. Los insumos de prioridad 1 que estén bajos ocupan cuadros grandes y en rojo, con "tiene tanto, debería tener tanto". Los de prioridad 2 van en cuadros más chicos con lo mismo. Los de prioridad 3 van en un desplegable con un número en rojo que dice cuántos hay que revisar.
- **Conexión entre sistemas por POST (tarjeta aparte, después del despliegue):** cuando un insumo pase a rojo, el sistema envía un POST a otro servicio (por ejemplo n8n), este lo recibe, lo lee, actualiza el estado y responde con otro POST. Después, en el otro sentido: recibir las ventas por POST desde Bsale en vez de subir el Excel. Todo POST de otro sistema se autentica con una llave o firma, se procesa sin duplicar si llega dos veces y se revisa con `cyber-neo` antes de abrirlo a internet. Para recibirlos hace falta una dirección pública, así que depende del despliegue.
- **Conteo de apertura (v1.0):** el jefe de cocina anota al abrir cuánto hay de cada insumo de prioridad 1 y 2 (en cocina 10 y 43; cada área tiene los suyos). Los de prioridad 3 no se cuentan a diario. Lo que "tiene" el sistema es ese conteo menos lo vendido en el día. Se llena desde el celular, porque puede que la cocina no tenga computador: pantalla vertical, un número por insumo, botones grandes, y se puede guardar a medias y seguir después.
- **Prioridad 1 = mise en place (21-12):** la prioridad 1 es lo que se deja procesado y listo antes de abrir, y es lo único que se cuenta con más cuidado. No entran los crudos ni los congelados. En el catálogo: salmón, atún, atún rojo, lomo de res, ostión y pescado blanco "procesado", pulpo cocido, queso crema y palta. El arroz crudo pasa a prioridad 2 y el alga nori a prioridad 3 (siempre hay mucha, y se contaría por paquetes).
- **Palta en dos insumos:** la palta no se procesa, se pesa tal cual. Se separa en "palta en láminas" (la que envuelve el roll por fuera) y "palta para relleno" (la de dentro) para controlar cada uso. Catálogo en versión 7: 102 insumos y 534 líneas de receta.

## Cocina, Barra y Salón (21-12)

- **Tres áreas, cada una con su prioridad:** cocina, barra y salón. Cada área tiene su propia prioridad 1, 2 y 3, y ve solo sus insumos. En el catálogo cada insumo trae su área (`cocina`, `barra`, `ambas` o `salon`); `ambas` es cocina y barra, y hoy son el huevo, el limón y el mango. El consumo de un insumo compartido es el total del día: el sistema no sabe cuánto fue para tragos y cuánto para comida.
- **Roles nuevos, Barra y Salón (mesoneros):** cada uno pertenece a una sucursal, ve solo su área y no sube ventas. El Trabajador (cocina) solo ve la comida. El Encargado y el Supervisor ven las tres áreas y cambian con una pestaña. Pedir un área que no te toca da 403; un área que no existe, 400.
- **El jengibre son tres insumos:** encurtido de cocina (I15, el de los sashimis), fresco de barra (I98) y encurtido de mesa (I99). Joan lo pidió así porque cada área lo usa y lo cuenta por separado. El de barra todavía no tiene un trago con receta, y falta ver con qué platos de cocina se usa el fresco.
- **Soya, teriyaki y wasabi de mesa (I100 a I102):** son insumos aparte de los de cocina, porque son otras botellas y otro conteo. Los insumos del salón no llevan receta (lo que hay en la mesa no sale de una venta), así que su consumo del día aparece en 0. Su valor llega en v1.0, con el conteo y el aviso en rojo. Supuesto mío: tratar la soya, el teriyaki y el wasabi igual que el jengibre; si Joan los quiere compartidos con cocina, se cambia.
- **Prioridad 1 por área:** cocina 10 (la mise en place), barra 4 (jarabe de goma, menta y pulpas de maracuyá y frambuesa, que se dejan listas antes de abrir) y salón 2 (soya y teriyaki de mesa, lo que primero se acaba). Son propuestas mías, Joan las corrige.
- **Quién avisa (para v1.0):** la soya y el teriyaki casi siempre los ven primero los mesoneros, que avisan a cocina, y cocina los prepara. Con el rol Salón ya existe quién avisa; falta el aviso mismo.
- **Los grupos de prioridad vacíos no se muestran** en el panel.

## Unidades del catálogo (21-12)

- **Camarón apanado por peso:** las bolsas no traen un número exacto de camarones, así que el insumo pasa de unidades a gramos. Supuesto mío: 20 g por camarón apanado, que da 200 g la porción de 10 y 60 g en los rolls de 3 camarones. Joan lo corrige si el peso real es otro. El camarón cocido también se pesa (Joan, 21-12), con otro supuesto mío: 10 g por camarón, que da 40 g en el ceviche mixto y el arroz al wok, y 30 g en los rolls y combos con 3.
- **Alga nori en paquetes:** se gasta en hojas (la receta no cambia) pero se cuenta y se muestra en paquetes de 50 hojas. El catálogo tiene una columna `Paq.` con las unidades por paquete.

## Días sin abrir y aviso de ayer (21-12)

- **El aviso debe salir solo:** al abrir "Mi local" o "Todas las sucursales", el día por defecto es ayer si ayer no tiene ventas, aunque haya días más viejos con datos. Antes se abría en el último día con datos y el aviso quedaba escondido.
- **Cuando el local no abrió:** "Falta subir las ventas de ayer" no se arregla subiendo nada, así que el supervisor marca ese día de esa sucursal como cerrado. Hay dos motivos: *Feriado no laborable* y *Cierre por fuerza mayor*. El aviso se va, el Encargado ve "Local cerrado" con el motivo y quién lo marcó, y el supervisor puede quitar el cierre. Solo el supervisor lo marca.
- **Si el día ya tiene ventas** no se puede marcar como cerrado (error 409), y si llegan ventas a un día cerrado, manda lo vendido.
- **Límite de esta versión:** el cierre se marca desde el día que se está viendo en "Todas las sucursales". Para marcar un día más viejo hay que elegirlo en el selector, que lista los días con ventas, ayer y el día pedido.
- **Platos que no están en el catálogo:** hoy el sistema los avisa y marca la carga como incompleta. La solución que Joan quiere es una pantalla para que el supervisor suba un plato nuevo al sistema cuando tenga toda la información para llenarlo (nombre, SKU, categoría, precio y receta). Va como tarjeta aparte, después de esta; no está hecha. Con ella, "incompleta" se resuelve agregando el plato y volviendo a cargar el Excel.
