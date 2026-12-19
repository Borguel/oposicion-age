// Primeros pasos tras registrarse: primer test corto (?primer=1), tarjeta en la Zona opositor con salida
// a otras opciones y bloque «Tu siguiente paso» al terminar un test. Mismos mocks que flujos-clave.spec.js.
const { test, expect } = require("@playwright/test");

const AUTH_STUB = `
export const auth = {};
export function idToken() { return Promise.resolve("fake-token"); }
export function esperarUsuario() { return Promise.resolve({ email: "test@example.com", uid: "u1", getIdToken: () => Promise.resolve("fake-token") }); }
export function signOut() { return Promise.resolve(); }
export function obtenerAuthHeaders() { return Promise.resolve({ Authorization: "Bearer fake-token" }); }
export const contenidoListo = Promise.resolve();
export function marcarContenidoListo() {}
export async function esAdmin() { return false; }
export async function obtenerPermisos() { return { admin: false, permisos: [] }; }
`;
const json = (body) => ({ contentType: "application/json", body: JSON.stringify(body) });

async function mockBase(page) {
  await page.route("**/assets/auth.js", (r) => r.fulfill({ contentType: "application/javascript", body: AUTH_STUB }));
  await page.route("**/mi-perfil*", (r) => r.fulfill(json({ plan: "premium", subscription_status: "trialing" })));
  await page.route("**/oposiciones-disponibles*", (r) => r.fulfill(json({ oposiciones: [{ id: "AGE" }] })));
  await page.route("**/temas-disponibles*", (r) => r.fulfill(json({ temas: [] })));
  await page.route("**/preguntas-favoritas*", (r) => r.fulfill(json({ preguntas: [] })));
}

test("?primer=1 lanza solo un test oficial de 10 preguntas y muestra el aviso con salida", async ({ page }) => {
  await mockBase(page);
  await page.addInitScript(() => localStorage.setItem("age_tour_test_visto", "1"));
  let cuerpo = null;
  await page.route("**/generar-test-oficial", (r) => {
    cuerpo = r.request().postDataJSON();
    r.fulfill(json({ test: [{
      pregunta: "1. ¿Qué artículo regula la Corona?",
      opciones: { A: "Artículo 56", B: "Artículo 12", C: "Artículo 99", D: "Artículo 1" },
      respuesta_correcta: "A", explicacion: "El 56.",
    }] }));
  });
  await page.goto("/test-oficial/?primer=1");
  await expect(page.locator("#form-pregunta")).toContainText("¿Qué artículo regula la Corona?");
  expect(cuerpo.num_preguntas).toBe(10);
  expect(cuerpo.modo_cronometrado).toBeFalsy();
  await expect(page.locator("#aviso-primer-test")).toBeVisible();
  await expect(page.locator("#aviso-primer-test a", { hasText: "Elegir otro test" })).toHaveAttribute("href", "/test-generator/");
});

test("sin ?primer=1 el aviso no aparece y no se lanza ningún test solo", async ({ page }) => {
  await mockBase(page);
  let llamadas = 0;
  await page.route("**/generar-test-oficial", (r) => { llamadas += 1; r.fulfill(json({ test: [] })); });
  await page.goto("/test-oficial/");
  await expect(page.locator("#form-generar-test")).toBeVisible();
  await expect(page.locator("#aviso-primer-test")).toBeHidden();
  expect(llamadas).toBe(0);
});

