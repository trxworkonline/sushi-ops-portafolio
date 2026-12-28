# Glosario

Redactado con IA (Claude) como referencia del proyecto. Los ejemplos usan el caso ficticio.

## Bloque 0: preparación

| Término | Definición | Ejemplo en el proyecto |
|---|---|---|
| Terminal | Ventana donde se dan instrucciones al computador escribiendo comandos. | Escribir `git --version` para saber qué versión de Git hay. |
| Git | Programa de control de versiones que guarda el historial de un proyecto. Funciona en el computador sin internet. | Registra cada cambio confirmado del README. |
| GitHub | Servicio en internet que aloja repositorios Git y ofrece herramientas para colaborar y automatizar pruebas. | Ahí se subirá `sushi-ops`. |
| Repositorio | Proyecto con su historial de versiones. En un repositorio local como este, Git guarda el historial en la carpeta oculta `.git`. | La carpeta `sushi-ops` después de `git init`. |
| Área de preparación (*staging*) | Lugar donde se reúne lo que entrará en el próximo commit. `git add` guarda ahí el contenido tal como está en ese momento. | Si se prepara «arroz: 10» y luego se escribe 7, el próximo commit lleva 10. |
| Commit | Versión guardada en el historial local, con autor, fecha y mensaje. | El primer commit guardó `README.md` y `.gitignore`. |
| Rama | Línea de trabajo dentro del repositorio. Técnicamente, un nombre que apunta a un commit y avanza al crear otros. | Los commits de hoy están en `master`. |
| Push | Envía commits del repositorio local a uno remoto. | Enviar a GitHub los commits de `sushi-ops`. |
| Pull request | Propuesta en una plataforma como GitHub para revisar los cambios de una rama antes de integrarlos en otra. | Revisar la función de turnos antes de sumarla a la rama principal. |
| `.gitignore` | Archivo que indica qué archivos sin seguimiento debe ignorar Git. No afecta a los que ya sigue. | Deja fuera `.env` y las bases de datos `*.db`. |
| Variable de entorno | Valor con nombre que un programa recibe del entorno donde se ejecuta. Sirve para configurarlo sin cambiar el código. | La ubicación de la base de datos de la app. |
| Entorno virtual | Entorno de Python propio de un proyecto, con sus paquetes separados de los de otros. | La carpeta `.venv/` de `sushi-ops`. |
| Tipo | Clase de un dato, que determina qué valores admite y qué se puede hacer con él. | La cantidad de arroz es un número y el nombre del insumo es texto. |

## Bloque 0: Git en el día a día

| Término | Definición | Ejemplo en el proyecto |
|---|---|---|
| Sin seguimiento (*untracked*) | Archivo que está en la carpeta pero que Git todavía no registra. | `diario.md` antes de su primer `git add`. |
| Modificado | Archivo que Git ya sigue y que cambió desde el último commit, sin prepararse aún. | `README.md` tras agregar la sección de estructura, antes del `add`. |
| Preparado (*staged*) | Archivo cuyo contenido actual ya está en el área de preparación, listo para el próximo commit. | `README.md` después de `git add README.md`. |
| `git status` | Muestra qué archivos están sin seguimiento, modificados o preparados, y sugiere comandos. | Mostró `app/`, `docs/` y `tests/` como sin seguimiento. |
| `git diff` | Muestra los cambios de los archivos modificados que todavía no están preparados. Sale vacío si no hay nada así. | Quedó vacío porque el README no estaba guardado. |
| `git diff --staged` | Muestra lo que está preparado y entrará en el próximo commit. | Se usó para revisar qué entraba antes de confirmar la estructura. |
| `git log` | Muestra el historial de commits. Solo lee, no cambia nada. `--oneline` lo resume en una línea por commit. | `git log --oneline` lista los commits de `sushi-ops`. |
| `git restore --staged` | Saca un archivo del área de preparación sin perder sus cambios. | Dejar `README.md` otra vez como modificado. |
| `HEAD` | Marca el commit donde estás parado en la rama actual. | `HEAD -> master` en el último commit. |
| Remoto | Copia del repositorio alojada en otro lugar, como GitHub. | El repositorio de `sushi-ops` en GitHub, desde la semana 2. |
| `.gitkeep` | Archivo vacío que se coloca en una carpeta para que Git la registre, porque ignora las carpetas vacías. | `app/.gitkeep`. |

