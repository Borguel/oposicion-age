// «Avísame de la próxima convocatoria»: formulario para visitantes sin cuenta.
// Se monta en cualquier <div data-avisame data-oposicion="GACE" data-origen="/ruta/">; data-titulo (opcional) cambia el encabezado.
//
// El TEXTO LEGAL vive aquí, en un solo sitio. Si se cambia el texto de
// consentimiento hay que cambiar también VERSION_TEXTO (y
// suscriptores_avisos.VERSION_TEXTO_CONSENTIMIENTO en el backend: un test lo
// comprueba) para saber siempre qué aceptó cada persona.
import { BACKEND_URL } from "/assets/firebase-config.js";

const VERSION_TEXTO = "2026-12-02";
const OPOSICIONES = [
  ["AGE", "Administrativo del Estado (C1)"],
  ["GACE", "Gestión de la Administración Civil del Estado (GACE, A2)"],
  ["AUXILIAR", "Auxiliar Administrativo del Estado (C2)"],
  ["GESTION_PROCESAL", "Gestión Procesal y Administrativa (Justicia, A2)"],
  ["TRAMITACION_PROCESAL", "Tramitación Procesal y Administrativa (Justicia, C1)"],
  ["AUXILIO_JUDICIAL", "Auxilio Judicial (Justicia, C2)"],
];

const TEXTO_CONSENTIMIENTO =
  "Acepto que Domina tu Opo use mi correo electrónico para enviarme avisos de convocatorias, listas de " +
  "admitidos y fechas de examen de las oposiciones que he elegido. Puedo darme de baja cuando quiera.";

let contador = 0;

function montar(contenedor) {
  const n = ++contador;
  const preseleccion = (contenedor.dataset.oposicion || "").toUpperCase().split(",");
  const origen = contenedor.dataset.origen || location.pathname;
  const titulo = contenedor.dataset.titulo || "Avísame de la próxima convocatoria";
  const casillas = OPOSICIONES.map(([clave, nombre]) => `
    <label class="avisame-opcion">
      <input type="checkbox" name="oposicion" value="${clave}"${preseleccion.includes(clave) ? " checked" : ""}>
      <span>${nombre}</span>
    </label>`).join("");

  contenedor.innerHTML = `
    <section class="avisame" aria-labelledby="avisame-titulo-${n}">
      <h2 id="avisame-titulo-${n}" class="avisame-titulo"></h2>
      <p class="avisame-sub">Te escribimos solo cuando salga una convocatoria, una lista de admitidos o una fecha de examen de tu oposición. Sin publicidad.</p>
      <form class="avisame-form" novalidate>
        <label class="avisame-etiqueta" for="avisame-email-${n}">Tu correo electrónico</label>
        <input id="avisame-email-${n}" class="age-input" type="email" name="email" autocomplete="email" inputmode="email" autocapitalize="none" autocorrect="off" spellcheck="false" maxlength="254" required placeholder="nombre@correo.com">
        <fieldset class="avisame-oposiciones">
          <legend class="avisame-etiqueta">¿De qué oposición?</legend>
          ${casillas}
        </fieldset>
        <div class="avisame-trampa" aria-hidden="true">
          <label>No rellenar <input type="text" name="web" tabindex="-1" autocomplete="off"></label>
        </div>
        <label class="avisame-consentimiento">
          <input type="checkbox" name="consentimiento" required>
          <span>${TEXTO_CONSENTIMIENTO}</span>
        </label>
        <button type="submit" class="age-btn age-btn-primary avisame-boton">Avisarme</button>
        <p class="avisame-estado" role="status" aria-live="polite"></p>
      </form>
      <details class="avisame-info">
        <summary>Información básica sobre protección de datos</summary>
        <p>
        <em>Responsable:</em> Borja Pérez (Domina tu Opo).
        <em>Finalidad:</em> enviarte los avisos que pides.
        <em>Legitimación:</em> tu consentimiento, que puedes retirar en cualquier momento.
        <em>Destinatarios:</em> Brevo (envío de correos, UE); no cedemos tus datos a nadie más.
        <em>Derechos:</em> acceso, rectificación, supresión y demás, escribiendo a
        <a href="mailto:Dominatuopo@gmail.com">Dominatuopo@gmail.com</a>.
        Más información en la <a href="/privacidad/">Política de Privacidad</a>.
        </p>
      </details>
    </section>`;

  contenedor.querySelector(".avisame-titulo").textContent = titulo;
  const form = contenedor.querySelector("form");
  const estado = contenedor.querySelector(".avisame-estado");
  const boton = contenedor.querySelector(".avisame-boton");

  const mostrar = (texto, tipo) => { estado.textContent = texto; estado.dataset.tipo = tipo || ""; };

  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const datos = new FormData(form);
    const email = String(datos.get("email") || "").trim();
    const oposiciones = datos.getAll("oposicion");
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { mostrar("Escribe un correo válido.", "error"); return; }
    if (!oposiciones.length) { mostrar("Elige al menos una oposición.", "error"); return; }
    if (!form.elements.consentimiento.checked) { mostrar("Para recibir los avisos tienes que marcar la casilla de aceptación.", "error"); return; }

    boton.disabled = true;
    mostrar("Enviando…", "");
    try {
      const resp = await fetch(`${BACKEND_URL}/avisos-convocatoria/suscribir`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email, oposiciones, consentimiento: true, origen,
          version_texto: VERSION_TEXTO, web: String(datos.get("web") || ""),
        }),
      });
      const cuerpo = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        mostrar(cuerpo.error || (resp.status === 429 ? "Demasiados intentos. Prueba de nuevo más tarde." : "No hemos podido registrarte. Inténtalo de nuevo."), "error");
        boton.disabled = false;
        return;
      }
      form.reset();
      mostrar("Casi listo: te hemos enviado un correo. Pulsa el botón que trae para confirmar y empezar a recibir los avisos. Mira también la carpeta de spam.", "ok");
    } catch (e) {
      mostrar("No hemos podido conectar. Inténtalo de nuevo en un momento.", "error");
      boton.disabled = false;
    }
  });
}

document.querySelectorAll("[data-avisame]").forEach(montar);
