// Probar la web sin cuenta: la demo con la oposición del enlace y los
// artículos de examen que se contestan en la propia página.
const { test, expect } = require("@playwright/test");

const ARTICULO = "/blog/examen-gace-2025/";
const PREGUNTA = { pregunta: "¿Cuál?", opciones: { A: "una", B: "dos", C: "tres", D: "cuatro" }, respuesta_correcta: "A", explicacion: "Porque sí." };

async function simular(page) {
  const pedidas = [];
  const contadas = [];
  await page.route("**/demo/test-oficial*", (r) => {
    pedidas.push(new URL(r.request().url()).searchParams.get("oposicion"));
    return r.fulfill({ json: { test: Array(5).fill(PREGUNTA) } });
  });
  await page.route("**/demo/contador", (r) => {
    if (r.request().method() === "POST") contadas.push(r.request().postDataJSON());
    return r.fulfill({ status: 204, headers: { "access-control-allow-origin": "*", "access-control-allow-headers": "*" } });
  });
  return { pedidas, contadas };
}

for (const [url, esperada] of [
  ["/demo/", "AGE"], ["/demo/?oposicion=GACE", "GACE"], ["/demo/?oposicion=AUXILIO_JUDICIAL", "AUXILIO_JUDICIAL"],
  ["/demo/?oposicion=METRO", "AGE"], ["/demo/?oposicion=nada", "AGE"],
]) {
  test(`${url} empieza con ${esperada}`, async ({ page }) => {
    const { pedidas } = await simular(page);
    await page.goto(url);
    await expect(page.locator(".pregunta-en-negrita")).toBeVisible();
    expect(pedidas).toEqual([esperada]);
    await expect(page.locator("#demo-oposicion")).toHaveValue(esperada);
  });
}

test("la demo cuenta el inicio al contestar, no al abrir la página", async ({ page }) => {
  const { contadas } = await simular(page);
  await page.goto("/demo/?oposicion=GESTION_PROCESAL");
  await expect(page.locator(".pregunta-en-negrita")).toBeVisible();
  expect(contadas).toEqual([]);
  await page.locator(".opcion-respuesta").first().click();
  await expect.poll(() => contadas).toEqual([{ origen: "demo", paso: "empezada", oposicion: "GESTION_PROCESAL" }]);
});

test("un artículo de examen se contesta y da el resultado", async ({ page }) => {
  const { contadas } = await simular(page);
  await page.goto(ARTICULO);
  const preguntas = page.locator(".examen-pregunta");
  await expect(preguntas).toHaveCount(15);
  await expect(page.locator(".examen-opcion--correcta")).toHaveCount(0);
  await expect(page.locator(".examen-explicacion:visible")).toHaveCount(0);

  const correctas = await page.evaluate(async () => {
    const html = await (await fetch(location.pathname)).text();
    const doc = new DOMParser().parseFromString(html, "text/html");
    return [...doc.querySelectorAll(".examen-pregunta")].map((p) => [...p.querySelectorAll(".examen-opcion")].findIndex((o) => o.matches(".examen-opcion--correcta")));
  });
  // La primera, mal y con el teclado; el resto, bien.
  const fallo = (correctas[0] + 1) % 4;
  await preguntas.nth(0).locator("button.examen-opcion").nth(fallo).focus();
  await page.keyboard.press("Enter");
  await expect(preguntas.nth(0).locator(".examen-veredicto")).toHaveText(`No es esa. La correcta es la ${"ABCD"[correctas[0]]}.`);
  await expect(preguntas.nth(0).locator(".examen-explicacion")).toHaveAttribute("open", "");
  await expect(preguntas.nth(0).locator(".examen-opcion--fallada")).toHaveCount(1);
  for (let i = 1; i < 15; i++) await preguntas.nth(i).locator("button.examen-opcion").nth(correctas[i]).click();
  await expect(preguntas.nth(14).locator(".examen-veredicto")).toHaveText("¡Correcta!");
  const resultado = page.locator(".examen-interactivo-resultado");
  await expect(resultado).toContainText("Has acertado 14 de 15");
  await expect(resultado.getByRole("link", { name: /Probar 5 preguntas más/ })).toHaveAttribute("href", "/demo/?oposicion=GACE");
  await expect.poll(() => contadas.map((c) => c.paso)).toEqual(["empezada", "terminada"]);

  await resultado.getByRole("link", { name: "Crear cuenta gratis" }).click();
  await expect(page).toHaveURL(/\/login\/\?modo=registro/);
  expect(await page.evaluate(() => localStorage.getItem("age_oposicion_interes"))).toBe("GACE");
});

test("quien solo quiere leer ve todas las respuestas con un clic", async ({ page }) => {
  await simular(page);
  await page.goto(ARTICULO);
  await page.getByRole("button", { name: "Ver todas las respuestas" }).click();
  await expect(page.locator(".examen-opcion--correcta")).toHaveCount(15);
  await expect(page.locator(".examen-explicacion:visible")).toHaveCount(15);
});

test("sin JavaScript el artículo conserva las respuestas y las explicaciones", async ({ browser }) => {
  const contexto = await browser.newContext({ javaScriptEnabled: false, baseURL: "http://localhost:8123" });
  const page = await contexto.newPage();
  await page.goto(ARTICULO);
  await expect(page.locator(".examen-opcion--correcta")).toHaveCount(15);
  await contexto.close();
});

for (const url of [ARTICULO, "/blog/examen-administrativo-estado-2025/", "/blog/examen-auxiliar-administrativo-2025/", "/demo/?oposicion=GACE", "/oposicion-gace/", "/oposicion-gestion-procesal/"]) {
  test(`${url} no desborda en móvil`, async ({ page }) => {
    await simular(page);
    await page.setViewportSize({ width: 360, height: 740 });
    await page.goto(url);
    await page.waitForLoadState("load");
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  });
}
