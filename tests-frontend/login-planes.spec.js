// Registro por defecto en /login/?modo=registro y validación visible / plan conservado en /planes/.
// auth.js se sustituye por un stub (sin Firebase) y el backend se mockea con page.route().
const { test, expect } = require("@playwright/test");

function authStub(usuario) {
  return `
export const auth = {};
export async function signIn() {}
export async function signOut() {}
export async function signUp() {}
export async function signInWithGoogle() { return {}; }
export async function recuperarContrasena() {}
export function credencialGoogleDesdeError() { return null; }
export async function vincularCredencialGoogle() {}
export async function enviarVerificacionEmail() {}
export async function idToken() { return "tok"; }
export async function esperarUsuario() { return ${usuario ? '{ email: "a@b.c", uid: "u1" }' : "null"}; }
export const contenidoListo = Promise.resolve();
export function marcarContenidoListo() {}
export async function obtenerAuthHeaders() { return {}; }
export async function esAdmin() { return false; }
export async function obtenerPermisos() { return { admin: false, permisos: [] }; }
`;
}

async function preparar(page, usuario) {
  await page.route("**/assets/auth.js", (r) => r.fulfill({ contentType: "application/javascript", body: authStub(usuario) }));
  await page.route("**/oposiciones-disponibles*", (r) => r.fulfill({ contentType: "application/json", body: JSON.stringify({ alguna_activada: false, oposiciones: [] }) }));
  await page.route("**/mi-perfil*", (r) => r.fulfill({ contentType: "application/json", body: JSON.stringify({ plan: "gratis" }) }));
  await page.route("**/crear-sesion-checkout", (r) => r.fulfill({ contentType: "application/json", body: JSON.stringify({ url: "/planes/?pago=simulado" }) }));
}

test("los botones de empezar gratis abren /login/ en «Crear cuenta»", async ({ page }) => {
  await preparar(page, false);
  await page.goto("/login/?modo=registro&next=/zona-opositor/");
  await expect(page.locator("#login-titulo")).toHaveText("Crea tu cuenta gratis");
  await expect(page.locator("#tab-signup")).toHaveClass(/active/);
  await expect(page.locator("#btn-submit")).toHaveText("Crear cuenta");
  await expect(page.locator("#login-subtitulo")).toBeVisible();
});

test("/login/ a secas sigue abriendo en «Iniciar sesión»", async ({ page }) => {
  await preparar(page, false);
  await page.goto("/login/");
  await expect(page.locator("#login-titulo")).toHaveText("Accede a tu cuenta");
  await expect(page.locator("#tab-login")).toHaveClass(/active/);
  await page.locator("#tab-signup").click();
  await expect(page.locator("#login-titulo")).toHaveText("Crea tu cuenta gratis");
});

test("las CTA de alta de la web apuntan al modo registro", async ({ page }) => {
  await page.goto("/");
  const href = await page.getByRole("link", { name: "Empezar mi prueba gratuita" }).first().getAttribute("href");
  expect(href).toContain("modo=registro");
});

test("pulsar un plan sin oposición muestra el aviso junto al selector y lleva hasta él", async ({ page }) => {
  await preparar(page, false);
  await page.setViewportSize({ width: 375, height: 700 });
  await page.goto("/planes/");
  await page.locator('[data-plan-btn="premium"]').click();
  const aviso = page.locator("#aviso-oposicion");
  await expect(aviso).toBeVisible();
  await expect(aviso).toContainText("Elige primero la oposición");
  await expect(page.locator("#selector-oposicion")).toBeVisible();
  await expect(page.locator("#selector-oposicion")).toBeInViewport();
});

test("sin sesión, elegir plan + oposición lleva a crear cuenta conservando ambos", async ({ page }) => {
  await preparar(page, false);
  await page.goto("/planes/?oposicion=GACE");
  await page.locator('[data-plan-btn="premium"]').click();
  await page.waitForURL(/\/login\//);
  const url = new URL(page.url());
  expect(url.searchParams.get("modo")).toBe("registro");
  const vuelta = new URL(url.searchParams.get("next"), "http://x");
  expect(vuelta.pathname).toBe("/planes/");
  expect(vuelta.searchParams.get("plan")).toBe("premium");
  expect(vuelta.searchParams.get("oposicion")).toBe("GACE");
});

test("al volver con ?plan= y ?oposicion= se muestra el plan elegido y se continúa con un clic", async ({ page }) => {
  await preparar(page, true);
  await page.goto("/planes/?plan=basico&oposicion=AUXILIAR");
  const caja = page.locator("#plan-elegido");
  await expect(caja).toBeVisible();
  await expect(caja).toContainText("plan Básico");
  await expect(page.locator(".plan-card-elegido")).toHaveCount(1);
  await caja.getByRole("button", { name: "Continuar al pago seguro" }).click();
  await page.waitForURL(/pago=simulado/);
});

test("un plan inválido en la URL se ignora", async ({ page }) => {
  await preparar(page, true);
  await page.goto("/planes/?plan=oro&oposicion=GACE");
  await expect(page.locator("#plan-elegido")).toBeHidden();
});

test("/planes/?oposicion=GACE llega con GACE marcada y «Elegir Básico» paga esa oposición sin pedir elegir", async ({ page }) => {
  await preparar(page, true);
  let cuerpo = null;
  await page.route("**/crear-sesion-checkout", (r) => {
    cuerpo = JSON.parse(r.request().postData() || "{}");
    return r.fulfill({ contentType: "application/json", body: JSON.stringify({ url: "/planes/?pago=simulado" }) });
  });
  await page.goto("/planes/?oposicion=GACE");
  await expect(page.locator("#selector-oposicion")).toHaveValue("GACE");
  await expect(page.locator("#selector-oposicion-actual")).toContainText("GACE");
  await expect(page.locator("#aviso-oposicion")).toBeHidden();
  await page.locator('[data-plan-btn="basico"]').click();
  await expect.poll(() => cuerpo).toEqual({ plan: "basico", oposicion: "GACE" });
});

test("los precios de /planes/ indican IVA incluido", async ({ page }) => {
  await preparar(page, false);
  await page.goto("/planes/");
  await expect(page.locator("#plan-precio-basico")).toContainText("IVA incluido");
  await expect(page.locator("#plan-precio-premium")).toContainText("IVA incluido");
});

test("al volver del pago, Mi cuenta da las gracias con un mensaje motivador y avisa de la activación", async ({ page }) => {
  await preparar(page, true);
  await page.route("**/mi-perfil*", (r) => r.fulfill({ contentType: "application/json", body: JSON.stringify({ plan: "basico", suscripciones: {} }) }));
  await page.goto("/mi-cuenta/?checkout=success&oposicion=GACE");
  const caja = page.locator("#mensaje-checkout");
  await expect(caja).toBeVisible();
  await expect(caja).toContainText("Muchas gracias por suscribirte");
  await expect(caja).toContainText("Mucho ánimo");
  await expect(caja).toContainText("unos segundos en activarse");
  await expect(caja).toContainText("correo con el resumen");
});
