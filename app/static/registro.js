// Contar, recepciones y cantidades del salón.
// El servidor es quien lee el número: aquí solo se muestra lo que entendió.
(() => {
  const cabecera = document.querySelector("[data-sucursal]");
  if (!cabecera) return;
  const base = "/api/sucursales/" + cabecera.dataset.sucursal;
  const CLAVE_MENSAJE = "sushi_guardado";

  function mostrar(donde, texto, bueno) {
    donde.textContent = texto; // textContent: nunca se interpreta como HTML
    donde.className = "resultado " + (bueno ? "ok" : "no");
  }

  async function pedir(metodo, ruta, cuerpo) {
    const opciones = { method: metodo, credentials: "same-origin", headers: {} };
    if (cuerpo) {
      opciones.headers["Content-Type"] = "application/json";
      opciones.body = JSON.stringify(cuerpo);
    }
    try {
      const respuesta = await fetch(ruta, opciones);
      const datos = await respuesta.json();
      const error = typeof datos.detail === "string" ? datos.detail : "Revisa lo que escribiste.";
      return { ok: respuesta.ok, datos, error };
    } catch (e) {
      return { ok: false, datos: null, error: "No se pudo conectar. Revisa la señal y vuelve a intentar." };
    }
  }

  function previa(insumo, texto) {
    return pedir("GET", "/api/cantidad?" + new URLSearchParams({ insumo_id: insumo, texto }));
  }

  // Después de guardar se recarga la página y el mensaje queda junto al insumo.
  function recargar(insumo, texto) {
    sessionStorage.setItem(CLAVE_MENSAJE, JSON.stringify({ insumo, texto }));
    location.reload();
  }

  for (const caja of document.querySelectorAll("[data-insumo]")) {
    const insumo = caja.dataset.insumo;
    const campo = caja.querySelector("input");
    const estado = caja.querySelector(".resultado");
    const botones = caja.querySelectorAll("[data-guardar]");
    let espera = null;

    campo.addEventListener("input", () => {
      clearTimeout(espera);
      estado.textContent = "";
      const texto = campo.value;
      if (!texto.trim()) return;
      espera = setTimeout(async () => {
        const r = await previa(insumo, texto);
        if (campo.value !== texto) return; // ya siguió escribiendo
        mostrar(estado, r.ok ? "Se va a guardar: " + r.datos.en_palabras : r.error, r.ok);
      }, 300);
    });

    for (const boton of botones) {
      boton.addEventListener("click", async () => {
        clearTimeout(espera);
        const texto = campo.value;
        const tipo = boton.dataset.guardar;
        botones.forEach((b) => (b.disabled = true)); // dos toques no anotan dos veces
        let r = await previa(insumo, texto);
        const seguro = !r.ok || !r.datos.grande ||
          confirm("Vas a guardar " + r.datos.en_palabras + ". ¿Está bien?");
        if (r.ok && seguro) {
          r = tipo === "esperados"
            ? await pedir("PUT", base + "/esperados", { insumo_id: insumo, texto })
            : await pedir("POST", base + "/" + tipo + "/escrito", { insumo_id: insumo, texto });
          if (r.ok) {
            const que = tipo === "recepciones" ? "Recepción sumada: " : "Guardado: ";
            recargar(insumo, que + r.datos.en_palabras);
            return;
          }
        }
        botones.forEach((b) => (b.disabled = false));
        if (!r.ok) mostrar(estado, r.error, false);
      });
    }
  }

  for (const boton of document.querySelectorAll("[data-borrar]")) {
    boton.addEventListener("click", async () => {
      if (!confirm("¿Borrar la recepción de " + boton.dataset.texto + "?")) return;
      boton.disabled = true;
      const r = await pedir("DELETE", base + "/recepciones/" + boton.dataset.borrar);
      if (r.ok) {
        location.reload();
        return;
      }
      boton.disabled = false;
      mostrar(document.getElementById("estado-borrar"), r.error, false);
    });
  }

  const guardado = sessionStorage.getItem(CLAVE_MENSAJE);
  if (guardado) {
    sessionStorage.removeItem(CLAVE_MENSAJE);
    const { insumo, texto } = JSON.parse(guardado);
    const caja = document.querySelector('[data-insumo="' + CSS.escape(insumo) + '"]');
    if (caja) mostrar(caja.querySelector(".resultado"), texto, true);
  }
})();
