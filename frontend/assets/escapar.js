// Única función del sitio para meter texto dentro de HTML. Sustituye también
// las comillas, así que el resultado es seguro tanto dentro de una etiqueta
// como dentro de un atributo entrecomillado (title="…", data-x="…").
// Todo lo que venga de fuera (usuario, base de datos, IA) pasa por aquí.
const _SUSTITUCIONES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;", "`": "&#96;" };

export function escaparHtml(texto) {
  return String(texto == null ? "" : texto).replace(/[&<>"'`]/g, (c) => _SUSTITUCIONES[c]);
}

// Dirección lista para un href: solo http(s) o rutas del propio sitio. Con
// cualquier otra cosa (javascript:, data:, //otro-dominio…) devuelve "#".
export function urlSegura(valor) {
  const texto = String(valor == null ? "" : valor).trim();
  if (/^https?:\/\//i.test(texto)) return escaparHtml(texto);
  if (/^\/(?![\\/])/.test(texto) && !/[\\\s]/.test(texto)) return escaparHtml(texto);
  return "#";
}
