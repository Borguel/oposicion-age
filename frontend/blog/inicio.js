// Mismo patrón de filtro que /avisos-oficiales/: puramente en el
// navegador, sobre las tarjetas ya generadas en el HTML.
(function () {
  const botones = document.querySelectorAll("[data-filtro-oposicion]");
  const vacio = document.getElementById("blog-filtro-vacio");
  if (!botones.length) return;
  botones.forEach((boton) => {
    boton.addEventListener("click", () => {
      botones.forEach((b) => b.classList.remove("is-activo"));
      boton.classList.add("is-activo");
      const oposicion = boton.dataset.filtroOposicion;
      const tarjetas = document.querySelectorAll(".blog-card");
      let visibles = 0;
      tarjetas.forEach((t) => {
        const oposiciones = (t.dataset.oposiciones || "").split(" ");
        const coincide = !oposicion || oposiciones.includes(oposicion);
        t.hidden = !coincide;
        if (coincide) visibles += 1;
      });
      if (vacio) vacio.hidden = !(tarjetas.length && visibles === 0);
    });
  });

  // Enlace directo a una oposición: /blog/justicia/#AUXILIO abre el listado ya filtrado
  // (al cargar, y también al pulsar una tarjeta de oposición de la misma página).
  function aplicarHash() {
    const deseada = decodeURIComponent((window.location.hash || "").replace(/^#/, ""));
    if (!deseada) return false;
    const boton = Array.from(botones).find((b) => b.dataset.filtroOposicion === deseada);
    if (boton) boton.click();
    return !!boton;
  }
  aplicarHash();
  window.addEventListener("hashchange", () => {
    if (aplicarHash()) {
      const lista = document.getElementById("blog-lista");
      if (lista) lista.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  });
  // Pulsar dos veces la misma tarjeta no cambia el hash: se aplica igualmente.
  document.querySelectorAll("[data-filtro-enlace]").forEach((a) => a.addEventListener("click", () => {
    if (window.location.hash === "#" + a.dataset.filtroEnlace) setTimeout(() => { aplicarHash(); const l = document.getElementById("blog-lista"); if (l) l.scrollIntoView({ behavior: "smooth", block: "start" }); }, 0);
  }));
})();
