/* Arranque común de todas las páginas, en un fichero propio porque la CSP del
   sitio no permite <script> inline (render.yaml).
   1) Redirige el subdominio técnico de Render al dominio real.
   2) Aplica el tema oscuro guardado ANTES de pintar, para evitar el parpadeo. */
if (location.hostname === "oposicion-age-1.onrender.com") {
  location.replace("https://www.dominatuopo.com" + location.pathname + location.search + location.hash);
}
try {
  if (localStorage.getItem("age-theme") === "dark") document.documentElement.setAttribute("data-theme", "dark");
} catch (e) { /* sin localStorage: tema claro */ }
