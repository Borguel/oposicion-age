import { icono } from "/assets/icons.js";
import { esperarUsuario } from "/assets/auth.js";
document.querySelectorAll("[data-icon]").forEach((el) => {
  el.innerHTML = icono(el.dataset.icon, Number(el.dataset.iconSize || 24));
});

// La demo de 5 preguntas sin registrarse solo tiene sentido para quien
// todavía no tiene cuenta -- quien ya ha iniciado sesión tiene los 7
// días de prueba con Premium completo (todas las oposiciones incluidas),
// así que mostrarle también la demo anónima es ruido, no una alternativa.
// Empieza oculta en el HTML (display:none) para que a quien ya tiene
// sesión iniciada nunca le llegue a parpadear en pantalla mientras se
// resuelve la autenticación; solo se revela una vez confirmado que es
// una visita anónima.
esperarUsuario().then((usuario) => {
  if (!usuario) {
    const demo = document.querySelector(".home-hero-demo-link");
    if (demo) demo.style.display = "";
  }
});
