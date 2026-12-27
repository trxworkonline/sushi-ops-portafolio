# Decisiones de la versión v0.3 (gasto y promedios)

Dictadas por mí el 23-12-2026 y ordenadas con IA (Claude).

## Qué resuelve

Cuánto insumo se gasta en un día según el tipo de día, calculado con las ventas ya subidas. Con esto, en v1.0 el sistema podrá comparar el inventario de la mañana con lo que se necesita.

## Tipos de día

Hay tres: suave, normal y fuerte. Se miden en **unidades vendidas** (rolls, bebidas, entradas, combos), no en pesos.

### Un día que ya pasó

Se compara con el día típico de la misma sucursal (la mediana de unidades por día):

| Tipo | Regla | Si el día típico son 200 unidades |
|---|---|---|
| Suave | Menos del 85 % | Menos de 170 |
| Normal | Desde 85 % y bajo 125 % | 170 a 249 |
| Fuerte | Desde 125 % | 250 o más |

### Hoy o un día que viene

1. Feriado o promoción: fuerte.
2. Viernes, sábado y domingo: fuerte.
3. Lunes a jueves: depende de cómo le ha ido a ese día en esa sucursal. Con menos de 4 datos, normal.

## Cómo se promedia

- Por sucursal y por día de la semana: un lunes se calcula con los lunes anteriores.
- Se usan los **últimos 6**. Los **3 más recientes cuentan doble**. Entra el nuevo y sale el más viejo.
- Salir del promedio no borra nada: el consumo de cada día queda guardado.
- El promedio se calcula cada vez que se pide, así que no hay que reformarlo cada cierto tiempo.

Ejemplo: los lunes venían en 160 unidades y pasan a 220.

| Lunes nuevos | Promedio |
|---|---|
| 0 | 160 |
| 1 | 173 |
| 2 | 187 |
| 3 | 200 |
| 4 | 207 |
| 6 | 220 |

## Qué no entra en el promedio

- Los feriados y promociones no entran en el promedio de su día de semana. Se promedian aparte, en el grupo de días fuertes.
- Un día cerrado o sin ventas cargadas es "sin datos", no un cero.
- Un día con ventas en el que un insumo no se usó sí cuenta como cero para ese insumo.
- Con menos de 4 datos, el promedio se muestra como **todavía no confiable**.

## Supuestos de la IA (por confirmar)

1. Los "últimos 6" son los últimos 6 con datos, aunque entre medio haya un lunes sin ventas.
2. El día típico (la mediana) usa las últimas 6 semanas, sin feriados ni promociones.
3. El grupo de días fuertes son los feriados, las promociones y los días que por unidades salieron fuertes.

## Fuera de esta versión

- Inventario de la mañana y aviso de "te falta" o "te sobra" (v1.0).
- La pantalla para marcar feriados y promociones (v1.0). Falta decidir si los marca el Encargado de su sucursal, como dice el plan, o solo el Supervisor.
- Mínimo y máximo por insumo (v1.0).
- Aviso de "tus lunes llevan 3 semanas subiendo" (idea, sin fecha).
