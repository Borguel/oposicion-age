// Páginas /avisos-convocatoria/confirmar/ y /baja/: el enlace del correo trae
// ?e=<id>&t=<token>. El botón hace el POST (abrir el enlace no confirma ni da
// de baja por sí solo: los escáneres de seguridad del correo abren enlaces).
import { BACKEND_URL } from "/assets/firebase-config.js";

const raiz = document.querySelector("[data-accion]");
if (raiz) {
  const accion = raiz.dataset.accion;
  const params = new URLSearchParams(location.search);
  const boton = document.getElementById("avisame-accion-boton");
  const estado = document.getElementById("avisame-accion-estado");
  const mostrar = (texto, tipo) => { estado.textContent = texto; estado.dataset.tipo = tipo; };

  if (!params.get("e") || !params.get("t")) {
    boton.hidden = true;
    mostrar("Este enlace está incompleto. Usa el enlace del correo que recibiste.", "error");
  }

  boton.addEventListener("click", async () => {
    boton.disabled = true;
    mostrar("Un momento…", "");
    try {
      const resp = await fetch(`${BACKEND_URL}/avisos-convocatoria/${accion}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ e: params.get("e"), t: params.get("t") }),
      });
      const cuerpo = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        mostrar(cuerpo.error || "No hemos podido completarlo. Inténtalo de nuevo.", "error");
        boton.disabled = false;
        return;
      }
      boton.hidden = true;
      mostrar(cuerpo.mensaje || "Hecho.", "ok");
    } catch (e) {
      mostrar("No hemos podido conectar. Inténtalo de nuevo en un momento.", "error");
      boton.disabled = false;
    }
  });
}
