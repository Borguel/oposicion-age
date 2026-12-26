import { escaparHtml, urlSegura } from "/assets/escapar.js";
import { idToken, marcarContenidoListo } from "/assets/auth.js";
import { BACKEND_URL } from "/assets/firebase-config.js";
import { mostrarErrorGlobal } from "/assets/notificaciones.js";
import { icono } from "/assets/icons.js";
import { mostrarConfirmacion } from "/assets/dialogo.js";

const TIPO_INFO = {
  personalizado: { iconoHtml: icono("lapiz", 28), label: "Personalizado" },
  oficial: { iconoHtml: icono("edificio", 28), label: "Oficial" },
  psicotecnico: { iconoHtml: icono("cerebro", 28), label: "Psicotécnico" },
  repetido: { iconoHtml: icono("repetir", 28), label: "Repetido" },
  falladas: { iconoHtml: icono("cruz", 28), label: "Preguntas falladas" },
  favoritas: { iconoHtml: icono("estrella", 28), label: "Preguntas favoritas" },
  test_pdf: { iconoHtml: icono("subir", 28), label: "Desde un PDF" },
};

const PAGINA_POR_TIPO = {
  personalizado: "/test-personalizado/",
  oficial: "/test-oficial/",
  psicotecnico: "/test-psicotecnico/",
  repetido: "/repetir-test/",
  falladas: "/preguntas-falladas/",
  favoritas: "/preguntas-favoritas/",
};

document.querySelectorAll("[data-icon]").forEach((el) => {
  el.innerHTML = icono(el.dataset.icon, Number(el.dataset.iconSize || 24));
});

let tests = [];
let temasPorId = new Map();
let filtroEstado = "";

function tipoInfo(tipo) {
  return TIPO_INFO[tipo] || { iconoHtml: icono("matraz", 28), label: tipo || "Test" };
}

function formatearFecha(iso) {
  if (!iso) return "";
  try {
    return new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" }).format(new Date(iso));
  } catch (e) {
    return "";
  }
}

// Los títulos de tema oficiales pueden ser largos; se acortan para que la
// tarjeta no se estire, igual que ya se hace en la tabla de resultados.
function acortarTitulo(titulo, maxLength = 42) {
  if (!titulo || titulo.length <= maxLength) return titulo || "";
  return titulo.slice(0, maxLength - 1).trim() + "…";
}

function pillsTemas(temaIds, testId) {
  if (!temaIds || !temaIds.length) return "";
  const pills = temaIds.map((id) => {
    const titulo = temasPorId.get(id) || id;
    return `<span class="age-pill">${escaparHtml(acortarTitulo(titulo))}</span>`;
  }).join("");
  return `
    <button type="button" class="test-card-temas-toggle" data-toggle-temas="${escaparHtml(testId)}">
      <span>${icono("libros", 16)} ${temaIds.length} tema${temaIds.length !== 1 ? "s" : ""}</span>
      <span class="test-card-temas-caret">▾</span>
    </button>
    <div class="test-card-temas hidden" id="temas-${escaparHtml(testId)}">${pills}</div>
  `;
}

function tarjetaTest(t) {
  const info = tipoInfo(t.tipo);
  // pagina_origen es el dato preciso que cada página de test ya guarda al
  // autoguardar el progreso (la ruta exacta desde la que se generó); se usa
  // como fuente principal en vez del mapa PAGINA_POR_TIPO (que no cubre
  // todos los tipos, p. ej. "test_pdf") para no desincronizarse de nuevo.
  const pagina = urlSegura(t.pagina_origen || PAGINA_POR_TIPO[t.tipo] || "/test-generator/");
  const idSeguro = escaparHtml(t.id);
  const partes = [`${t.num_preguntas || 0} pregunta${(t.num_preguntas || 0) !== 1 ? "s" : ""}`];
  if (t.fecha) partes.push(formatearFecha(t.fecha));

  let bloqueEstado;
  let acciones;
  if (t.estado === "en_progreso") {
    const vistas = (t.indice_actual || 0) + 1;
    bloqueEstado = `<span class="age-pill age-pill-primary">${icono("reloj", 16)} En progreso — pregunta ${vistas}/${t.num_preguntas || "?"}</span>`;
    acciones = `
      <a class="age-btn age-btn-primary" href="${pagina}?resume=${idSeguro}">Continuar</a>
      <button type="button" class="age-btn age-btn-danger" data-borrar-test="${idSeguro}">Eliminar</button>
    `;
  } else {
    const aprobado = t.resultado === "aprobado";
    // Bug real (25/08/2026, auditoría): porcentaje_acierto solo cuenta
    // sobre las preguntas RESPONDIDAS (aciertos/(aciertos+fallos)), pero
    // Aprobado/Suspendido sale de la nota oficial, que sí incluye los
    // blancos en el total (ver utils.calcular_resultado_test). Con muchas
    // preguntas en blanco los dos números podían contradecirse en la misma
    // tarjeta (p. ej. "100% acierto" junto a "Suspendido"). Se aclara la
    // etiqueta cuando hay blancos, en vez de dejar el número suelto sin
    // contexto -- no se cambia el propio %, que sigue siendo un dato útil
    // en sí mismo (cuánto se acierta de lo que sí se responde).
    const etiquetaAcierto = t.blancos ? `${t.porcentaje_acierto ?? 0}% acierto (de las respondidas)` : `${t.porcentaje_acierto ?? 0}% acierto`;
    bloqueEstado = `
      <span class="age-pill ${aprobado ? "age-pill-success" : "age-pill-danger"}">${aprobado ? `${icono("check", 16)} Aprobado` : `${icono("cruz", 16)} Suspendido`}</span>
      <span class="age-pill">${etiquetaAcierto}</span>
    `;
    acciones = `
      <a class="age-btn age-btn-outline" href="/repetir-test/?repetir=${idSeguro}">Repetir</a>
      <a class="age-btn age-btn-success" href="/mis-tests/resultado/?id=${idSeguro}">Ver resultados</a>
      <button type="button" class="age-btn age-btn-danger" data-borrar-test="${idSeguro}">Eliminar</button>
    `;
  }

  return `
    <div class="test-card" data-id="${idSeguro}">
      <div class="test-card-header">
        <div class="test-card-icon">${info.iconoHtml}</div>
        <div>
          <p class="test-card-titulo">${escaparHtml(info.label)}</p>
          <p class="test-card-meta">${partes.join(" · ")}</p>
        </div>
      </div>
      <div class="test-card-estado">${bloqueEstado}</div>
      ${pillsTemas(t.temas, t.id)}
      <div class="test-card-acciones">${acciones}</div>
    </div>
  `;
}

