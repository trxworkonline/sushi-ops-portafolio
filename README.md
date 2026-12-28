# sushi-ops

En muchas cocinas se prepara "a ojo". Trabajé 4 años en restaurantes de sushi en cadena y de ahí salió este proyecto: una aplicación web que responde, cada mañana, si los insumos alcanzan para el día.

La cadena es ficticia y todos los datos son inventados: sucursales, platos, recetas, ventas, usuarios y claves de prueba. No hay datos de clientes ni de ninguna empresa.

Lo estoy construyendo para aprender a trabajar con IA. Yo decido qué se construye, reviso, ejecuto y pruebo; la IA escribe el código. Si llegaste desde LinkedIn y quieres aprender a hacer algo parecido, al final está la [guía del bloque 2](#guía-del-bloque-2) con lo que funcionó y lo que no.

## Para qué lo hago

Me estoy preparando para trabajar como AI Engineer o Forward Deployed Engineer, que en pocas palabras es llevar la IA a un negocio real: entender cómo trabaja la gente, construir lo que necesita y hacerlo funcionar.

Es un proyecto de aprendizaje, pero tiene un destino. Más adelante quiero implementar este software, junto con mi mejor amigo, en la hamburguesería que él tiene a cargo. Tienen muchos sistemas antiguos que no están acoplados del todo a ellos y les están dando problemas. La idea es la misma, cambiando los datos: platos, recetas, insumos y reglas.

Trabajo con el plan de Claude de unos 20 dólares al mes. Por eso el método de la [guía](#guía-del-bloque-2) cuida tanto los tokens: decidir en un chat, mandar cada tarea a un agente, usar el modelo barato cuando alcanza y dejar las decisiones por escrito. Quiero mostrar que con ese plan, orden y disciplina se puede construir un sistema que funciona sin gastar dólares y dólares.

## Cómo se ve

| Conteo de la mañana | Recepción de mercadería | ¿Me alcanza? |
|---|---|---|
| <img src="docs/img/conteo-celular.png" alt="Pantalla de conteo de la mañana en el celular" width="250"> | <img src="docs/img/recepcion-celular.png" alt="Pantalla de recepción de mercadería en el celular" width="250"> | <img src="docs/img/aviso.png" alt="Aviso con los insumos que faltan" width="250"> |

El historial guarda quién cambió qué, cuándo, y qué había antes:

<img src="docs/img/historial.png" alt="Historial de cambios de una sucursal" width="760">

El diseño todavía es básico. Lo dejé así a propósito para cerrar primero las funciones.

## Cómo ejecutarlo

Usé Python 3.12.10. Desde la carpeta del proyecto, en PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.seed
python -m app.demo
uvicorn app.main:app --reload
```

Después abre `http://127.0.0.1:8000`. Los usuarios y sus claves de prueba están en [app/seed.py](app/seed.py).

`app.seed` borra la base y carga de nuevo el catálogo, las sucursales y los usuarios. `app.demo` genera ventas de días anteriores y anota conteos y recepciones de hoy, para que el aviso muestre sus cuatro niveles. La base (`sushi.db`) se crea en tu equipo y no se sube al repositorio.

Para correr las pruebas: `python -m pytest`.

## Qué hace la v1.0

- Cada persona entra con su usuario y ve lo que le toca según su rol: cocina, barra, salón, encargado o supervisor.
- El encargado sube el Excel de ventas del día (con el formato de Bsale, un sistema de ventas) y la app calcula cuánto insumo se gastó según las recetas. El supervisor ve todas las sucursales.
- Calcula cuánto se suele gastar en un día como el de hoy, con los últimos 6 días iguales. Los 3 más recientes cuentan doble.
- Cada área cuenta sus insumos por la mañana y anota lo que recibe, desde el celular.
- Compara lo que hay con lo que se usa. Rojo si hay menos del 80 %, amarillo si falta poco, "alcanza" hasta el 120 % y, sobre eso, avisa que no hace falta preparar más.
- Un insumo sin contar aparece como "sin contar", no como cero. Con pocos datos, el aviso dice que todavía no es confiable.
- El supervisor marca feriados y promociones, que se preparan como días fuertes.
- Los cambios y borrados quedan en un historial que no se edita.

Tiene 534 pruebas automáticas.

No está en producción y no hay demo en línea por ahora. Antes de usar datos reales faltan el despliegue y algunas mejoras menores que tengo anotadas.

Sobre seguridad: las contraseñas se guardan con hash, el login limita los intentos fallidos y el repositorio no lleva claves ni archivos `.env`. La última revisión, con una skill de auditoría llamada `cyber-neo`, no encontró problemas críticos ni altos. Encontró 2 medios, que ya corregí: un tope al tamaño de las peticiones y cabeceras de seguridad. Si vas a desplegarlo, define `SUSHI_SECRETO` (firma las cookies) y `SUSHI_COOKIE_SEGURA=1` (la cookie viaja solo por HTTPS).

## Mapa del repositorio

Para entender el proyecto

- [diario.md](diario.md): qué hice en cada sesión, qué me trabó y cómo usé la IA.
- [glosario.md](glosario.md): términos que fui aprendiendo.
- [docs/index.md](docs/index.md): índice del portafolio por bloques.
- [docs/bloques/bloque-00.md](docs/bloques/bloque-00.md) y [bloque-01.md](docs/bloques/bloque-01.md): los dos bloques anteriores.

El negocio y las decisiones

- [docs/relevamiento/entrevistas.md](docs/relevamiento/entrevistas.md): entrevistas (las del encargado y el dueño son simuladas).
- [docs/relevamiento/mapa-actual.md](docs/relevamiento/mapa-actual.md): cómo se hace hoy la reposición y los turnos.
- [docs/relevamiento/alcance.md](docs/relevamiento/alcance.md): qué entra en la primera versión y qué queda fuera.
- [decisiones-v0.2.md](docs/relevamiento/decisiones-v0.2.md): cómo entran las ventas y qué ve cada rol.
- [decisiones-v0.3.md](docs/relevamiento/decisiones-v0.3.md): tipos de día y promedios.
- [decisiones-v1.0.md](docs/relevamiento/decisiones-v1.0.md): las reglas del aviso. Si vas a leer un solo archivo de decisiones, que sea este.

Los datos inventados

- [docs/datos/catalogo-inventado.md](docs/datos/catalogo-inventado.md): platos, insumos y recetas.
- [docs/datos/diccionario-de-datos.md](docs/datos/diccionario-de-datos.md): cómo leer cada tabla, escrito para que también lo entienda una IA.
- [docs/datos/estructura-excel-bsale.md](docs/datos/estructura-excel-bsale.md): las columnas del Excel de ventas.
- [docs/datos/ejemplo-ventas-inventado.xlsx](docs/datos/ejemplo-ventas-inventado.xlsx): un Excel de ejemplo.

El código

- [app/main.py](app/main.py): arranque de la aplicación, login y subida del Excel.
- [app/aviso.py](app/aviso.py): la regla de "¿me alcanza?".
- [app/gasto.py](app/gasto.py): tipos de día y promedios.
- [app/ventas.py](app/ventas.py) y [app/cargas.py](app/cargas.py): leer el Excel y guardar las ventas.
- [app/registro.py](app/registro.py): conteo, recepciones, cantidades del salón e historial.
- [app/db.py](app/db.py): las tablas.
- [app/templates/](app/templates/) y [app/static/](app/static/): las pantallas y sus estilos.
- [tests/unit/](tests/unit/): las pruebas. [test_aviso.py](tests/unit/test_aviso.py) es un buen punto de partida.
- [practica/](practica/): ejercicios de Python y TypeScript del comienzo.

## Guía del bloque 2

### De qué trató

Pasar de un documento de alcance a una aplicación que funciona, por versiones:

| Versión | Qué agregó |
|---|---|
| v0.1 | Login y roles |
| v0.2 | Subida del Excel de ventas y un panel para cada rol |
| v0.3 | Cuánto insumo se suele gastar según el tipo de día |
| v1.0 | Conteo, recepciones y el aviso "¿me alcanza?" |

### Qué aprendimos

Lo que sigue lo aprendimos la IA y yo sobre la marcha, a veces a golpes.

- Decidir las reglas con ejemplos es más fácil que decidirlas en abstracto. No entendí que las 3 semanas recientes contaban doble hasta ver una tabla con 6 lunes.
- Un archivo real cambia los planes. Yo imaginaba las ventas como líneas de texto y que el Excel tenía 96 columnas. Trae 36, con una fila por producto. Lo descubrí basándome en la hoja de Excel de un negocio, que no publico.
- Que una función esté bien no basta si la pantalla confunde. Con el conteo y la recepción juntos, yo no entendía la diferencia y era fácil hacer mal clic.
- Probar con las manos encuentra cosas que las pruebas automáticas no miran, como ese problema de la pantalla.
- Cosas básicas que me trabaron: un servidor colgado que seguía con el código viejo, y una interfaz "fea" que en realidad era el `.html` abierto suelto, sin servidor y sin estilos.

### Qué cambiamos en el camino

- Al principio yo escribía el código con ayuda. A mitad de la v0.1 pasé a decidir, revisar, ejecutar y explicar, mientras la IA lo escribe.
- El plan decía registrar las ventas a mano. Lo cambié por subir el Excel que el sistema de ventas ya genera.
- El plan dejaba que el encargado marcara feriados. Quedó solo para el supervisor.
- El plan no dejaba que un trabajador anotara conteos. Ahora cada área cuenta lo suyo.
- Separé "conteo de la mañana" de "recepción de mercadería" y quité del inicio un panel de pruebas con código.
- Cuando la IA me hacía muchas preguntas juntas con una tabla larga, no podía seguirla. Le pedí que fuera más corta.

### Prácticas que probamos

#### 1. El chat principal decide y un agente hace cada tarea

Por qué: quería dedicar la conversación a decidir y que cada encargo de código quedara separado.

Si funcionó: sí. Lo probé primero con dos agentes en paralelo (un panel para el encargado y otro para el supervisor) y después con casi toda la v1.0. En una sesión salieron las pantallas de conteo, recepciones, salón, historial, aviso y feriados.

Cuando falló: al unir las ramas faltaban enlaces entre pantallas, marcar un feriado no quedaba en el historial y el login no mostraba bien el mensaje de "demasiados intentos". Hubo que arreglarlo en la unión. A un agente, además, le reemplazaron una ruta desde fuera.

#### 2. Máximo dos agentes a la vez, con archivos exactos

Por qué: para que no se pisen y para poder revisar lo que entregan.

Si funcionó: en parte, y no lo medí aparte. Para la v1.0 llegué a tener tres ramas en paralelo, y aun separando el trabajo hubo cosas que quedaron entre dos tareas (los enlaces, el historial de feriados). Ahora, además de repartir los archivos, acordamos antes cuáles se comparten.

#### 3. Pruebas antes del código

Por qué: para definir qué es "correcto" antes de ver lo que la IA construye.

Si funcionó: sí. En la subida de ventas escribimos 47 pruebas; al principio fallaban 46 porque el módulo no existía, y después pasaron las 47.

Cuando falló: en el primer intento la IA armó los casos a partir del plan antiguo (registrar a mano) y no de lo que yo quería. Tuve que corregirla varias veces. Otra vez una prueba suya estaba mal calculada; corrigió la prueba sin cambiar la regla. Una prueba escrita antes no sirve si parte de una regla equivocada.

#### 4. Escribir las decisiones en un archivo antes de limpiar el chat

Por qué: al limpiar la conversación (`/clear`) se pierde lo hablado. Si la decisión está en el proyecto, la siguiente tarea parte de ahí sin arrastrar todo.

Si funcionó: me ha servido para retomar y para encargar tareas. No medí cuántos tokens ahorra. En los archivos de la v0.2 y la v0.3 quedaron además marcados los supuestos de la IA, para no confundirlos con lo que confirmé yo.

#### 5. Modelo barato para tareas claras, modelo principal para lo delicado

Por qué: el costo por uso es parte de la calidad. Usé Haiku en tareas con archivos y rutas exactas, y Sonnet en pantallas, seguridad y unión de ramas.

Si funcionó: a medias. Separar conteo y recepción salió bien. Las capturas hubo que repetirlas: la primera tanda mostraba el historial vacío y el panel de pruebas en el inicio, y al regrabar quedaron viejos un video y dos clips porque no se los pedí.

La comparación entre Sonnet y Haiku con las mismas tareas está pendiente. Las tareas de la tabla son distintas entre sí, así que no sirve para decir cuál es mejor.

#### 6. Anotar tokens, tiempo y retrabajo

Por qué: sin datos, "me parece que anda mejor" es una impresión.

Si funcionó: sirve, pero me quedó incompleto. Varias filas quedaron sin revisar el retrabajo, no anoté los agentes de las primeras pruebas ni el consumo del chat principal.

| Tarea del agente | Modelo | Tokens (miles) | Minutos | ¿Hubo que rehacer? |
|---|---|---|---|---|
| Conteo e historial | Sonnet | 200 | 29 | Sí: enlaces y registro de feriados |
| Aviso y feriados | Sonnet | 199 | 30 | Sí: una ruta reemplazada desde fuera |
| Login y cookie | Sonnet | 135 | 21 | No |
| Unión de ramas | Sonnet | 189 | 32 | Sin anotar |
| Datos de ejemplo | Sonnet | 130 | 5 | Sin anotar |
| Capturas y clips | Haiku | 158 | 6 | Sí: historial vacío y panel de pruebas visible |
| Separar conteo y recepción | Haiku | 156 | 21 | No |
| Regrabar capturas y un video | Haiku | 185 | 23 | Sí: quedaron viejos otro video y dos clips, que no pedí |
| Regrabar ese video y los clips | Haiku | 158 | 7 | No en la captura que revisé |
| Auditoría y limpieza | Sonnet | 248 | 52 | Sin anotar |

Son cerca de 1,76 millones de tokens y 226 minutos de agentes. Algunos corrieron en paralelo, así que no es el tiempo que esperé.

#### 7. Yo decido, reviso y ejecuto

Por qué: apunto a trabajar implementando soluciones con IA, y para eso tengo que poder explicar lo que se construyó aunque no haya escrito cada línea.

Si funcionó: sí. Revisando corregí cantidades del catálogo, pedí que cada variante de un plato fuera un plato aparte y detecté el riesgo de mal clic entre conteo y recepción. Al cerrar la v1.0 pedí que me explicaran la función que decide el aviso.

Lo difícil: revisar cuesta cuando te llega mucho junto. Ayudó preguntar mis dudas en un chat aparte, para no cortar el trabajo.

#### 8. Auditoría de seguridad y limpieza de código

Por qué: hay login y subida de archivos. Usé `cyber-neo` para la seguridad y `simplify` para acortar código.

Si funcionó: sí. La primera revisión no encontró fallos críticos ni altos, pero sí 3 medios, que quedaron resueltos antes de la v1.0 (topes a la subida de archivos, límite de intentos de login y cookie por HTTPS). La última encontró otros 2 medios, ya corregidos. La limpieza quitó unas 44 líneas.

Ojo: una auditoría sin fallos graves no significa que esté listo para producción.

#### 9. Cerrar cada sesión con diario

Por qué: para que la sesión siguiente, mía o de un chat nuevo, sepa dónde quedé.

Si funcionó: sí, el [diario](diario.md) es la base de esta guía. También se nota cuando lo hago mal: alguna entrada quedó con "qué me trabó" en blanco.

### Qué queremos mejorar en el bloque 3

- Comparar Sonnet y Haiku de forma pareja: una tarea fácil y una difícil, las mismas para los dos, cada uno en su copia, anotando tokens, minutos, pruebas y retrabajo.
- Completar la columna de retrabajo al recibir cada encargo, no después.
- Pedir las capturas y videos con la lista completa de lo que hay que rehacer.
- Sumar pruebas que recorran la aplicación como una persona (con Playwright). La carpeta `tests/e2e/` todavía está vacía.
- Diseñar la interfaz, quizá como un bloque propio.
- Cerrar las mejoras menores anotadas y decidir el despliegue.

Si ves algo que se pueda mejorar, abre un *issue*. Me interesa sobre todo saber cómo repartes tú el trabajo entre agentes.
