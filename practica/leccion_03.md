# Lección 3: SDLC, Scrum y Kanban

## Reto 1

**1. ¿Qué fase del SDLC fue el bloque 1?**

Fueron dos fases seguidas. Primero el relevamiento: entender qué le está pasando al negocio, hablar con quienes lo viven y ver dónde podría ayudar un software. Después el alcance: elegir qué problema atacar primero, siempre el que más daño le hace al negocio, y con eso decidir hasta dónde llegan las primeras versiones.

**2. ¿Por qué Kanban me sirve más que Scrum en este proyecto?**

Para mí Scrum es cosa de equipos. Si cinco personas hacen un software con fecha de entrega, tienen que repartirse las partes y avanzar al mismo tiempo, porque nadie puede adelantarse demasiado: al final todo tiene que encajar y funcionar.

Yo trabajo solo y por logros. El proyecto está dividido en bloques, cada bloque tiene tareas y, al cumplir una, paso a la siguiente. Nadie me pone fecha límite. Las fechas me las pongo yo, por presión de cumplir. Kanban me deja ese estilo más libre.

**3. Si "En curso" tiene límite de 2 y ya hay 2, ¿qué hago antes de empezar una tercera?**

Termino una de las dos. No empiezo la tercera hasta que una pase a "Hecho". Así no me lleno de trabajo ni caigo en lo de abarcar mucho y cumplir poco.

## Revisión (IA)

Las tres respuestas están bien. Dos precisiones para cerrar ideas:

- Scrum también lo usan equipos de dos o tres personas. Lo que lo define no es el tamaño sino los periodos fijos (sprints) y las reuniones. Tu razón para Kanban, que no hay un ritmo impuesto, es la buena.
- El límite de 2 es un techo, no una meta. Con 1 tarea en curso también cumples la regla.

## Reto 2
1. Si yo escribo yo escribo una direccion en el navegador, yo soy el cliente porque estoy solicitando una informacion al servidor, que me muestra la pagina o me de acceso a la direccion, lo que viaja entre nosotros es la peticion, yo le hago la peticion/solicitud y el me da el permiso o aceeso de entrar.
(Correciones a la respuesta 1.)
El cliente es tu navegador, que pide por ti. Tú eres quien usa el cliente.
La respuesta no es un "permiso de entrar". Trae el contenido (la página) y un código de estado (200, 404...). Dar o negar permiso es otra cosa, y es justo el tema que sigue.


2. De quien pidio. 404 significa "lo solicitado no existe", es decir el que pide esta pidiendo algo que no existe en el servidor que estoy solicitando.

## Reto 3
1. clave incorrecta es autenticacion da error 401. ejemplo colocaron si clave mal para entrar en la sesion del sistema. Encargado accede a otra sucursal es error 403, ya que el esta solicitando ejecutar una tarea en el servidor sin tener permiso o autorizacion para eso.
2. Porque eso esta exponiendo informacion privada, si sale algo como usuario correcto, la clave es incorrecta, le estas entregando informacion privada al decir que el usuario si es el correcto, la persona solo deberia buscar la clave.   

## Reto 4

Tareas de la etapa 5 (las mismas que en el tablero de GitHub Projects).

Hechas:
1. Teoría: SDLC, Scrum y Kanban; cliente y servidor; autenticación frente a autorización.
2. Tablero Kanban en GitHub Projects con las tareas del bloque.

Por hacer, en este orden (la IA propuso el desglose de la tarea de la app; cada paso necesita el anterior):
3. Que FastAPI arranque: ruta `GET /salud` que responde 200.
4. Base de datos SQLite con `Sucursal` y `Usuario`.
5. Datos de prueba y comando para restaurarlos: 2 sucursales, trabajador, encargado, supervisor y un segundo encargado en la otra sucursal; contraseñas con hash.
6. `POST /api/login` con cookie de sesión.
7. Los dos casos de 401: sin sesión y clave incorrecta, con el mismo mensaje.
8. Roles: ruta de prueba por sucursal que da 403 al encargado de otra sucursal.
9. Verificar a mano que los tres roles inician sesión y que los casos de sesión responden como dice la tabla.
10. Documentar en el `README.md` cómo ejecutar y restaurar datos.
11. Marcar la versión `v0.1`.

## Reto 6

1. Una sucursal tendría su nombre y el enfoque que tiene: hay locales que viven más del delivery y otros de la atención en sala, y conviene marcarlo. También su horario de atención y cuánta gente trabaja ahí (cocineros, jefes de cocina, garzones, gerentes).

2. Con un supervisor general que ve todas las sucursales, lo que sale es un panel donde ve la información de cada una, sobre todo los promedios y los insumos, que es justo lo que va a hacer esta primera versión.

3. En esta primera versión los trabajadores no inician sesión. Bastaría con guardar cuántos son, y ni eso hace falta todavía.

Sobre el cargo: en una cocina nadie hace una sola cosa. Un cocinero pasa de barra a mise en place y el jefe de cocina apoya en todas las áreas, así que listar tareas como roles sería interminable. Las grandes marcas trabajan por zonas, pero eso es de los turnos y queda para una versión posterior.

### Revisión (IA)

- Rol del sistema (permisos) y zona o puesto en cocina son cosas distintas. En la app el rol toma uno de tres valores: Trabajador, Encargado o Supervisor.
- Para el supervisor hace falta que todas las sucursales vivan en la misma base, con la sucursal como un dato más de cada fila. Con una base por sucursal no habría panel general.
- El número de trabajadores no se guarda en la sucursal: se cuenta desde los usuarios.
- La entrega de la etapa dice que los tres roles inician sesión. El Trabajador entra, pero solo puede ver (stock y aviso de su sucursal).

## Reto 7

Cambio de método (16-12-2026): la IA escribe el código y yo decido, reviso, ejecuto y explico. Revisé el modelo de `sucursal` y `usuario` con cuatro preguntas.

1. ¿Se puede iniciar sesión con esas columnas? Sí: el nombre de usuario y la clave dicen quién eres.
2. ¿Se puede aplicar el 403? Sí. Cada usuario trae su sucursal, y si no coincide con la sucursal a la que entra, no pasa. Antes hay que definir qué ve cada rol.
3. ¿El supervisor ve todas? Sí, y mirará de otra manera: un panel de administración con la información de todas las sucursales.
4. ¿Sobra o falta algo? Creo que no falta nada. Después hay que enlazar la autenticación con lo que cada rol puede ver.

Pendiente de decidir: si cada rol tiene su propio panel o si es el mismo con permisos distintos. No hace falta para `v0.1`; se decide al llegar a las pantallas de `v0.2`.
