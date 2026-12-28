# Bloque 2: la app base

Del 15-12 al 27-12-2026. Caso ficticio y datos inventados. La página la redactó la IA a partir de mi diario y mis decisiones.

## Qué construí

Una app web (FastAPI, SQLite y pytest) para una cadena de sushi, por versiones con etiqueta de Git:

| Versión | Qué agregó |
|---|---|
| v0.1 | Inicio de sesión y roles |
| v0.2 | Subida del Excel de ventas y un panel para cada rol |
| v0.3 | Cuánto insumo se suele gastar según el tipo de día |
| v1.0 | Conteo, recepciones y el aviso "¿me alcanza?" |

## Qué decidí y por qué

- Las ventas entran subiendo el Excel que ya genera el sistema de ventas. El plan decía registrarlas a mano, y nadie va a escribir plato por plato al cerrar.
- Cada rol tiene su panel y ve solo lo suyo.
- Cada área (cocina, barra y salón) cuenta y anota lo que recibe. El plan no dejaba que un trabajador anotara conteos.
- Solo el supervisor marca feriados y promociones. El plan también se lo permitía al encargado.
- El promedio usa los últimos 6 días iguales y los 3 más recientes cuentan doble, para que un cambio de ritmo se note pronto.
- El aviso avisa "falta" bajo el 80 % del promedio y "no hagas más" sobre el 120 %.
- Conteo y recepción van en pantallas separadas, porque juntos se prestaban para un mal clic.

El detalle está en las decisiones de [v0.2](../relevamiento/decisiones-v0.2.md), [v0.3](../relevamiento/decisiones-v0.3.md) y [v1.0](../relevamiento/decisiones-v1.0.md).

## Cómo lo probé

- Pruebas de caja negra escritas antes del código, con particiones y valores límite. Al cerrar pasan 534 y 8 se omiten.
- A mano en el navegador: los cuatro usuarios del login, los paneles, el conteo y la recepción.
- Auditoría de seguridad con `cyber-neo`. La última no encontró fallos críticos ni altos. Quedan 3 bajos abiertos.

## Diferencias con el plan

| El plan decía | Cómo quedó |
|---|---|
| El mismo día subido dos veces responde 409 | No hay 409. Las ventas que ya estaban (misma sucursal, boleta y SKU) se omiten y la respuesta las cuenta como "repetidas" |
| Un Excel con fecha futura responde 422 | No hay un control de fecha futura. Sí se rechazan las ventas de más de 90 días |

En las decisiones de v0.2 anoté además que se pudiera borrar una carga y dejar un mensaje anclado para cocina. Ninguna de las dos está construida.

La semana 7 del plan (plan de pruebas, matriz, vista móvil e issues) pasó al bloque 3.

## Qué falló

- El servidor quedó colgado con el código viejo y la página no cargaba.
- Creí que la interfaz estaba rota y era que había abierto el `.html` suelto, sin servidor.
- Los primeros casos de prueba salieron del plan antiguo (registrar a mano) y no de lo que yo quería.
- Una fecha escrita en otro formato permitía marcar como cerrado un día con ventas. Ya está arreglado y tiene prueba.
- Al unir el trabajo de los agentes faltaban enlaces entre pantallas y los feriados no quedaban en el historial.

## Qué aprendí

- Mi PC hace de servidor y el navegador de cliente.
- Autenticación es saber quién eres y autorización es qué puedes hacer.
- El 403 lo pone el servidor, así que protege aunque en la pantalla no haya ningún botón.
- Con un ejemplo se decide mejor: no entendí que 3 semanas contaban doble hasta ver una tabla con 6 lunes.
- Un archivo real cambia el plan. El Excel trae 36 columnas y una fila por producto, no lo que yo imaginaba.
- Probar a mano encuentra cosas que las pruebas automáticas no miran.

Los términos están en el [glosario](../../glosario.md).

## Cómo usé la IA

Desde la mitad de la v0.1 la IA escribe el código y yo decido, reviso, ejecuto y explico. En la v1.0 usé un chat solo para decidir y un agente por tarea. Las prácticas que probé, cuáles funcionaron y el consumo de tokens están en la [guía del bloque 2](../../README.md#guía-del-bloque-2).
