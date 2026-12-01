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
})();
