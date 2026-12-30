// Panel admin en el móvil: las secciones de «Usuarios» no pueden ser más anchas que la pantalla (30-12-2026: un correo
// largo junto a «En prueba (Premium)» estiraba las tarjetas y descuadraba toda la página). Datos inventados.
const { test, expect } = require("@playwright/test");

const AUTH_STUB = `
export const auth = {};
export function esAdmin() { return true; }
export function esperarUsuario() { return Promise.resolve({ email: "admin@example.com" }); }
export const contenidoListo = Promise.resolve();
export function marcarContenidoListo() {}
export function obtenerAuthHeaders() { return Promise.resolve({ Authorization: "Bearer fake-token" }); }
export function obtenerPermisos() { return Promise.resolve({ admin: true, permisos: ["temario", "reportes", "usuarios"] }); }
`;

const CORREO = "nombre.apellido.segundoapellido.muylargo@alumnos.universidad.example";
const NOMBRE = "MARIA DEL ROSARIO FERNANDEZ DE LA CONCEPCION";
const FRASE = "Una pregunta reportada con un texto largo y una referencia sin espacios https://example.com/" + "x".repeat(90);
const DATOS = {
  usuarios: { total: 2, pagina: 1, por_pagina: 20, usuarios: [
    { uid: "u1", nombre: NOMBRE, email: CORREO, en_prueba: true, plan: "gratis", oposiciones_activas: ["GACE", "AUXILIO_JUDICIAL"], uso_pct: 0 },
    { uid: "u2", email: CORREO, plan: "premium", oposiciones_activas: ["AGE"], uso_pct: 85, uso_tool: "test_personalizado", ultima_actividad: "2026-12-29" },
  ] },
  ingresos: { pagina: 1, total: 1, por_pagina: 20, resumen: { mrr: 9.99, suscripciones: 1, arpu: 9.99, por_plan: { premium: 1 }, por_estado: { activo: 1 } },
    filas: [{ uid: "u1", nombre: NOMBRE, email: CORREO, oposicion: "GACE", estado_cliente: "activo", plan: "premium", precio: 9.99 }] },
  "suscriptores-avisos": { contadores: { confirmado: 1, pendiente: 0, baja: 0 }, por_oposicion: { TRAMITACION_PROCESAL: 1 },
    suscriptores: [{ id: "s1", email: CORREO, estado: "confirmado", oposiciones: ["GESTION_PROCESAL", "TRAMITACION_PROCESAL", "AUXILIO_JUDICIAL"], fecha: "2026-12-30", origen: "/blog/convocatoria-justicia-oep-2026/" }] },
  bajas: { total: 1, por_motivo: { precio: 1 }, por_oposicion: { GACE: 1 }, comentarios_recientes: [{ motivo: "precio", oposicion: "GACE", fecha: "2026-12-30", comentario: FRASE }],
    recientes: [{ uid: "u1", nombre: NOMBRE, email: CORREO, oposicion: "GACE", motivo: "precio", fecha: "2026-12-30", efectiva: false, comentario: FRASE }] },
  reportes: { total: 1, pagina: 1, por_pagina: 20, reportes: [{ id: "r1", uid: "u1", estado: "pendiente", oposicion: "GACE", fecha: "2026-12-30", pregunta_texto: FRASE, motivo: FRASE }] },
};

for (const ancho of [320, 390]) {
  for (const seccion of ["usuarios", "ingresos", "avisos", "bajas", "reportes"]) {
    test(`${seccion} cabe en una pantalla de ${ancho} px`, async ({ page }) => {
      await page.route("**/assets/auth.js", (r) => r.fulfill({ contentType: "application/javascript", body: AUTH_STUB }));
      await page.route("**/admin/api/**", (r) => {
        const clave = new URL(r.request().url()).pathname.replace("/admin/api/", "");
        r.fulfill({ contentType: "application/json", body: JSON.stringify(DATOS[clave] || {}) });
      });
      await page.setViewportSize({ width: ancho, height: 800 });
      await page.goto("/admin/#usuarios");
      if (seccion !== "usuarios") await page.locator(`#subtab-${seccion}`).click();
      const panel = page.locator(`#panel-${seccion}`);
      await expect(panel).toContainText({ usuarios: "alumnos.universidad", ingresos: "alumnos.universidad", avisos: "Listado (1)", bajas: "Bajas recientes (1)", reportes: "Una pregunta reportada" }[seccion]);
      const salidos = await page.evaluate(() => {
        const limite = document.documentElement.clientWidth + 1;
        // Lo que va dentro de una caja con desplazamiento propio (las tablas) sí puede ser más ancho.
        const recortado = (el) => { for (let p = el.parentElement; p; p = p.parentElement) if (["auto", "scroll", "hidden"].includes(getComputedStyle(p).overflowX) && p !== document.body && p !== document.documentElement) return true; return false; };
        return [...document.querySelectorAll(".admin-content *")].filter((el) => el.getBoundingClientRect().right > limite && !recortado(el))
          .slice(0, 5).map((el) => `${el.tagName}.${el.className}`);
      });
      expect(salidos).toEqual([]);
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
    });
  }
}