## Estructura del proyecto

| Término | Definición | Ejemplo en el proyecto |
|---|---|---|
| Portafolio | Conjunto de trabajos documentados para mostrar lo que sabes hacer. | La carpeta `docs/` y las páginas de cada bloque. |
| `docs/` | Carpeta de documentación del proyecto. Reúne el portafolio, el relevamiento y la calidad. | `docs/index.md` es la página de inicio. |
| `docs/bloques/` | Una página por bloque con lo construido, las decisiones, las pruebas y lo aprendido. | `bloque-00.md`, que se escribe en la semana 2. |
| `docs/relevamiento/` | Documentos de la etapa de entender el problema: entrevistas y mapa de procesos. | Las preguntas para el encargado de un local. |
| `docs/qa/` | Documentos de calidad: plan de pruebas, matriz y reportes de errores. | El reporte de un error al registrar stock. |
| `app/` | Carpeta de la aplicación que se construirá. | La app de insumos y turnos del bloque 2. |
| Prueba unitaria | Prueba automática de una regla pequeña, aislada del resto del sistema. | Comprobar que un insumo con cantidad igual al mínimo no cuenta como bajo. |
| `tests/unit/` | Carpeta de las pruebas unitarias, que se escribirán con pytest. | La prueba de la regla del stock mínimo. |
| Prueba E2E (*end to end*) | Prueba automática que recorre la aplicación como lo haría una persona, de principio a fin. | Iniciar sesión y registrar un movimiento de stock. |
| `tests/e2e/` | Carpeta de las pruebas E2E, que se escribirán con Playwright. | La prueba del inicio de sesión con roles. |
| pytest | Herramienta de Python para escribir y ejecutar pruebas automáticas. | La que ejecutará `tests/unit/`. |
| Playwright | Herramienta que controla un navegador para probar una aplicación web automáticamente. | La que ejecutará `tests/e2e/`. |

## Python y TypeScript básicos

| Término | Definición | Ejemplo en el proyecto |
|---|---|---|
| Variable | Nombre que guarda un valor. | `cantidad = 3` |
| Lista | Varios valores en orden. Se accede por posición, desde 0. | `insumos[0]` es el primer insumo. |
| Diccionario | Pares de clave y valor. Se accede por la clave. | `insumo["minimo"]` da el mínimo de ese insumo. |
| Comparación | Expresión que da `True` o `False`. `<` es "menor que" y `>=` es "mayor o igual que". | Con cantidad 4 y mínimo 4, `cantidad < minimo` da `False`. |
| Condición (`if`) | Ejecuta un bloque solo si la comparación da `True`. | Marcar un insumo como bajo. |
| Bucle (`for`) | Repite un bloque una vez por cada elemento de una lista. | Revisar cada insumo de la lista. |
| Función | Bloque con nombre que recibe datos y puede entregar un resultado. | `insumos_bajos(lista)`. |
| `print` y `return` | `print` muestra un valor en pantalla. `return` entrega el valor a quien llamó la función y la termina en ese momento. | Un `return` dentro del `if` de un `for` sale con el primer insumo bajo y omite los demás. |
| Clonar | Copiar un repositorio remoto a una carpeta nueva, con su historial. | `sushi-ops-clon`, para comprobar el esqueleto. |
| `origin` | Nombre habitual del repositorio remoto al que se conecta el local. | El repositorio de `sushi-ops` en GitHub. |
| TypeScript | JavaScript con tipos declarados. | `type Insumo = { nombre: string; cantidad: number; minimo: number }`. |
| Node.js | Entorno que ejecuta JavaScript y TypeScript fuera del navegador. | Lo usa el curso para TypeScript y, después, para Playwright. |
| `package.json` | Archivo que describe un proyecto de Node y sus dependencias. | El que se creó en `sushi-ops` para correr TypeScript. |

