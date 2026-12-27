# Decisiones de la versión v1.0 (aviso "¿me alcanza?")

Dictadas por mí desde el 23-12-2026 y ordenadas con IA (Claude).

## Feriados y promociones

- **Solo el Supervisor** marca un día como feriado o promoción. El Encargado no.
- Un día marcado se prepara como **fuerte** (ver [decisiones de v0.3](decisiones-v0.3.md)).
- Esto cambia el plan del bloque, que también se lo permitía al Encargado en su sucursal.
- Es distinto de marcar un local como cerrado (v0.2): aquí el local abre y vende más.

## Inventario de la mañana

- **Cada área cuenta lo suyo** (Cocina, Barra y Salón), desde el celular.
- El **Encargado** puede completar o corregir el de su sucursal.
- Se cuentan los insumos de prioridad 1 y 2 (decisión del 21-12).
- Esto cambia el plan del bloque, que respondía 403 si el Trabajador anotaba un conteo. Sigue dando 403 si alguien anota en otra área o en otra sucursal.

## Recepciones

- Lo que llega durante el día lo anota la misma gente que cuenta: cada área lo suyo y el Encargado puede corregir. Mismos permisos que el inventario.

## Mínimo y máximo

- Son un porcentaje del promedio del día: **mínimo 80 %** y **máximo 120 %**. Se pueden cambiar.

## El aviso (confirmado el 26-12)

Lo que hay es el conteo de la mañana más lo recibido. Con un promedio de 10 kg:

| Hay | Aviso |
|---|---|
| Menos de 8 kg (bajo el mínimo) | Rojo: falta, con cuánto falta para llegar a 10 |
| De 8 kg a menos de 10 | Amarillo: falta poco, con cuánto |
| De 10 a 12 kg | Alcanza |
| Más de 12 kg (sobre el máximo) | No hagas más: sobra tanto sobre los 10 |

- Un insumo sin conteo se muestra como "sin contar", no como cero.
- Con menos de 4 días del mismo tipo, el aviso se muestra como todavía no confiable.

## Cómo se anota (confirmado el 26-12)

- En la pantalla se escribe en kg y en litros, con coma o punto. La app guarda números enteros en g y ml. Las unidades y las hojas de nori se escriben en enteros.
- En pantalla los kg y litros se muestran con máximo 2 decimales, porque 7,999 kg se lee como 7000 kg. Lo que hay y lo que sobra se cortan hacia abajo; lo que falta se redondea hacia arriba.
- Volver a contar el mismo insumo el mismo día reemplaza el conteo. Las recepciones se suman.
- El conteo y las recepciones son siempre del día de hoy.
- Una recepción de hoy anotada por error se puede borrar. Deja de sumar, pero queda guardada.

## Historial de cambios

- Cada cambio o borrado guarda quién, cuándo, qué había antes y qué quedó. El historial no se edita.
- Lo ven el Encargado (su sucursal) y el Supervisor (todas).

## Insumos del salón

Soya, teriyaki, wasabi de mesa y jengibre no salen de ninguna venta, así que no tienen promedio. Cada sucursal tiene una cantidad esperada puesta a mano que se usa como promedio, con los mismos tramos. Parte con valores inventados. La pueden cambiar el Encargado y el Supervisor.

## Qué ve cada rol

| Pantalla | Área (Cocina, Barra, Salón) | Encargado | Supervisor |
|---|---|---|---|
| Contar y anotar recepciones | solo su área | todas, su sucursal | no |
| Ver el aviso | solo su área | su sucursal | todas |
| Cantidad esperada del salón | no | su sucursal | todas |
| Historial de cambios | no | su sucursal | todas |
| Marcar y quitar feriados y promociones | no | no | sí |
