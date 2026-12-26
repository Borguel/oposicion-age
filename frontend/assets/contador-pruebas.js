// Cuenta cuánta gente prueba la web sin registrarse. Solo se manda qué se ha
// probado y de qué oposición: ni identificadores, ni respuestas, ni cookies
// (ver blueprints/test_ia.py::demo_contador). Si falla, no pasa nada.
import { BACKEND_URL } from "/assets/firebase-config.js";

const _yaContado = new Set(); // una vez por página cargada

export function contarPrueba(origen, paso, oposicion) {
  const clave = `${origen}|${paso}|${oposicion}`;
  if (_yaContado.has(clave)) return;
  _yaContado.add(clave);
  fetch(`${BACKEND_URL}/demo/contador`, {
    method: "POST",
    keepalive: true,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ origen, paso, oposicion }),
  }).catch(() => {});
}