## Relevamiento y alcance

| Término | Definición | Ejemplo en el proyecto |
|---|---|---|
| Relevamiento | Averiguar cómo se trabaja hoy y qué problemas hay, antes de construir. | Las tres entrevistas y el mapa. |
| Pregunta abierta | Pregunta que no se contesta con sí o no. | "Cuéntame la última vez que faltó un insumo." |
| Mise en place | Insumos ya preparados y listos para usar. Es un stock distinto del insumo sin procesar. | Camarón ya apanado. |
| Alcance | Lo que entra en una versión y lo que queda fuera. | `docs/relevamiento/alcance.md`: los turnos quedan fuera. |
| Caso de uso | Cómo alguien usa el sistema para lograr algo, paso a paso. | Registrar las ventas del día. |
| Impacto y esfuerzo | Cuánto duele un problema frente a cuánto cuesta resolverlo, para priorizar. | Feriados: impacto 3, esfuerzo 1. |
| Métrica, línea de base y meta | Lo que se mide, cuánto es hoy y cuánto se quiere lograr. | Quiebres por fin de semana: hoy 6, meta 2. |

## Bloque 2: app base y pruebas

Redactado por la IA (Claude).

| Término | Definición | Ejemplo en el proyecto |
|---|---|---|
| Frontend | La parte que la persona ve y toca en el navegador. | La pantalla de conteo que se llena desde el celular. |
| Backend | La parte que corre en el servidor: aplica las reglas y guarda los datos. | El código que decide si un insumo alcanza. |
| API | Conjunto de direcciones por las que un programa pide o envía datos a otro. | `GET /api/sucursales/{id}/alcanza` devuelve el aviso de una sucursal. |
| HTTP | Las reglas con que el navegador y el servidor se piden y responden cosas. | `GET` para consultar y `POST` para subir el Excel. |
| Código de estado | Número de la respuesta HTTP que dice cómo le fue a la petición. | 200 salió bien, 401 sin sesión, 403 sin permiso, 409 choca con lo que ya hay. |
| Autenticación | Comprobar quién eres. | Iniciar sesión con usuario y clave. Sin sesión, 401. |
| Autorización | Comprobar qué puedes hacer. | Un encargado que pide otra sucursal recibe 403, aunque no tenga un botón para pedirla. |
| Rol | Grupo de permisos que se le asigna a un usuario. | Trabajador, Barra, Salón, Encargado y Supervisor. |
| Hash | Huella de un dato de la que no se puede volver al original. Así se guardan las claves. | Si alguien copia la base, no lee las claves. |
| SDLC | Las etapas de un software: entender, diseñar, construir, probar, entregar y mantener. | El bloque 1 fue entender; el 2, construir y probar. |
| Scrum | Forma de trabajo en ciclos cortos y fijos, con una meta por ciclo y revisión al final. | Las semanas del curso se parecen a esos ciclos, sin ser Scrum completo. |
| Kanban | Tablero con columnas por donde avanzan las tareas, con poco trabajo abierto a la vez. | El tablero de GitHub Projects. |
| Caja negra | Probar mirando lo que entra y lo que sale, sin mirar el código. | Subir filas al Excel y revisar qué se guarda. |
| Partición de equivalencia | Agrupar los valores que el sistema trata igual y probar uno de cada grupo. | Cantidad: entero desde 1, cero, negativo, decimal y texto. |
| Valores límite | Probar en los bordes de cada grupo, donde suelen estar los errores. | Cantidad 0, 1 y 2. |
| Regresión | Algo que antes funcionaba y se rompe con un cambio. Se detecta volviendo a correr las pruebas. | Después de unir las ramas se corrió la suite completa. |
