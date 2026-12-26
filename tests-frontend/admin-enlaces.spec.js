// Enlaces directos a una sección del panel admin (/admin/#avisos-oficiales...), los que abre el widget del móvil.
// Igual que admin-oposicion.spec.js: auth.js se sustituye por un stub y el backend se mockea con page.route().
const { test, expect } = require("@playwright/test");

const authStub = (permisos) => `
export const auth = {};
export function esAdmin() { return true; }
export function esperarUsuario() { return Promise.resolve({ email: "admin@example.com" }); }
export const contenidoListo = Promise.resolve();
export function marcarContenidoListo() {}
export function obtenerAuthHeaders() { return Promise.resolve({ Authorization: "Bearer fake-token" }); }
export function obtenerPermisos() { return Promise.resolve(${JSON.stringify(permisos)}); }
`;

async function abrir(page, hash, permisos = { admin: true, permisos: [] }) {
  await page.route("**/assets/auth.js", (route) =>
    route.fulfill({ contentType: "application/javascript", body: authStub(permisos) }));
  await page.route("**/admin/api/**", (route) => route.fulfill({ contentType: "application/json", body: "{}" }));
  await page.goto(`/admin/${hash}`);
}

for (const [hash, panel, activo] of [
  ["#avisos-oficiales", "boe", "#boe-vista-avisos.activo"],
  ["#soporte", "reportes", "#r-vista-soporte.active, #r-vista-soporte.activo, #r-vista-soporte[aria-pressed=true]"],
  ["#reportes", "reportes", "#r-vista-preguntas.active, #r-vista-preguntas.activo, #r-vista-preguntas[aria-pressed=true]"],
  ["#usuarios", "usuarios", "#panel-usuarios"],
]) {
  test(`${hash} abre directamente su sección`, async ({ page }) => {
    await abrir(page, hash);
    await expect(page.locator(`#panel-${panel}`)).toBeVisible();
    await expect(page.locator("#panel-dashboard")).toBeHidden();
    await expect(page.locator(activo).first()).toBeVisible();
  });
}

test("un enlace desconocido o sin enlace abre el Dashboard", async ({ page }) => {
  for (const hash of ["", "#constructor", "#nada"]) {
    await abrir(page, hash);
    await expect(page.locator("#panel-dashboard")).toBeVisible();
    await page.goto("about:blank");
  }
});

test("un enlace a una sección sin permiso no la abre", async ({ page }) => {
  await abrir(page, "#usuarios", { admin: false, permisos: ["reportes"] });
  await expect(page.locator("#panel-usuarios")).toBeHidden();
});
