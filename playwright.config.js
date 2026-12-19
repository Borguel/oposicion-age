// @ts-check
const { defineConfig } = require("@playwright/test");

module.exports = defineConfig({
  testDir: "./tests-frontend",
  timeout: 30000,
  fullyParallel: true,
  webServer: {
    command: "python3 -m http.server 8123 --directory frontend",
    port: 8123,
    reuseExistingServer: !process.env.CI,
  },
  use: {
    baseURL: "http://localhost:8123",
    // Los tests nunca deben llegar al backend real (producción): una petición sin mock
    // (con "fake-token") llenaba los logs de Render de avisos. Con esta regla el navegador
    // no resuelve ese host; las rutas simuladas con page.route() siguen funcionando.
    launchOptions: {
      args: ["--host-resolver-rules=MAP oposicion-age.onrender.com ~NOTFOUND"],
      ...(process.env.PLAYWRIGHT_CHROMIUM_PATH ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH } : {}),
    },
  },
});
