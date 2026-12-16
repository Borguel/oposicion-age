// Aviso de cookies: Aceptar, Rechazar y Configurar con el mismo peso; la analítica (PostHog) solo carga si se acepta.
const { test, expect } = require("@playwright/test");


const POSTHOG = (page) => page.locator('script[src="/assets/posthog-array.js"]');

test("el aviso ofrece Rechazar, Configurar y Aceptar con el mismo aspecto", async ({ page }) => {
  await page.goto("/");
  const botones = page.locator(".age-cookies-acciones .age-cookies-btn");
  await expect(botones).toHaveText(["Rechazar", "Configurar", "Aceptar"]);
  const estilos = await botones.evaluateAll((els) => els.map((e) => {
    const c = getComputedStyle(e);
    return [c.backgroundColor, c.color, c.borderTopColor, c.fontWeight, c.minHeight].join("|");
  }));
  expect(new Set(estilos).size).toBe(1);
});

test("rechazar no carga la analítica y no vuelve a preguntar", async ({ page }) => {
  await page.goto("/");
  await page.locator("#age-cookies-rechazar").click();
  await expect(page.locator(".age-cookies-banner")).toHaveCount(0);
  expect(await page.evaluate(() => localStorage.getItem("age_cookies_aceptadas"))).toBe("0");
  await page.reload();
  await expect(page.locator(".age-cookies-banner")).toHaveCount(0);
  await expect(POSTHOG(page)).toHaveCount(0);
});

test("aceptar guarda la decisión y avisa a la analítica para que se active", async ({ page }) => {
  await page.goto("/");
  // (PostHog se inicia tras cargar el SDK de Firebase, que el sandbox de pruebas no tiene: se comprueba el evento.)
  const aviso = page.evaluate(() => new Promise((resolve) => window.addEventListener("age-cookies-aceptadas", () => resolve(true), { once: true })));
  await page.locator("#age-cookies-aceptar").click();
  expect(await aviso).toBe(true);
  expect(await page.evaluate(() => localStorage.getItem("age_cookies_aceptadas"))).toBe("1");
});

test("rechazar avisa a la analítica para que se desactive", async ({ page }) => {
  await page.goto("/");
  const aviso = page.evaluate(() => new Promise((resolve) => window.addEventListener("age-cookies-rechazadas", () => resolve(true), { once: true })));
  await page.locator("#age-cookies-rechazar").click();
  expect(await aviso).toBe(true);
});

test("configurar: la analítica viene apagada y se guarda la elección", async ({ page }) => {
  await page.goto("/");
  await page.locator("#age-cookies-configurar").click();
  const casilla = page.locator("#age-cookies-analitica");
  await expect(casilla).toBeVisible();
  await expect(casilla).not.toBeChecked();
  await page.locator("#age-cookies-guardar").click();
  expect(await page.evaluate(() => localStorage.getItem("age_cookies_aceptadas"))).toBe("0");
  await expect(POSTHOG(page)).toHaveCount(0);
});

test("«Gestionar cookies» del pie permite cambiar la decisión", async ({ page }) => {
  await page.goto("/");
  await page.locator("#age-cookies-rechazar").click();
  await page.locator("#age-footer-cookies").click();
  await expect(page.locator(".age-cookies-banner")).toBeVisible();
  await page.locator("#age-cookies-aceptar").click();
  expect(await page.evaluate(() => localStorage.getItem("age_cookies_aceptadas"))).toBe("1");
});

test("en móvil el aviso es compacto (menos de un tercio de la pantalla) y los botones caben en una fila", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/");
  const caja = await page.locator(".age-cookies-banner").boundingBox();
  expect(caja.height).toBeLessThan(800 / 3);
  const filas = await page.locator(".age-cookies-acciones .age-cookies-btn").evaluateAll((els) => new Set(els.map((e) => Math.round(e.getBoundingClientRect().top))).size);
  expect(filas).toBe(1);
});
