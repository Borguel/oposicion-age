// Cuenta atrás del plazo de inscripción (p. ej. AGE/GACE/Auxiliar: hasta el 29-12-2026).
// Marcado: <div class="plazo-cuenta" data-plazo-hasta="AAAA-MM-DD" data-plazo-etiqueta="…">texto fijo</div>
// - El texto fijo (con la fecha) es lo que ven buscadores y quien no tenga JavaScript.
// - Con JS se sustituye por una franja con los días que quedan; el propio día del cierre dice «último día»
//   y pasada la fecha el bloque se oculta solo (mismo criterio que caducidad.js).
// - data-plazo-enlace (opcional): enlace «Cómo inscribirte»; data-plazo-cta="no" oculta el botón de prueba gratuita.
(function () {
  var MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];

  function fechaLarga(iso) {
    var p = iso.split("-");
    return parseInt(p[2], 10) + " de " + MESES[parseInt(p[1], 10) - 1] + " de " + p[0];
  }

  function elemento(tag, clase, texto) {
    var el = document.createElement(tag);
    if (clase) el.className = clase;
    if (texto != null) el.textContent = texto;
    return el;
  }

  function diasRestantes(iso) {
    var hoy = new Date();
    hoy.setHours(0, 0, 0, 0);
    var fin = new Date(iso + "T00:00:00");
    return Math.round((fin - hoy) / 86400000);
  }

  function pintar(el) {
    var hasta = el.getAttribute("data-plazo-hasta");
    if (!/^\d{4}-\d{2}-\d{2}$/.test(hasta || "")) return;
    var dias = diasRestantes(hasta);
    if (dias < 0) { el.hidden = true; el.style.display = "none"; return; }

    var etiqueta = el.getAttribute("data-plazo-etiqueta") || "Plazo de inscripción abierto";
    var numero, unidad;
    if (dias === 0) { numero = "¡Hoy!"; unidad = "es el último día"; }
    else if (dias === 1) { numero = "1 día"; unidad = "queda para inscribirte"; }
    else { numero = dias + " días"; unidad = "quedan para inscribirte"; }

    var cuenta = elemento("div", "plazo-cuenta-numero");
    cuenta.appendChild(elemento("strong", null, numero));
    cuenta.appendChild(elemento("span", null, unidad));

    var texto = elemento("div", "plazo-cuenta-texto");
    texto.appendChild(elemento("strong", null, etiqueta));
    texto.appendChild(elemento("span", null, "El plazo termina el " + fechaLarga(hasta) + "."));

    var acciones = elemento("div", "plazo-cuenta-acciones");
    var enlace = el.getAttribute("data-plazo-enlace");
    if (enlace && enlace.charAt(0) === "/") {
      var a = elemento("a", "plazo-cuenta-enlace", "Cómo inscribirte");
      a.href = enlace;
      acciones.appendChild(a);
    }
    if (el.getAttribute("data-plazo-cta") !== "no") {
      var b = elemento("a", "age-btn age-btn-primary", "Empezar mi prueba gratuita");
      b.href = "/login/?modo=registro&next=/zona-opositor/";
      acciones.appendChild(b);
    }

    el.textContent = "";
    el.setAttribute("role", "status");
    el.classList.toggle("plazo-cuenta--ultimo", dias <= 3);
    el.appendChild(cuenta);
    el.appendChild(texto);
    el.appendChild(acciones);
  }

  document.querySelectorAll("[data-plazo-hasta]").forEach(pintar);
})();
