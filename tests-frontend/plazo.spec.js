// Cuenta atrás del plazo de inscripción (assets/plazo.js): días restantes, último día y ocultación tras el cierre.
const { test, expect } = require("@playwright/test");

async function conFecha(page, iso) {
  const instante = new Date(`${iso}T10:00:00`).getTime();
  await page.addInitScript(`{
    const base = ${instante};
    const RealDate = Date;
    const inicio = RealDate.now();
    globalThis.Date = class extends RealDate {
      constructor(...a) { if (a.length) super(...a); else super(base + (RealDate.now() - inicio)); }
      static now() { return base + (RealDate.now() - inicio); }
    };
  }`);
}

test("a 13 días del cierre muestra la cuenta atrás y la fecha", async ({ page }) => {
  await conFecha(page, "2026-12-16");
  await page.goto("/oposicion-gace/");
  const bloque = page.locator(".plazo-cuenta").first();
  await expect(bloque).toContainText("13 días");
  await expect(bloque).toContainText("29 de diciembre de 2026");
  await expect(bloque.getByRole("link", { name: "Empezar mi prueba gratuita" })).toHaveAttribute("href", /modo=registro/);
});

test("el último día lo dice y a partir del día siguiente se oculta", async ({ page }) => {
  await conFecha(page, "2026-12-29");
  await page.goto("/oposicion-gace/");
  await expect(page.locator(".plazo-cuenta").first()).toContainText("¡Hoy!");
  await expect(page.locator(".plazo-cuenta").first()).toHaveClass(/plazo-cuenta--ultimo/);
  const otra = await page.context().newPage();
  await conFecha(otra, "2026-12-30");
  await otra.goto("/oposicion-gace/");
  await expect(otra.locator(".plazo-cuenta").first()).toBeHidden();
});

test("la portada y planes también la muestran y en móvil no desborda", async ({ page }) => {
  await conFecha(page, "2026-12-20");
  await page.setViewportSize({ width: 375, height: 800 });
  for (const ruta of ["/", "/planes/"]) {
    await page.goto(ruta);
    await expect(page.locator(".plazo-cuenta").first()).toContainText("9 días");
    const ancho = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, vp: window.innerWidth }));
    expect(ancho.doc).toBeLessThanOrEqual(ancho.vp);
  }
});
