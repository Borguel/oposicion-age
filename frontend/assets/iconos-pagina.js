// Pinta los iconos [data-icon] de la página (antes, un <script type="module"> inline que la CSP bloquea).
import { icono } from "/assets/icons.js";

document.querySelectorAll("[data-icon]").forEach((el) => {
  el.innerHTML = icono(el.dataset.icon, Number(el.dataset.iconSize || 20));
});
