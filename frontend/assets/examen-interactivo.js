// Artículos de examen resuelto: convierte las preguntas ya escritas en la
// página en preguntas que se contestan. El HTML trae la solución y la
// explicación completas (buscadores y navegadores sin JavaScript las ven);
// aquí solo se tapa la respuesta hasta que el visitante elige una opción o
// pide verlas todas.
(function () {
  const preguntas = [...document.querySelectorAll(".examen-pregunta")];
  const oposicion = document.body.dataset.examenOposicion;
  if (!preguntas.length || !oposicion) return;

  let contestadas = 0;
  let aciertos = 0;
  const resolver = []; // una función por pregunta: la deja resuelta sin puntuar

  function contar(paso) {
    import("/assets/contador-pruebas.js").then((m) => m.contarPrueba("articulo", paso, oposicion)).catch(() => {});
  }

  function crear(etiqueta, clase, texto) {
    const el = document.createElement(etiqueta);
    if (clase) el.className = clase;
    if (texto) el.textContent = texto;
    return el;
  }

  // ---- Barra de arriba ----
  const barra = crear("div", "examen-interactivo-barra");
  const marcador = crear("p", "examen-interactivo-marcador", "Pulsa una opción en cada pregunta y mira si aciertas.");
  const verTodas = crear("button", "examen-interactivo-ver", "Ver todas las respuestas");
  verTodas.type = "button";
  barra.append(marcador, verTodas);
  const inicio = document.getElementById("preguntas") || preguntas[0];
  inicio.before(barra);

  // ---- Resultado, tras la última pregunta ----
  const resultado = crear("div", "examen-interactivo-resultado");
  resultado.hidden = true;
  const titulo = crear("h2");
  const texto = crear("p");
  const botones = crear("div", "guia-cta-fila");
  const probar = crear("a", "age-btn age-btn-primary", "Probar 5 preguntas más, sin registrarte");
  probar.href = `/demo/?oposicion=${encodeURIComponent(oposicion)}`;
  const registro = crear("a", "age-btn age-btn-outline", "Crear cuenta gratis");
  registro.href = "/login/?modo=registro";
  registro.addEventListener("click", () => {
    // La zona opositor la ofrece la primera al elegir (ver zona-opositor).
    try { localStorage.setItem("age_oposicion_interes", oposicion); } catch (e) { /* sin almacenamiento */ }
  });
  botones.append(probar, registro);
  resultado.append(titulo, texto, botones);
  resultado.setAttribute("role", "status");
  preguntas[preguntas.length - 1].after(resultado);

  function actualizar() {
    marcador.textContent = contestadas
      ? `Llevas ${contestadas} de ${preguntas.length} contestadas: ${aciertos} ${aciertos === 1 ? "acierto" : "aciertos"}.`
      : "Pulsa una opción en cada pregunta y mira si aciertas.";
    if (contestadas < preguntas.length) return;
    titulo.textContent = `Has acertado ${aciertos} de ${preguntas.length}`;
    texto.textContent = "Tienes la explicación debajo de cada pregunta. ¿Seguimos con otras preguntas reales de examen?";
    resultado.hidden = false;
    verTodas.hidden = true;
    contar("terminada");
  }

  preguntas.forEach((pregunta) => {
    const correctaOriginal = pregunta.querySelector(".examen-opcion--correcta");
    if (!correctaOriginal) return;
    const explicacion = pregunta.querySelector(".examen-explicacion");
    const aviso = crear("p", "examen-veredicto");
    aviso.setAttribute("aria-live", "polite");
    let resuelta = false;
    let correcta = null;

    const opciones = [...pregunta.querySelectorAll(".examen-opcion")].map((original) => {
      const boton = crear("button", "examen-opcion examen-opcion--pulsable");
      boton.type = "button";
      boton.append(...original.childNodes);
      if (original === correctaOriginal) correcta = boton;
      original.replaceWith(boton);
      return boton;
    });
    if (explicacion) explicacion.hidden = true;
    pregunta.querySelector(".examen-opciones").after(aviso);

    function mostrar(elegida) {
      resuelta = true;
      opciones.forEach((o) => {
        o.disabled = true;
        o.classList.remove("examen-opcion--pulsable");
      });
      correcta.classList.add("examen-opcion--correcta");
      if (elegida && elegida !== correcta) elegida.classList.add("examen-opcion--fallada");
      if (explicacion) {
        explicacion.hidden = false;
        explicacion.open = Boolean(elegida);
      }
      const letra = correcta.querySelector(".examen-opcion-letra")?.textContent.replace(")", "").trim() || "";
      if (!elegida) aviso.textContent = "";
      else aviso.textContent = elegida === correcta ? "¡Correcta!" : `No es esa. La correcta es la ${letra}.`;
      aviso.classList.toggle("examen-veredicto--bien", elegida === correcta);
    }

    opciones.forEach((boton) => {
      boton.addEventListener("click", () => {
        if (resuelta) return;
        mostrar(boton);
        contestadas += 1;
        if (boton === correcta) aciertos += 1;
        if (contestadas === 1) contar("empezada");
        actualizar();
      });
    });
    resolver.push(() => { if (!resuelta) mostrar(null); });
  });

  verTodas.addEventListener("click", () => {
    resolver.forEach((f) => f());
    verTodas.hidden = true;
    marcador.textContent = "Estas son las respuestas correctas y sus explicaciones.";
  });
})();
