# Alcance de la primera versión

Redactado con IA (Claude) a partir de mis respuestas (12-12-2026). Las cifras son estimaciones de memoria, no mediciones.

## Problema que resuelve

En la cocina no hay números: se dice "hoy se movió mucho, poco o más o menos". Se prepara a ojo, se llega corto el fin de semana y en verano se bota producto. Quien llega a calcular promedios en Excel lo abandona, y se queda con un número de hace meses.

La app calcula con las ventas de cada día cuánto insumo se gastó, mantiene el promedio al día y avisa si no va a alcanzar. La persona sigue decidiendo cuánto preparar.

## Priorización

Impacto y esfuerzo de 1 (poco) a 3 (mucho).

| Problema | Impacto | Esfuerzo | Primera versión |
|---|---|---|---|
| Feriados y promociones dejan sin insumos | 3 | 1 | Sí |
| Se prepara al ojo | 3 | 2 | Sí |
| Personal de fin de semana a ojo | 3 | 2 | No |
| El inventario no considera el rendimiento | 3 | 3 | No |
| La palta llega mala fuera de temporada | 2 | 1 | No |
| Faltas que obligan a mover gente | 2 | 1 | No |
| Lo recibido entra al inventario al otro día | 1 | 2 | Solo lo que necesita el caso 3 |
| Temperaturas llenadas de memoria | 2 | 3 | No |

Dependencia: para avisar que no va a alcanzar (feriados) hace falta saber cuánto se gasta (preparación) y cuánto hay de verdad (recepción y conteo).

## Casos de uso

### 1. Registrar las ventas del día
- **Quién:** jefe de cocina o encargado.
- **Cuándo:** al cierre, nunca en pleno servicio.
- **Pasos:** sube o escribe el resumen de ventas del sistema (presencial y apps): cuántos platos de cada tipo.
- **Resultado:** las ventas del día quedan guardadas.
- **Si falla:** si falta un día, la app lo muestra como día sin datos, no como día sin ventas.

### 2. Ver cuánto insumo se gastó
- **Quién:** jefe de cocina o encargado.
- **Cuándo:** después de registrar las ventas.
- **Pasos:** la app multiplica cada plato vendido por lo que lleva y suma por insumo. Compara con días y meses anteriores.
- **Resultado:** gasto aproximado por insumo, unidades y platos que subieron o bajaron, y promedio de día normal y día fuerte.
- **Si falla:** un plato sin cantidades cargadas se avisa; no se cuenta como cero.

### 3. Saber si va a alcanzar
- **Quién:** jefe de cocina.
- **Cuándo:** antes de pedir o de preparar, y días antes de un feriado o promoción.
- **Pasos:** anota el stock contado y lo recibido, marca si viene un feriado o promoción. La app compara con el promedio del tipo de día hasta la próxima entrega.
- **Resultado:** cuánto preparar como referencia, y aviso de los insumos que pueden faltar.
- **Si falla:** con pocos datos, la app dice que la sugerencia todavía no es confiable.

## Métricas de éxito

Meta a 3 meses de uso. Cadena A.

| Métrica | Unidad | Hoy (estimado) | Meta |
|---|---|---|---|
| Quiebres de stock de viernes a domingo | Insumos que se acaban en servicio, por fin de semana | Cerca de 6 (2 por día) | 2 |
| Camarón botado en verano | Kilos cada 2 semanas | 6 a 10 | 2 a 3 |

## Queda fuera

- Turnos y personal.
- Calidad y temporada de la palta.
- Rendimiento al descongelar.
- Registro de temperaturas.
- Conexión automática con la caja o las apps de reparto.
- Pedidos automáticos a proveedores.

## Restricciones y supuestos

- Nadie registra nada en pleno servicio (entrevista simulada: ya probaron una tablet y se abandonó).
- Platos y cantidades por plato son **inventados**; no hay recetas reales.
- Supuesto: todas las ventas se pueden obtener de un solo sistema, con detalle por plato.
- Supuesto: en menos de 3 meses hay datos suficientes para que los promedios sirvan.

## Por decidir

- Quién carga el stock contado y lo recibido, y en qué momento.
- De cuánto es el margen de seguridad sobre el promedio, y quién lo fija.