test.describe("Zona opositor: tarjeta «Tu primer test»", () => {
  async function preparar(page, tests) {
    await mockBase(page);
    await page.route("**/oposiciones-disponibles*", (r) => r.fulfill(json({ alguna_activada: true, oposiciones: [{ id: "AGE" }] })));
    await page.route("**/mis-tests*", (r) => r.fulfill(json({ tests })));
    await page.route("**/mis-documentos*", (r) => r.fulfill(json({ documentos: [] })));
  }

  test("se ve con 0 tests, ofrece alternativas y «Ahora no» la oculta para siempre", async ({ page }) => {
    await preparar(page, []);
    await page.goto("/zona-opositor/");
    const tarjeta = page.locator("#zona-primer-test");
    await expect(tarjeta).toBeVisible();
    await expect(page.locator("#primer-test-empezar")).toHaveAttribute("href", "/test-oficial/?primer=1");
    await expect(page.locator("#primer-test-alternativas")).toBeHidden();
    await page.locator("#primer-test-otra-cosa").click();
    await expect(page.locator("#primer-test-alternativas")).toBeVisible();
    await expect(page.locator("#primer-test-alternativas a[href='/tu-tutor/']")).toBeVisible();
    await page.locator("#primer-test-ahora-no").click();
    await expect(tarjeta).toBeHidden();
    await page.reload();
    await expect(page.locator("#zona-oposicion-nombre")).not.toHaveText("—");
    await page.waitForTimeout(800);
    await expect(tarjeta).toBeHidden();
  });

  test("no aparece en una oposición privada (Las Rozas): no tiene exámenes oficiales y llevaría a un callejón sin salida", async ({ page }) => {
    await preparar(page, []);
    await page.route("**/oposiciones-disponibles*", (r) => r.fulfill(json({ alguna_activada: true, oposiciones: [{ id: "AUXILIAR_ROZAS" }] })));
    await page.addInitScript(() => localStorage.setItem("age_oposicion_actual", "AUXILIAR_ROZAS"));
    await page.goto("/zona-opositor/");
    await expect(page.locator("#zona-oposicion-nombre")).toContainText("Las Rozas");
    await page.waitForTimeout(800);
    await expect(page.locator("#zona-primer-test")).toBeHidden();
  });

  test("sin la tarjeta, «Lo tuyo» queda debajo de la cabecera oscura (no en negro sobre fondo oscuro)", async ({ page }) => {
    await preparar(page, [{ id: "t1", estado: "finalizado" }]);
    await page.goto("/zona-opositor/");
    await expect(page.locator("#zona-oposicion-nombre")).not.toHaveText("—");
    await page.waitForTimeout(800);
    const hero = await page.locator(".zona-hero").boundingBox();
    const titulo = await page.locator(".zona-accesos h2").first().boundingBox();
    expect(titulo.y).toBeGreaterThanOrEqual(hero.y + hero.height - 1);
  });

  test("no aparece si ya hay un test terminado", async ({ page }) => {
    await preparar(page, [{ id: "t1", estado: "finalizado" }]);
    await page.goto("/zona-opositor/");
    await expect(page.locator("#zona-nombre")).toBeAttached();
    await expect(page.locator("#zona-oposicion-nombre")).not.toHaveText("—");
    await page.waitForTimeout(800);
    await expect(page.locator("#zona-primer-test")).toBeHidden();
  });
});

test("al terminar un test aparece «Tu siguiente paso» con repaso de fallos y otras salidas", async ({ page }) => {
  await mockBase(page);
  await page.route("**/sweetalert2**", (r) => r.abort());
  await page.route("**/assets/plan.js", (r) => r.fulfill({
    contentType: "application/javascript",
    body: `export async function obtenerPlan() { return { plan: "premium", tiene_plan_de_pago: false }; }
export async function protegerPagina() { return true; }
export function ocultarBotonSiNoPaga(b) { if (b) b.style.display = "none"; }`,
  }));
  await page.route("**/generar-test-oficial", (r) => r.fulfill(json({ test: [{
    pregunta: "1. ¿Qué artículo regula la Corona?",
    opciones: { A: "Artículo 56", B: "Artículo 12", C: "Artículo 99", D: "Artículo 1" },
    respuesta_correcta: "A", explicacion: "El 56.",
  }] })));
  let guardado;
  const guardadoListo = new Promise((res) => { guardado = res; });
  await page.route("**/guardar-test", (r) => { guardado(); r.fulfill(json({ ok: true })); });
  await page.addInitScript(() => localStorage.setItem("age_tour_test_visto", "1"));
  await page.addInitScript(() => { window.Swal = { fire: () => Promise.resolve({ isConfirmed: true }) }; });

  await page.goto("/test-oficial/");
  await page.locator("#num_preguntas").fill("1");
  await page.locator("#form-generar-test button[type=submit]").click();
  await expect(page.locator("#form-pregunta")).toContainText("¿Qué artículo regula la Corona?");
  await page.locator("#btn-finalizar").click();
  await guardadoListo;

  const bloque = page.locator(".siguiente-paso-card");
  await expect(bloque).toBeVisible();
  await expect(bloque.locator("a[href='/test-generator/']")).toBeVisible();
  await expect(bloque.locator("a[href='/zona-opositor/']")).toBeVisible();
});
