// Selector de temas agrupado por bloque, compartido por test-generator y
// preguntas-falladas: cada bloque tiene su propio checkbox para marcar
// todos sus temas de golpe (con estado indeterminado si solo hay algunos
// marcados) y se puede plegar/desplegar para no ocupar tanto espacio.
import { escaparHtml } from "/assets/escapar.js";
export async function renderizarSelectorTemas(contenedor, temas, preseleccionados = new Set()) {
  const { agruparTemasPorBloque } = await import("/assets/temas-numeracion.js");
  const grupos = agruparTemasPorBloque(temas);
  const bloqueIds = grupos.map((g) => g.bloqueId);

  contenedor.innerHTML = grupos.map(({ bloqueId, numeroRomano, titulo, temas: temasBloque }) => {
    const temasHTML = temasBloque.map((t) => `
      <label class="tema-check-label"${t.titulo_oficial && t.titulo_oficial !== t.titulo ? ` title="${escaparHtml(t.titulo_oficial)}"` : ""}>
        <input type="checkbox" name="tema" value="${escaparHtml(t.id)}" data-bloque="${bloqueId}" ${preseleccionados.has(t.id) ? "checked" : ""}>
        ${t.numeroTema}. ${escaparHtml(t.titulo)}
      </label>
    `).join("");
    // Los bloques empiezan plegados para que la lista se vea limpia de
    // entrada; solo se abre automáticamente el bloque que ya trae algún
    // tema preseleccionado (p. ej. al llegar desde un enlace de "Repasar"),
    // para que el usuario vea de inmediato qué quedó marcado.
    const abierto = temasBloque.some((t) => preseleccionados.has(t.id));
    return `
      <div class="bloque-grupo">
        <div class="bloque-header">
          <label class="bloque-check-label">
            <input type="checkbox" data-bloque-check="${bloqueId}">
            <strong>${numeroRomano}. ${escaparHtml(titulo)}</strong>
          </label>
          <button type="button" class="bloque-toggle${abierto ? "" : " bloque-toggle-cerrado"}" data-bloque-toggle="${bloqueId}" aria-label="Desplegar o plegar bloque">▾</button>
        </div>
        <div class="bloque-temas${abierto ? "" : " bloque-temas-cerrado"}" id="bloque-temas-${bloqueId}">${temasHTML}</div>
      </div>
    `;
  }).join("");

  function actualizarEstadoBloque(bloqueId) {
    const checkboxBloque = contenedor.querySelector(`[data-bloque-check="${bloqueId}"]`);
    const temasCheckboxes = Array.from(contenedor.querySelectorAll(`input[name="tema"][data-bloque="${bloqueId}"]`));
    const marcados = temasCheckboxes.filter((c) => c.checked).length;
    checkboxBloque.checked = marcados > 0 && marcados === temasCheckboxes.length;
    checkboxBloque.indeterminate = marcados > 0 && marcados < temasCheckboxes.length;
  }

  bloqueIds.forEach(actualizarEstadoBloque);

  contenedor.querySelectorAll("[data-bloque-check]").forEach((checkboxBloque) => {
    checkboxBloque.addEventListener("change", () => {
      const bloqueId = checkboxBloque.dataset.bloqueCheck;
      contenedor.querySelectorAll(`input[name="tema"][data-bloque="${bloqueId}"]`).forEach((c) => {
        c.checked = checkboxBloque.checked;
      });
      checkboxBloque.indeterminate = false;
    });
  });

  contenedor.querySelectorAll('input[name="tema"]').forEach((checkboxTema) => {
    checkboxTema.addEventListener("change", () => actualizarEstadoBloque(checkboxTema.dataset.bloque));
  });

  contenedor.querySelectorAll("[data-bloque-toggle]").forEach((boton) => {
    boton.addEventListener("click", () => {
      const panel = document.getElementById(`bloque-temas-${boton.dataset.bloqueToggle}`);
      panel.classList.toggle("bloque-temas-cerrado");
      boton.classList.toggle("bloque-toggle-cerrado", panel.classList.contains("bloque-temas-cerrado"));
    });
  });
}
