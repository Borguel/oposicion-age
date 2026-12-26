import { escaparHtml } from "/assets/escapar.js";
import { idToken, marcarContenidoListo } from "/assets/auth.js";
import { BACKEND_URL } from "/assets/firebase-config.js";
import { icono } from "/assets/icons.js";

// Mismos tipos e iconos que TIPO_INFO en mis-tests/script.js (el listado),
// para que el título de esta página no muestre el valor en crudo de
// "tipo" cuando se llega desde una tarjeta de un tipo que faltase aquí --
// bug real reportado: un test generado desde PDF salía como "Resultados —
// test_pdf".
const TIPO_INFO = {
  personalizado: { iconoHtml: icono("lapiz", 30), label: "Personalizado" },
  oficial: { iconoHtml: icono("edificio", 30), label: "Oficial" },
  inteligente: { iconoHtml: icono("robot", 30), label: "Inteligente IA" },
  repetido: { iconoHtml: icono("repetir", 30), label: "Repetido" },
  falladas: { iconoHtml: icono("cruz", 30), label: "Preguntas falladas" },
  favoritas: { iconoHtml: icono("estrella", 30), label: "Preguntas favoritas" },
  test_pdf: { iconoHtml: icono("subir", 30), label: "Desde un PDF" },
};

function tipoInfo(tipo) {
  return TIPO_INFO[tipo] || { iconoHtml: icono("matraz", 30), label: tipo || "Test" };
}

document.querySelectorAll("[data-icon]").forEach((el) => {
  el.innerHTML = icono(el.dataset.icon, Number(el.dataset.iconSize || 24));
});

function formatearFecha(iso) {
  if (!iso) return "";
  try {
    return new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" }).format(new Date(iso));
  } catch (e) {
    return "";
  }
}

async function cargarTemas(oposicion, token) {
  try {
    const res = await fetch(`${BACKEND_URL}/temas-disponibles?oposicion=${encodeURIComponent(oposicion)}`, { headers: { Authorization: `Bearer ${token}` } });
    const datos = await res.json();
    return (datos.temas || []).map((t) => ({ id: t.id, titulo: t.titulo }));
  } catch (e) {
    return [];
  }
}

async function inicializar() {
  const token = await idToken();
  if (!token) {
    window.location.href = "/login/?next=" + encodeURIComponent(window.location.pathname + window.location.search);
    return;
  }
  const { protegerPagina } = await import("/assets/plan.js");
  if (!(await protegerPagina("basico"))) {
    marcarContenidoListo();
    return;
  }

  const params = new URLSearchParams(window.location.search);
  const testId = params.get("id");
  if (!testId) {
    // El enlace "← Volver" de la cabecera ya permite salir de aquí, pero
    // no es evidente que forme parte de este aviso de error -- añadir el
    // enlace dentro del propio mensaje lo deja claro, igual que el resto
    // de estados vacíos ya arreglados en esta ronda.
    document.getElementById("resultado-cargando").innerHTML = `
      <p>Falta el identificador del test.</p>
      <a href="/mis-tests/" class="age-btn age-btn-outline">Ir a Mis Tests</a>
    `;
    marcarContenidoListo();
    return;
  }

  document.querySelectorAll("[data-repetir-link]").forEach((a) => {
    a.href = `/repetir-test/?repetir=${testId}`;
  });

  try {
    const { obtenerOposicionActual } = await import("/assets/oposicion.js");
    const oposicion = obtenerOposicionActual();
    const [listaTemas, res] = await Promise.all([
      cargarTemas(oposicion, token),
      fetch(`${BACKEND_URL}/mi-test/${testId}`, { headers: { Authorization: `Bearer ${token}` } })
    ]);
    const datos = await res.json();
    if (!res.ok || !datos.test) throw new Error(datos.error || "No se pudo cargar el test.");

    const test = datos.test;
    const preguntas = test.preguntas || [];
    const respuestasUsuario = preguntas.map((p) => p.respuesta_usuario ?? null);
    const marcadasDuda = preguntas.map((p) => p.marcada_duda ?? false);

    const info = tipoInfo(test.tipo);
    document.getElementById("resultado-icono").innerHTML = info.iconoHtml;
    document.getElementById("resultado-titulo").textContent = `Resultados — ${info.label}`;
    document.getElementById("resultado-fecha").textContent = formatearFecha(test.fecha);

    const { renderizarResultadosTest } = await import("/assets/resultados-test.js");
    renderizarResultadosTest({
      contenedor: document.getElementById("resultado-render"),
      preguntas,
      respuestasUsuario,
      listaTemas,
      marcadasDuda
    });

    document.getElementById("resultado-cargando").classList.add("hidden");
    document.getElementById("resultado-contenido").classList.remove("hidden");
  } catch (e) {
    document.getElementById("resultado-cargando").innerHTML = `
      <p>${escaparHtml(e.message || "No se pudieron cargar los resultados.")}</p>
      <a href="/mis-tests/" class="age-btn age-btn-outline">Ir a Mis Tests</a>
    `;
  } finally {
    marcarContenidoListo();
  }
}

inicializar();
