// Selector «Gestionando» del panel admin: sin oposición por defecto, grupos
// plegables (Administración del Estado / Justicia) y Justicia seleccionable.
// Igual que admin-actividad.spec.js: auth.js se sustituye por un stub y el
// backend se mockea con page.route().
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

async function prepararAdmin(page) {
  const peticiones = [];
  await page.route("**/assets/auth.js", (route) =>
    route.fulfill({ contentType: "application/javascript", body: AUTH_STUB }));
  await page.route("**/admin/api/**", (route) => {
    const url = route.request().url();
    peticiones.push(url);
    if (url.includes("/admin/api/temario/")) {
      return route.fulfill({ contentType: "application/json", body: JSON.stringify({ bloques: [] }) });
    }
    return route.fulfill({ contentType: "application/json", body: "{}" });
  });
  return peticiones;
}

test("el selector arranca sin oposición y el Temario pide elegirla", async ({ page }) => {
  const peticiones = await prepararAdmin(page);
  await page.goto("/admin/");
  await page.evaluate(() => document.querySelector('[data-tab="temario"]')?.click());
  await expect(page.locator("#admin-oppicker-txt")).toHaveText("Elegir oposición");
  await expect(page.locator("#panel-temario")).toContainText("Elige una oposición");
  expect(peticiones.some((u) => u.includes("/admin/api/temario/"))).toBe(false);
});

test("se puede elegir una oposición de Justicia dentro de su grupo", async ({ page }) => {
  const peticiones = await prepararAdmin(page);
  await page.goto("/admin/");
  await page.evaluate(() => document.querySelector('[data-tab="temario"]')?.click());
  const grupos = page.locator("#panel-temario .admin-opgrupo");
  await expect(grupos).toHaveCount(3);
  const justicia = grupos.filter({ hasText: "Justicia" });
  await expect(justicia).not.toHaveAttribute("open", "");
  await justicia.locator("summary").click();
  await justicia.locator('[data-admin-op="GESTION_PROCESAL"]').click();
  await expect(page.locator("#admin-oppicker-txt")).toHaveText("Gestión Procesal");
  await expect.poll(() => peticiones.some((u) => u.includes("/admin/api/temario/GESTION_PROCESAL"))).toBe(true);
});

test("el desplegable de la cabecera lista los grupos y cierra con Escape", async ({ page }) => {
  await prepararAdmin(page);
  await page.goto("/admin/");
  await page.locator("#admin-oppicker-btn").click();
  await expect(page.locator("#admin-oppicker-panel")).toBeVisible();
  await expect(page.locator("#admin-oppicker-panel .admin-opgrupo summary")).toHaveText(["Administración del Estado", "Justicia", "Otras"]);
  await page.keyboard.press("Escape");
  await expect(page.locator("#admin-oppicker-panel")).toBeHidden();
});

test("en móvil el selector cabe sin desbordar la página", async ({ page }) => {
  await prepararAdmin(page);
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/admin/");
  await page.locator("#admin-oppicker-btn").click();
  const ancho = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, vp: window.innerWidth }));
  expect(ancho.doc).toBeLessThanOrEqual(ancho.vp);
});