function renderizar() {
  const tipoFiltro = document.getElementById("filtro-tipo").value;
  const resultadoFiltro = document.getElementById("filtro-resultado").value;

  const filtrados = tests.filter((t) => {
    if (filtroEstado && (t.estado || "finalizado") !== filtroEstado) return false;
    if (tipoFiltro && t.tipo !== tipoFiltro) return false;
    if (resultadoFiltro && t.resultado !== resultadoFiltro) return false;
    return true;
  });

  const lista = document.getElementById("tests-lista");
  const sinResultados = document.getElementById("tests-sin-resultados");
  if (filtrados.length === 0) {
    lista.innerHTML = "";
    sinResultados.classList.remove("hidden");
    return;
  }
  sinResultados.classList.add("hidden");
  lista.innerHTML = filtrados.map(tarjetaTest).join("");

  lista.querySelectorAll("[data-toggle-temas]").forEach((boton) => {
    boton.addEventListener("click", () => {
      const contenedor = document.getElementById(`temas-${boton.dataset.toggleTemas}`);
      contenedor.classList.toggle("hidden");
      boton.classList.toggle("open", !contenedor.classList.contains("hidden"));
    });
  });

  lista.querySelectorAll("[data-borrar-test]").forEach((boton) => {
    boton.addEventListener("click", () => borrarTest(boton.dataset.borrarTest, boton));
  });
}

async function borrarTest(testId, boton) {
  const test = tests.find((t) => t.id === testId);
  const mensaje = test && test.estado === "en_progreso"
    ? "¿Seguro que quieres eliminar este test a medias? No podrás recuperarlo."
    : "¿Seguro que quieres eliminar este test y su resultado? No podrás recuperarlo.";
  if (!(await mostrarConfirmacion({ mensaje, textoAceptar: "Eliminar", peligro: true }))) return;

  boton.disabled = true;
  try {
    const token = await idToken();
    const res = await fetch(`${BACKEND_URL}/mi-test/${encodeURIComponent(testId)}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` }
    });
    if (!res.ok) throw new Error("No se pudo eliminar el test.");
    tests = tests.filter((t) => t.id !== testId);
    if (tests.length === 0) {
      document.getElementById("tests-contenido").classList.add("hidden");
      document.getElementById("tests-vacio").classList.remove("hidden");
      return;
    }
    renderizar();
  } catch (e) {
    mostrarErrorGlobal(e.message || "No se pudo eliminar el test.");
    boton.disabled = false;
  }
}

// Solo se usa para pintar el título de cada tema en las pills de las
// tarjetas (pillsTemas) -- el filtro por tema se quitó de esta página, se
// filtra por tipo y resultado en su lugar.
async function cargarTemas(oposicion, token) {
  try {
    const res = await fetch(`${BACKEND_URL}/temas-disponibles?oposicion=${encodeURIComponent(oposicion)}`, { headers: { Authorization: `Bearer ${token}` } });
    const datos = await res.json();
    const temas = datos.temas || [];
    temasPorId = new Map(temas.map((t) => [t.id, t.titulo]));
  } catch (e) {
    console.error("No se pudieron cargar los temas:", e);
  }
}

async function cargarTests(oposicion, token) {
  const res = await fetch(`${BACKEND_URL}/mis-tests?oposicion=${encodeURIComponent(oposicion)}`, { headers: { Authorization: `Bearer ${token}` } });
  if (!res.ok) throw new Error("No se pudieron cargar tus tests.");
  const datos = await res.json();
  tests = datos.tests || [];
}

async function inicializar() {
  const token = await idToken();
  if (!token) {
    window.location.href = "/login/?next=" + encodeURIComponent(window.location.pathname);
    return;
  }
  const { protegerPagina } = await import("/assets/plan.js");
  if (!(await protegerPagina("basico"))) {
    marcarContenidoListo();
    return;
  }

  try {
    const { obtenerOposicionActual } = await import("/assets/oposicion.js");
    const oposicion = obtenerOposicionActual();

    await Promise.all([cargarTemas(oposicion, token), cargarTests(oposicion, token)]);
    document.getElementById("tests-cargando").classList.add("hidden");

    if (tests.length === 0) {
      document.getElementById("tests-vacio").classList.remove("hidden");
      return;
    }

    document.getElementById("tests-contenido").classList.remove("hidden");

    document.querySelectorAll(".tests-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll(".tests-tab").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        filtroEstado = tab.dataset.estado;
        renderizar();
      });
    });
    document.getElementById("filtro-tipo").addEventListener("change", renderizar);
    document.getElementById("filtro-resultado").addEventListener("change", renderizar);

    renderizar();
  } catch (e) {
    document.getElementById("tests-cargando").textContent = e.message || "No se pudieron cargar tus tests.";
  } finally {
    marcarContenidoListo();
  }
}

inicializar();
