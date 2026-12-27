// Consola de peticiones: guarda lo que hace la página y lo muestra al lado.
// Usa sessionStorage para que no se borre al pasar del login a la ficha.
const CLAVE_CONSOLA = "sushi_consola";
const MAX_LINEAS = 60;

function leerRegistro() {
  try {
    return JSON.parse(sessionStorage.getItem(CLAVE_CONSOLA) || "[]");
  } catch (e) {
    return [];
  }
}

function guardarRegistro(registro) {
  sessionStorage.setItem(CLAVE_CONSOLA, JSON.stringify(registro.slice(-MAX_LINEAS)));
}

function crearElemento(clase, texto) {
  const el = document.createElement("div");
  el.className = clase;
  el.textContent = texto; // textContent: nunca se interpreta como HTML
  return el;
}

function pintarConsola() {
  const caja = document.getElementById("consola-lineas");
  if (!caja) return;
  caja.replaceChildren();
  const registro = leerRegistro();
  if (registro.length === 0) {
    caja.appendChild(crearElemento("linea vacia", "Aquí aparecerán las peticiones al servidor."));
    return;
  }
  for (const r of registro) {
    const bloque = document.createElement("div");
    bloque.className = "peticion";
    const clase = r.estado >= 200 && r.estado < 300 ? "ok" : "no";
    bloque.appendChild(
      crearElemento("linea cabecera " + clase, r.hora + "  " + r.metodo + " " + r.ruta + "  →  " + r.estado + "  (" + r.ms + " ms)")
    );
    if (r.cuerpo) bloque.appendChild(crearElemento("linea detalle", "envía:    " + JSON.stringify(r.cuerpo)));
    bloque.appendChild(crearElemento("linea detalle", "responde: " + JSON.stringify(r.datos)));
    caja.appendChild(bloque);
  }
  caja.scrollTop = caja.scrollHeight;
}

function registrar(entrada) {
  const registro = leerRegistro();
  registro.push(entrada);
  guardarRegistro(registro);
  pintarConsola();
}

// Hace la petición al servidor y la deja anotada en la consola.
async function llamar(metodo, ruta, cuerpo) {
  const opciones = { method: metodo, headers: {}, credentials: "same-origin" };
  if (cuerpo) {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(cuerpo);
  }
  const inicio = performance.now();
  const respuesta = await fetch(ruta, opciones);
  const ms = Math.round(performance.now() - inicio);
  let datos = null;
  try {
    datos = await respuesta.json();
  } catch (e) {
    datos = null;
  }
  // La clave nunca se muestra en pantalla.
  const visible = cuerpo && cuerpo.clave ? { ...cuerpo, clave: "••••••••" } : cuerpo;
  registrar({
    hora: new Date().toLocaleTimeString("es-CL"),
    metodo,
    ruta,
    cuerpo: visible || null,
    estado: respuesta.status,
    ms,
    datos,
  });
  return { estado: respuesta.status, datos };
}

// Sube un archivo como cuerpo de la petición y lo deja anotado en la consola.
async function subirArchivo(ruta, archivo) {
  const inicio = performance.now();
  const respuesta = await fetch(ruta, {
    method: "POST",
    headers: { "Content-Type": "application/octet-stream" },
    body: archivo,
    credentials: "same-origin",
  });
  const ms = Math.round(performance.now() - inicio);
  let datos = null;
  try {
    datos = await respuesta.json();
  } catch (e) {
    datos = null;
  }
  registrar({
    hora: new Date().toLocaleTimeString("es-CL"),
    metodo: "POST",
    ruta,
    cuerpo: { archivo: archivo.name, bytes: archivo.size },
    estado: respuesta.status,
    ms,
    datos,
  });
  return { estado: respuesta.status, datos };
}

document.addEventListener("DOMContentLoaded", () => {
  pintarConsola();
  const limpiar = document.getElementById("limpiar-consola");
  if (limpiar) {
    limpiar.addEventListener("click", () => {
      guardarRegistro([]);
      pintarConsola();
    });
  }
});
