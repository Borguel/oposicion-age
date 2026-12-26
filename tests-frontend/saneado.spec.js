// Contenido manipulado que llega de la base de datos: ninguna pantalla debe
// ejecutarlo. Y el destino tras el login nunca sale de la propia web.
const { test, expect } = require("@playwright/test");

const EN_BLANCO = { contentType: "text/html", body: "<div id='c'></div>" };

test("escaparHtml es seguro dentro de atributos y urlSegura solo deja http(s) o rutas propias", async ({ page }) => {
  await page.route("**/prueba-saneado", (r) => r.fulfill(EN_BLANCO));
  await page.goto("/prueba-saneado");
  const r = await page.evaluate(async () => {
    const { escaparHtml, urlSegura } = await import("/assets/escapar.js");
    const c = document.getElementById("c");
    const texto = `x" onmouseover="window.__mal=1" y='<img src=x onerror=window.__mal=1>`;
    c.innerHTML = `<b title="${escaparHtml(texto)}">${escaparHtml(texto)}</b>`;
    c.firstChild.dispatchEvent(new MouseEvent("mouseover"));
    return {
      atributos: c.firstChild.getAttributeNames(), titulo: c.firstChild.title === texto, visible: c.textContent === texto,
      mal: window.__mal,
      urls: ["https://www.boe.es/a?b=1", "/avisos/", "javascript:alert(1)", "//otro.com", "/\\otro.com", "data:x", null].map(urlSegura),
    };
  });
  expect(r).toEqual({
    atributos: ["title"], titulo: true, visible: true, mal: undefined,
    urls: ["https://www.boe.es/a?b=1", "/avisos/", "#", "#", "#", "#", "#"],
  });
});

for (const [nombre, extra] of [
  ["imagen", { imagen: `x" onerror="window.__mal=1`, opciones: { A: "uno" } }],
  ["letra de opción", { opciones: { "<img src=x onerror=window.__mal=1>": "uno" } }],
  ["textos", { opciones: { A: "<img src=x onerror=window.__mal=1>" }, explicacion: "<img src=x onerror=window.__mal=1>" }],
]) {
  test(`la pantalla de resultados no ejecuta una pregunta manipulada (${nombre})`, async ({ page }) => {
    await page.route("**/prueba-saneado", (r) => r.fulfill(EN_BLANCO));
    await page.goto("/prueba-saneado");
    const r = await page.evaluate(async (extra) => {
      const m = await import("/assets/resultados-test.js");
      const contenedor = document.getElementById("c");
      m.renderizarResultadosTest({
        contenedor, preguntas: [{ pregunta: "Enunciado", respuesta_correcta: "A", ...extra }], respuestasUsuario: ["A"],
      });
      await new Promise((ok) => setTimeout(ok, 500));
      return { mal: window.__mal, pintado: contenedor.textContent.includes("Enunciado") };
    }, extra);
    expect(r).toEqual({ mal: undefined, pintado: true });
  });
}

test("el destino tras el login nunca sale de la web", async ({ page }) => {
  await page.route("**/prueba-saneado*", (r) => r.fulfill(EN_BLANCO));
  await page.goto("/prueba-saneado");
  const fuente = await (await page.request.get("/login/script.js")).text();
  const inicio = fuente.indexOf("function siguienteDestino()");
  const funcion = fuente.slice(inicio, fuente.indexOf("\n}\n", inicio) + 2);
  const destinos = await page.evaluate((funcion) => {
    const ejecutar = new Function(`${funcion}; return siguienteDestino();`);
    return ["/planes/?plan=premium&oposicion=AGE#x", "//otro.com", "/\\otro.com", "/\t/otro.com", "/.//otro.com", "https://otro.com",
      "javascript:alert(1)", ""].map((next) => {
      history.replaceState(null, "", "/prueba-saneado?next=" + encodeURIComponent(next));
      return ejecutar();
    });
  }, funcion);
  const defecto = "/zona-opositor/";
  expect(destinos).toEqual(["/planes/?plan=premium&oposicion=AGE#x", ...Array(7).fill(defecto)]);
});

test("la política de seguridad bloquea código en línea y deja cargar los servicios que usa la web", async ({ page }) => {
  await page.route(/google\.com|recaptcha|gstatic|posthog|jsdelivr|cdnjs|otro\.com/, (r) =>
    r.fulfill({ contentType: "text/javascript", body: "window.__cargados = (window.__cargados || 0) + 1;" }));
  await page.goto("/cookies/");
  const r = await page.evaluate(async () => {
    const bloqueados = [];
    document.addEventListener("securitypolicyviolation", (e) => bloqueados.push(e.blockedURI));
    const cargar = (src) => new Promise((ok) => {
      const s = document.createElement("script");
      s.src = src; s.onload = () => ok(true); s.onerror = () => ok(false);
      document.head.appendChild(s);
    });
    const cargas = [];
    for (const src of ["https://www.gstatic.com/firebasejs/10.13.0/firebase-auth.js", "https://www.google.com/recaptcha/api.js?render=x",
      "https://www.gstatic.com/recaptcha/releases/x/recaptcha__es.js", "https://apis.google.com/js/api.js?onload=x",
      "https://us-assets.i.posthog.com/static/recorder.js", "https://otro.com/x.js", "https://cdn.jsdelivr.net/npm/otro@1/x.js"]) {
      cargas.push(await cargar(src));
    }
    const c = document.createElement("div");
    c.innerHTML = "<img src='x' onerror='window.__mal=1'>";
    document.body.appendChild(c);
    await new Promise((ok) => setTimeout(ok, 400));
    return { cargas, mal: window.__mal, enLinea: bloqueados.includes("inline") };
  });
  expect(r).toEqual({ cargas: [true, true, true, true, true, false, false], mal: undefined, enLinea: true });
});
