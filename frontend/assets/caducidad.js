/* Avisos con fecha de caducidad ("Convocatoria abierta", plazos...).
   Un elemento con data-visible-hasta="AAAA-MM-DD" se oculta solo cuando pasa
   esa fecha; si además trae data-texto-caducado, en vez de ocultarse cambia
   su texto por ese (p. ej. "Convocatoria cerrada"). Así nadie tiene que
   acordarse de retirar el aviso cuando termina el plazo. */
(function () {
  var hoy = new Date();
  var iso = hoy.getFullYear() + "-" + String(hoy.getMonth() + 1).padStart(2, "0") + "-" + String(hoy.getDate()).padStart(2, "0");
  document.querySelectorAll("[data-visible-hasta]").forEach(function (el) {
    if (iso <= el.getAttribute("data-visible-hasta")) return;
    var texto = el.getAttribute("data-texto-caducado");
    if (texto) { el.textContent = texto; } else { el.hidden = true; el.style.display = "none"; }
  });
})();
