// Test Oficial: preguntas reales de exámenes de convocatorias anteriores;
// el tema es un filtro opcional (sin marcar ninguno = todos los temas).
// Misma lógica de generación/toma de test/resultados que las demás
// páginas de test (ver /test-generator/, /test-personalizado/),
// separada en su propia página para no mezclar el
// selector de tipo de test con el propio formulario de generación.
import { icono } from "/assets/icons.js";
import { marcarContenidoListo } from "/assets/auth.js";
import { activarAtajosTeclado } from "/assets/atajos-test.js";

activarAtajosTeclado();

const TIPO_TEST = "oficial";
const ENDPOINT_GENERAR = "/generar-test-oficial";
const REQUIERE_TEMA = false;

async function obtenerAuthHeaders() {
      const { obtenerAuthHeaders: fn } = await import("/assets/auth.js");
      return fn();
    }

    let preguntas = [];
    let indicePreguntaActual = 0;
    let respuestasUsuario = [];
    // Preguntas marcadas con la banderita "revisar más tarde" y preguntas ya
    // visitadas en esta sesión (para distinguir en el navegador el gris de
    // "no visitada" del rojo de "visitada pero sin responder").
    let marcadasRevision = [];
    let marcadasDuda = [];
    let visitadas = [];
    let tiempoInicio;
    let intervaloTemporizador;
    let tiempoLimite = null;
    let intervaloCronometro = null;
    let listaTemasGlobal = [];
    let aciertos = 0;
    let fallos = 0;
    let sinResponder = 0;
    let porcentaje = 0;
    let tiempoTotalAsignado = 0;
    // Base de segundos ya transcurridos al reanudar un test SIN cronómetro
    // (se suma al tiempo real transcurrido en esta sesión del navegador para
    // que el contador siga sumando en vez de reiniciarse a 00:00).
    let tiempoTranscurridoBase = 0;
    // Textos de las preguntas ya marcadas como favoritas por el usuario en
    // esta oposición, cargados una vez al empezar/reanudar el test para
    // poder pintar la estrella ya activada sin una petición por pregunta.
    let oposicionActual = "";
    let textosFavoritas = new Set();
    let botonFavoritaHTML = () => "";
    let activarBotonFavorita = () => {};

    function tiempoTranscurridoActual() {
      if (tiempoLimite !== null) return tiempoTotalAsignado - tiempoLimite;
      return tiempoTranscurridoBase + Math.floor((Date.now() - tiempoInicio) / 1000);
    }

    document.addEventListener("DOMContentLoaded", function() {
      document.getElementById('modo_cronometrado').addEventListener('change', function() {
        document.getElementById('tiempo_cronometro').style.display = this.checked ? 'flex' : 'none';
      });
    });

    async function guardarTestAutomaticamente() {
      const contenido = preguntas;
      const respuestas = respuestasUsuario;
      const temas = Array.from(document.querySelectorAll('input[name="tema"]:checked')).map(el => el.value);
      const tiempo = tiempoTranscurridoActual();
      const metadatos = { tipo: TIPO_TEST, tiempo, temas };
      const { testIdEnCurso, limpiarSeguimiento } = await import("/assets/test-progreso.js");
      try {
        const authHeaders = await obtenerAuthHeaders();
        if (!authHeaders) return;
        const { obtenerOposicionActual } = await import("/assets/oposicion.js");
        const oposicion = obtenerOposicionActual();
        const res = await fetch("https://oposicion-age.onrender.com/guardar-test", {
          method: "POST",
          headers: {"Content-Type": "application/json", ...authHeaders},
          // Se manda el mismo test_id que se usó para autoguardar el
          // progreso mientras se hacía: así el documento "en_progreso" se
          // sobrescribe con el resultado final en vez de quedar duplicado.
          body: JSON.stringify({ contenido, respuestas, metadatos, oposicion, test_id: testIdEnCurso(), marcadas_duda: marcadasDuda })
        });
        const datos = await res.json();
        if (!res.ok) {
          Swal.fire("Error al guardar", datos.error || "No se pudo guardar el test.", "error");
        } else {
          limpiarSeguimiento();
        }
      } catch (e) {
        console.error("Error al guardar test:", e);
      }
    }

    async function cargarTemas() {
      const contenedor = document.getElementById("lista-temas");
      contenedor.innerHTML = "<p>Cargando temas...</p>";
      try {
        const authHeaders = await obtenerAuthHeaders();
        if (!authHeaders) return;
        const { obtenerOposicionActual } = await import("/assets/oposicion.js");
        const oposicion = obtenerOposicionActual();
        const res = await fetch(`https://oposicion-age.onrender.com/temas-disponibles?oposicion=${encodeURIComponent(oposicion)}`, { headers: authHeaders });
        const datos = await res.json();
        listaTemasGlobal = datos.temas || [];
        if (listaTemasGlobal.length === 0) {
          contenedor.innerHTML = "<p>No hay temas disponibles.</p>";
          return;
        }
        // Si se llega desde el enlace "repasar tema flojo" de estadísticas
        // (?temas=id1,id2), se marcan esos temas para que el usuario solo
        // tenga que pulsar "Generar test".
        const temasPreseleccionados = new Set(
          (new URLSearchParams(window.location.search).get("temas") || "")
            .split(",").map(t => t.trim()).filter(Boolean)
        );
        const { renderizarSelectorTemas } = await import("/assets/temas-selector.js");
        await renderizarSelectorTemas(contenedor, listaTemasGlobal, temasPreseleccionados);
      } catch (err) {
        // Bug real (24/08/2026): sin ningún botón de reintento, el selector
        // de temas se quedaba roto para siempre -- la única forma de
        // recuperarse era recargar la página entera a mano.
        contenedor.innerHTML = `
          <p>Error al cargar temas: ${escaparHtml(err.message)}</p>
          <button type="button" class="btn btn-primary" id="btn-reintentar-temas">Reintentar</button>
        `;
        document.getElementById('btn-reintentar-temas').addEventListener('click', () => cargarTemas());
        console.error(err);
      }
    }

    // true en cuanto el test ha arrancado (formulario, simulacro o
    // reanudación) -- los tres inicializadores de abajo (simulacro, reparto
    // realista, psicotécnicas) hacen un fetch a /oposiciones-disponibles que
    // puede tardar (el backend en Render tiene arranque en frío), así que si
    // el usuario ya empezó el test con el formulario a medida ANTES de que
    // esa respuesta llegue, no deben mostrar sus tarjetas/notas a destiempo
    // por encima del test ya en marcha.
    let testYaIniciado = false;

    // Oculta todo el bloque de selección previo (tarjeta de simulacro,
    // separador "o bien", filtro de psicotécnicas y formulario a medida) al
    // arrancar un test, sea por el botón de simulacro, por el formulario a
    // medida o al reanudar uno guardado -- antes solo se ocultaba
    // "tarjeta-formulario", así que si se empezaba por el simulacro (u otro
    // camino) el resto de tarjetas se quedaban visibles encima del test ya
    // en marcha.
    function ocultarSelectorTestOficial() {
      testYaIniciado = true;
      document.getElementById('tarjeta-formulario').style.display = "none";
      const tarjetaSimulacro = document.getElementById('tarjeta-simulacro');
      if (tarjetaSimulacro) tarjetaSimulacro.style.display = "none";
      const separador = document.getElementById('separador-o');
      if (separador) separador.style.display = "none";
      const filtroPsicotecnicas = document.getElementById('filtro-psicotecnicas');
      if (filtroPsicotecnicas) filtroPsicotecnicas.style.display = "none";
    }

    // Los tres inicializadores de abajo (simulacro, reparto realista,
    // psicotécnicas) necesitan la misma info de /oposiciones-disponibles --
    // antes cada uno hacía su propio fetch, así que cada carga de página
    // disparaba 3 peticiones idénticas en paralelo. Se memoiza en una única
    // promesa compartida para que solo se pida una vez por carga de página
    // (el backend ya cachea el resultado por su cuenta, ver
    // utils.calcular_pesos_reales_por_bloque/tiene_preguntas_psicotecnicas,
    // pero triplicar la petición en el mismo instante seguía siendo
    // desperdicio).
    const promesasInfoOposicion = new Map(); // una por oposición: el selector de la cabecera permite cambiarla
    async function obtenerInfoOposicionActual() {
      const { obtenerOposicionActual } = await import("/assets/oposicion.js");
      const oposicionActualId = obtenerOposicionActual();
      if (!promesasInfoOposicion.has(oposicionActualId)) {
        promesasInfoOposicion.set(oposicionActualId,
          fetch(`https://oposicion-age.onrender.com/oposiciones-disponibles?datos_de=${encodeURIComponent(oposicionActualId)}`).then((res) => res.json()));
      }
      const datos = await promesasInfoOposicion.get(oposicionActualId);
      return (datos.oposiciones || []).find((o) => o.id === oposicionActualId);
    }

    // "Simulacro oficial" de un clic: precarga el número real de preguntas
    // (y, cuando se conoce, el tiempo real) de la 1ª parte del examen
    // oficial de la oposición actual (ver oposiciones.py, datos verificados
    // contra el BOE) y lanza el test directamente, en vez de que el usuario
    // tenga que teclear a mano cuántas preguntas y cuánto tiempo simula un
    // examen real.
    async function iniciarBotonSimulacroOficial() {
      const tarjeta = document.getElementById("tarjeta-simulacro");
      const boton = document.getElementById("btn-simulacro-oficial");
      const descripcion = document.getElementById("simulacro-descripcion");
      const separador = document.getElementById("separador-o");
      if (!tarjeta || !boton) return;
      // La tarjeta empieza VISIBLE en estado "cargando" (ver el HTML) --
      // si al final no aplica (esta oposición no tiene simulacro
      // verificado, el usuario ya empezó el test por otro lado, o falla la
      // petición) se oculta del todo en vez de dejarla pulsando para
      // siempre.
      const ocultar = () => {
        tarjeta.style.display = "none";
        if (separador) separador.style.display = "none";
      };
      try {
        const infoOposicion = await obtenerInfoOposicionActual();
        const simulacro = infoOposicion && infoOposicion.simulacro_oficial;
        if (!simulacro) { ocultar(); return; } // sin datos verificados para esta oposición -- no se ofrece
        if (testYaIniciado) { ocultar(); return; } // el usuario ya empezó el test por otro camino mientras se esperaba esta respuesta
        if (descripcion) {
          descripcion.textContent = simulacro.minutos
            ? `Genera un examen con el mismo formato del examen real: ${simulacro.num_preguntas} preguntas en ${simulacro.minutos} minutos.`
            : `Genera un examen con el mismo número de preguntas del examen real: ${simulacro.num_preguntas} preguntas.`;
        }
        tarjeta.classList.remove("cargando");
        boton.disabled = false;
        boton.textContent = "Empezar simulacro";
        boton.addEventListener("click", () => {
          document.getElementById("num_preguntas").value = simulacro.num_preguntas;
          if (simulacro.minutos) {
            document.getElementById("modo_cronometrado").checked = true;
            document.getElementById("minutos_cronometro").value = simulacro.minutos;
            document.getElementById("tiempo_cronometro").style.display = "flex";
          }
          document.getElementById("form-generar-test").requestSubmit();
        });
      } catch (e) {
        console.error("No se pudo cargar el formato del simulacro oficial:", e);
        ocultar();
      }
    }

    // Si la oposición actual todavía no tiene ningún examen oficial cargado
    // (ver utils.calcular_pesos_reales_por_bloque), el reparto "realista" no
    // tiene con qué calcularse -- se deshabilita la opción con una nota
    // explicando por qué, en vez de dejar que el usuario la elija y no
    // note ninguna diferencia.
    async function iniciarSelectorRepartoRealista() {
      try {
        const infoOposicion = await obtenerInfoOposicionActual();
        if (infoOposicion && infoOposicion.tiene_pesos_reales) return;
        if (testYaIniciado) return; // el usuario ya empezó el test por otro camino mientras se esperaba esta respuesta

        const radioRealista = document.getElementById("opcion-reparto-realista");
        if (!radioRealista) return;
        radioRealista.disabled = true;
        radioRealista.closest(".reparto-opcion")?.classList.add("reparto-opcion-deshabilitada");
        const nota = document.getElementById("reparto-nota-sin-datos");
        if (nota) nota.style.display = "block";
      } catch (e) {
        console.error("No se pudo comprobar si hay datos para el reparto realista:", e);
      }
    }

    // Solo algunas oposiciones (hoy, Auxiliar) tienen preguntas psicotécnicas
    // en su examen oficial (ver utils.tiene_preguntas_psicotecnicas) -- el
    // checkbox para excluirlas solo se muestra si la oposición actual tiene
    // alguna cargada, igual que iniciarSelectorRepartoRealista con el reparto.
    async function iniciarSelectorPsicotecnicas() {
      try {
        const infoOposicion = await obtenerInfoOposicionActual();
        if (testYaIniciado) return; // el usuario ya empezó el test por otro camino mientras se esperaba esta respuesta
        const bloque = document.getElementById("filtro-psicotecnicas");
        if (bloque && infoOposicion && infoOposicion.tiene_psicotecnicas) {
          bloque.style.display = "block";
        }
      } catch (e) {
        console.error("No se pudo comprobar si hay preguntas psicotécnicas:", e);
      }
    }

    // tiempoRestanteReanudado: si se pasa (al reanudar un test cronometrado
    // guardado), se usa como tiempoLimite inicial en vez de recalcularlo
    // desde el campo "minutos_cronometro" del formulario (que al reanudar no
    // tiene por qué reflejar lo que se eligió la vez anterior) -- así el
    // cronómetro continúa en pausa desde donde se dejó, no se reinicia.
    // tiempoTranscurridoReanudado: equivalente para un test SIN cronómetro,
    // para que el contador de tiempo transcurrido siga sumando en vez de
    // volver a 00:00 al reanudar.
    function iniciarTemporizador(tiempoRestanteReanudado, tiempoTranscurridoReanudado) {
      tiempoInicio = Date.now();
      const elTemporizador = document.getElementById("temporizador");
      const elTexto = document.getElementById("temporizador-texto");
      elTemporizador.style.display = "flex";
      const botonToggle = document.getElementById("btn-toggle-temporizador");
      botonToggle.onclick = () => elTemporizador.classList.toggle("temporizador-oculto");
      if (document.getElementById('modo_cronometrado').checked) {
        if (tiempoRestanteReanudado == null) {
          const minutos = parseInt(document.getElementById('minutos_cronometro').value) || 60;
          tiempoLimite = minutos * 60;
          tiempoTotalAsignado = tiempoLimite;
        } else {
          tiempoLimite = tiempoRestanteReanudado;
          // tiempoTotalAsignado ya lo fija quien llama (restaurado del guardado)
        }
        // En los tests oficiales se oculta la barra verde de tiempo (queda
        // solo la azul de progreso de preguntas); el cronómetro en sí y su
        // texto de cuenta atrás siguen funcionando igual.
        if (TIPO_TEST !== "oficial") {
          document.getElementById("barra-progreso-tiempo").style.display = "block";
        }
        elTexto.innerHTML = `${icono("reloj", 16)} Tiempo restante: <span class="pulse">${formatearTiempo(tiempoLimite)}</span>`;
        elTemporizador.classList.toggle("temporizador-urgente", tiempoLimite <= 300);
        intervaloTemporizador = setInterval(() => {
          tiempoLimite--;
          if (tiempoLimite <= 0) {
            clearInterval(intervaloTemporizador);
            Swal.fire({
              title: '¡Tiempo terminado!',
              text: 'Se ha finalizado el test automáticamente.',
              icon: 'warning',
              confirmButtonText: 'Ver resultados'
            }).then(() => {
              mostrarResultados();
            });
            return;
          }
          elTexto.innerHTML = `${icono("reloj", 16)} Tiempo restante: <span class="pulse">${formatearTiempo(tiempoLimite)}</span>`;
          // Últimos 5 minutos: aviso rojo con parpadeo suave (antes no había
          // ningún estado de urgencia real, solo un tono azul que no cambiaba
          // nada visualmente hasta el último minuto).
          elTemporizador.classList.toggle("temporizador-urgente", tiempoLimite <= 300);
          const porcentajeTiempo = ((tiempoTotalAsignado - tiempoLimite) / tiempoTotalAsignado) * 100;
          document.getElementById("progreso-tiempo").style.width = `${porcentajeTiempo}%`;
          const elTextoProgresoTiempo = document.getElementById("texto-progreso-tiempo");
          if (elTextoProgresoTiempo) elTextoProgresoTiempo.textContent = `${Math.round(porcentajeTiempo)}%`;
          // Autoguardado de progreso cada ~10s reales de cronómetro (no en
          // cada tick, para no saturar el backend).
          if (tiempoLimite % 10 === 0) {
            import("/assets/test-progreso.js").then(({ autoguardarProgreso }) => {
              autoguardarProgreso({
                respuestas_usuario: respuestasUsuario,
                marcadas_revision: marcadasRevision,
                marcadas_duda: marcadasDuda,
                indice_actual: indicePreguntaActual,
                tiempo_restante_segundos: tiempoLimite
              });
            });
          }
        }, 1000);
      } else {
        tiempoTranscurridoBase = tiempoTranscurridoReanudado || 0;
        elTexto.innerHTML = `${icono("reloj", 16)} Tiempo: ${formatearTiempo(tiempoTranscurridoBase)}`;
        intervaloTemporizador = setInterval(() => {
          const transcurrido = tiempoTranscurridoActual();
          elTexto.innerHTML = `${icono("reloj", 16)} Tiempo: ${formatearTiempo(transcurrido)}`;
          if (transcurrido % 10 === 0) {
            import("/assets/test-progreso.js").then(({ autoguardarProgreso }) => {
              autoguardarProgreso({
                respuestas_usuario: respuestasUsuario,
                marcadas_revision: marcadasRevision,
                marcadas_duda: marcadasDuda,
                indice_actual: indicePreguntaActual,
                tiempo_transcurrido_segundos: transcurrido
              });
            });
          }
        }, 1000);
      }
    }

    function formatearTiempo(segundos) {
      const m = String(Math.floor(segundos / 60)).padStart(2, '0');
      const s = String(segundos % 60).padStart(2, '0');
      return `${m}:${s}`;
    }

    document.getElementById("form-generar-test").addEventListener("submit", async function(e) {
      e.preventDefault();
      document.getElementById("barra-progreso-tiempo").style.display = "none";
      const num_preguntas = parseInt(document.getElementById("num_preguntas").value);
      const temas = Array.from(document.querySelectorAll('input[name="tema"]:checked')).map(el => el.value);
      const modoRepartoElegido = document.querySelector('input[name="modo_reparto"]:checked')?.value || "equitativo";
      const excluirPsicotecnicas = document.getElementById("excluir_psicotecnicas")?.checked || false;
      if (REQUIERE_TEMA && temas.length === 0) {
        Swal.fire({
          icon: "warning",
          title: "Selecciona un tema",
          text: "Debes elegir al menos un tema para continuar.",
          confirmButtonText: "Entendido"
        });
        return;
      }
      ocultarSelectorTestOficial();
      document.getElementById("contenedor-test").style.display = "block";
      document.getElementById("contenedor-test").innerHTML = `
        <div class="carga-generando">
          <p id="mensaje-carga" role="status" aria-live="polite">Obteniendo preguntas...</p>
          <div class="barra-indeterminada"><div class="barra-indeterminada-fill"></div></div>
        </div>
      `;
      const mensajes = [
        "Obteniendo preguntas...",
        "Generando opciones...",
        "Validando contenido...",
        "Preparando tu test..."
      ];
      let indiceMensaje = 0;
      const intervalCarga = setInterval(() => {
        indiceMensaje = (indiceMensaje + 1) % mensajes.length;
        const elMensaje = document.getElementById("mensaje-carga");
        if (elMensaje) elMensaje.textContent = mensajes[indiceMensaje];
      }, 2200);
      try {
        const authHeaders = await obtenerAuthHeaders();
        if (!authHeaders) { clearInterval(intervalCarga); return; }
        const { obtenerOposicionActual } = await import("/assets/oposicion.js");
        const oposicion = obtenerOposicionActual();
        const res = await fetch("https://oposicion-age.onrender.com" + ENDPOINT_GENERAR, {
          method: "POST",
          headers: {"Content-Type": "application/json", ...authHeaders},
          body: JSON.stringify({ temas, num_preguntas, oposicion, modo_reparto: modoRepartoElegido, excluir_psicotecnicas: excluirPsicotecnicas })
        });
        clearInterval(intervalCarga);
        if (res.status === 403) {
          const datosError = await res.json();
          document.getElementById('contenedor-test').innerHTML = `
            <p>${datosError.error === "Requiere plan superior" ? `Este tipo de test requiere el plan <strong>${datosError.plan_requerido}</strong>.` : "No tienes acceso a esta función."}</p>
            <a class="btn btn-primary" href="/planes/">Ver planes</a>
          `;
          return;
        }
        if (res.status === 429) {
          const datosError = await res.json();
          document.getElementById('contenedor-test').innerHTML = `
            <p class="icono-inline">${icono("arena", 18)} ${datosError.error || "Has alcanzado el límite de uso de esta herramienta por ahora."}</p>
            <a class="btn btn-primary" href="/planes/">Ver planes</a>
          `;
          return;
        }
        const datos = await res.json();
        preguntas = datos.test || [];
        if (preguntas.length === 0) {
          // datos.mensaje viene del backend (p. ej. "Todavía no hay preguntas
          // oficiales cargadas para esta oposición") -- antes se descartaba y
          // se mostraba siempre el mismo texto genérico, que además confundía
          // ese caso normal con un error real del servidor. Mismo patrón que
          // ya usan test-psicotecnico/preguntas-falladas/preguntas-favoritas.
          document.getElementById('contenedor-test').innerHTML = `
            <p>${datos.mensaje || "No se han recibido preguntas."}</p>
            <button type="button" class="btn btn-primary" id="btn-volver-a-intentar">Volver a intentar</button>
          `;
          document.getElementById('btn-volver-a-intentar').addEventListener('click', () => location.reload());
          return;
        }
        preguntas.forEach(p => {
          if (!p.tema_id && temas.length > 0) {
            p.tema_id = temas[Math.floor(Math.random() * temas.length)];
          }
        });
        respuestasUsuario = Array(preguntas.length).fill(null);
        marcadasRevision = Array(preguntas.length).fill(false);
        marcadasDuda = Array(preguntas.length).fill(false);
        visitadas = Array(preguntas.length).fill(false);
        indicePreguntaActual = 0;
        oposicionActual = oposicion;
        const favoritasApi = await import("/assets/favoritas.js");
        botonFavoritaHTML = favoritasApi.botonFavoritaHTML;
        activarBotonFavorita = favoritasApi.activarBotonFavorita;
        textosFavoritas = await favoritasApi.cargarTextosFavoritas(oposicion);

        const modoCronometrado = document.getElementById('modo_cronometrado').checked;
        const minutosCronometro = parseInt(document.getElementById('minutos_cronometro').value) || 60;
        const { generarTestId, guardarContenidoInicial, activarGuardadoAlSalir } = await import("/assets/test-progreso.js");
        generarTestId();
        guardarContenidoInicial({
          oposicion, tipo: TIPO_TEST, temas,
          contenido: preguntas,
          respuestas_usuario: respuestasUsuario,
          marcadas_revision: marcadasRevision,
          marcadas_duda: marcadasDuda,
          indice_actual: indicePreguntaActual,
          modo_cronometrado: modoCronometrado,
          tiempo_restante_segundos: modoCronometrado ? minutosCronometro * 60 : null,
          tiempo_total_asignado_segundos: modoCronometrado ? minutosCronometro * 60 : null,
          pagina_origen: "/test-oficial/"
        });
        activarGuardadoAlSalir(() => ({
          respuestas_usuario: respuestasUsuario,
          marcadas_revision: marcadasRevision,
          marcadas_duda: marcadasDuda,
          indice_actual: indicePreguntaActual,
          modo_cronometrado: tiempoLimite !== null,
          tiempo_restante_segundos: tiempoLimite,
          tiempo_transcurrido_segundos: tiempoTranscurridoActual()
        }));

        iniciarTemporizador();
        document.getElementById("navegador-preguntas").style.display = "flex";
        mostrarPregunta(indicePreguntaActual);
        import("/assets/onboarding-tour.js").then(({ mostrarTourTest }) => mostrarTourTest());
      } catch (error) {
        clearInterval(intervalCarga);
        const contenedorTest = document.getElementById('contenedor-test');
        contenedorTest.innerHTML = `
          <p>Error al generar el test: ${escaparHtml(error.message)}</p>
          <button type="button" class="btn btn-primary" id="btn-volver-a-intentar">Volver a intentar</button>
        `;
        document.getElementById('btn-volver-a-intentar').addEventListener('click', () => location.reload());
        console.error(error);
      }
    });

    function actualizarNavegadorPreguntas() {
      const contenedor = document.getElementById("navegador-preguntas");
      if (!contenedor) return;
      import("/assets/navegador-preguntas.js").then(({ renderizarNavegadorPreguntas }) => {
        renderizarNavegadorPreguntas(contenedor, {
          total: preguntas.length,
          respuestasUsuario,
          visitadas,
          marcadasRevision,
          indiceActual: indicePreguntaActual,
          onSaltar: (idx) => mostrarPregunta(idx)
        });
      });
    }

    async function mostrarPregunta(i) {
      // El texto de la pregunta/opciones viene generado por IA -- se escapa
      // antes de inyectarlo en innerHTML (mismo motivo y misma función que ya
      // usa la pantalla de resultados, ver assets/resultados-test.js).
      const { escaparHtml } = await import("/assets/resultados-test.js");
      indicePreguntaActual = i;
      visitadas[i] = true;
      actualizarNavegadorPreguntas();
      const p = preguntas[i];
      let textoPregunta = escaparHtml(p.pregunta.replace(/^\s*\d+\s*[\.\)]\s*/, ""));
      let html = `<form id="form-pregunta">
        <div class="pregunta-en-negrita">
          <span>${i + 1}. ${textoPregunta}</span>
          <div class="pregunta-acciones-header">
            ${botonFavoritaHTML(textosFavoritas.has(p.pregunta))}
            <button type="button" id="btn-marcar-revision" class="btn-marcar-revision${marcadasRevision[i] ? " activa" : ""} icono-inline" aria-label="Marcar para revisión" title="Marcar esta pregunta para revisarla antes de terminar el test (queda resaltada en el mapa de preguntas)">${icono("marcador", 16)}</button>
            <button type="button" id="btn-marcar-duda" class="btn-marcar-duda${marcadasDuda[i] ? " activa" : ""} icono-inline" aria-label="Marcar como duda" title="Marcar esta pregunta como duda: al terminar el test verás la nota contándola y sin contarla">${icono("pregunta", 16)}</button>
          </div>
        </div>`;
      for (const letra in p.opciones) {
        const opcion = escaparHtml(p.opciones[letra]);
        const checked = respuestasUsuario[i] === letra ? "checked" : "";
        html += `
          <label class="opcion-respuesta">
            <input type="radio" name="respuesta" value="${escaparHtml(letra)}" ${checked}>
            <span class="opcion-letra">${escaparHtml(letra)}</span>
            <span class="opcion-texto">${opcion}</span>
          </label>`;
      }
      html += `
        <div class="botones-navegacion-test">
          ${i > 0 ? '<button type="button" id="btn-anterior" class="age-btn age-btn-outline">← Anterior</button>' : ''}
          <button type="submit" class="age-btn age-btn-primary">
            ${i + 1 < preguntas.length ? 'Siguiente →' : 'Finalizar test'}
          </button>
        </div>
      </form>`;
      document.getElementById("contenedor-test").innerHTML = html;
      const bloquePregunta = document.querySelector("#form-pregunta .pregunta-en-negrita");
      if (bloquePregunta) {
        bloquePregunta.dataset.respuestaCorrecta = p.respuesta_correcta || "";
        bloquePregunta.dataset.explicacion = p.explicacion || "";
      }
      activarBotonFavorita(document.getElementById("contenedor-test"), p, oposicionActual, textosFavoritas);
      document.getElementById("btn-marcar-revision").addEventListener("click", function() {
        marcadasRevision[i] = !marcadasRevision[i];
        this.classList.toggle("activa", marcadasRevision[i]);
        actualizarNavegadorPreguntas();
        import("/assets/test-progreso.js").then(({ autoguardarProgreso }) => {
          autoguardarProgreso({
            respuestas_usuario: respuestasUsuario,
            marcadas_revision: marcadasRevision,
            marcadas_duda: marcadasDuda,
            indice_actual: i
          });
        });
      });
      document.getElementById("btn-marcar-duda").addEventListener("click", function() {
        if (!marcadasDuda[i] && (respuestasUsuario[i] === null || respuestasUsuario[i] === undefined)) {
          Swal.fire({ icon: "info", title: "Responde antes de marcarla", text: "Debes contestar esta pregunta antes de poder marcarla como duda." });
          return;
        }
        marcadasDuda[i] = !marcadasDuda[i];
        this.classList.toggle("activa", marcadasDuda[i]);
        import("/assets/test-progreso.js").then(({ autoguardarProgreso }) => {
          autoguardarProgreso({
            respuestas_usuario: respuestasUsuario,
            marcadas_revision: marcadasRevision,
            marcadas_duda: marcadasDuda,
            indice_actual: i
          });
        });
      });
      document.querySelectorAll('input[name="respuesta"]').forEach((radio) => {
        radio.addEventListener("click", function() {
          // Si la opción pulsada ya era la marcada, un segundo clic la
          // desmarca y deja la pregunta en blanco -- más intuitivo que un
          // botón "Desmarcar" aparte para quien se equivoca al elegir.
          if (respuestasUsuario[i] === this.value) {
            this.checked = false;
            respuestasUsuario[i] = null;
          } else {
            respuestasUsuario[i] = this.value;
          }
          actualizarNavegadorPreguntas();
        });
      });
      const botonGuardarSalir = document.getElementById("btn-guardar-salir");
      botonGuardarSalir.style.display = "block";
      botonGuardarSalir.disabled = false;
      botonGuardarSalir.innerHTML = `${icono("guardar", 16)} Guardar y salir`;
      botonGuardarSalir.onclick = async function() {
        const boton = this;
        boton.disabled = true;
        boton.textContent = "Guardando…";
        const { guardarProgresoInmediato } = await import("/assets/test-progreso.js");
        try {
          await guardarProgresoInmediato({
            respuestas_usuario: respuestasUsuario,
            marcadas_revision: marcadasRevision,
            marcadas_duda: marcadasDuda,
            indice_actual: indicePreguntaActual,
            tiempo_restante_segundos: tiempoLimite,
            tiempo_transcurrido_segundos: tiempoTranscurridoActual()
          });
          window.location.href = "/mis-tests/";
        } catch (e) {
          const { mostrarErrorGlobal } = await import("/assets/notificaciones.js");
          mostrarErrorGlobal("No se pudo guardar tu progreso. Comprueba tu conexión e inténtalo de nuevo antes de salir.");
          boton.disabled = false;
          boton.innerHTML = `${icono("guardar", 16)} Guardar y salir`;
        }
      };
      document.getElementById("btn-finalizar").style.display = "block";
      if (i > 0 && document.getElementById("btn-anterior")) {
        document.getElementById("btn-anterior").addEventListener("click", () => {
          mostrarPregunta(i - 1);
        });
      }
      document.getElementById("form-pregunta").addEventListener("submit", function(e) {
        e.preventDefault();
        const seleccion = document.querySelector('input[name="respuesta"]:checked');
        const respuestaSeleccionada = seleccion ? seleccion.value : null;
        respuestasUsuario[i] = respuestaSeleccionada;
        import("/assets/test-progreso.js").then(({ autoguardarProgreso }) => {
          autoguardarProgreso({
            respuestas_usuario: respuestasUsuario,
            marcadas_revision: marcadasRevision,
            marcadas_duda: marcadasDuda,
            indice_actual: i + 1 < preguntas.length ? i + 1 : i,
            tiempo_restante_segundos: tiempoLimite,
            tiempo_transcurrido_segundos: tiempoTranscurridoActual()
          });
        });
        if (i + 1 < preguntas.length) {
          mostrarPregunta(i + 1);
        } else {
          const sinContestar = respuestasUsuario.filter(r => r === null).length;
          const numDudasSinResolver = marcadasDuda.filter(Boolean).length;
          const avisos = [];
          if (sinContestar > 0) avisos.push(`has dejado ${sinContestar} pregunta${sinContestar > 1 ? 's' : ''} sin contestar`);
          if (numDudasSinResolver > 0) avisos.push(`has marcado ${numDudasSinResolver} pregunta${numDudasSinResolver > 1 ? 's' : ''} como duda${numDudasSinResolver > 1 ? 's' : ''}`);
          let mensaje = avisos.length
            ? avisos.join(' y ').replace(/^./, (c) => c.toUpperCase()) + '.'
            : '¿Quieres finalizar el test y ver los resultados?';
          Swal.fire({
            icon: 'question',
            title: '¿Deseas finalizar el test?',
            text: mensaje,
            showCancelButton: true,
            confirmButtonText: 'Sí, corregir',
            cancelButtonText: 'Seguir revisando',
          }).then((result) => {
            if (result.isConfirmed) {
              mostrarResultados();
            }
          });
        }
      });
    }

    let ultimasEstadisticas = null;

    async function mostrarResultados() {
      clearInterval(intervaloTemporizador);
      if (tiempoLimite !== null) clearInterval(intervaloCronometro);
      document.getElementById("temporizador").style.display = "none";
      document.getElementById("barra-progreso-tiempo").style.display = "none";
      document.getElementById("navegador-preguntas").style.display = "none";
      document.getElementById("contenedor-test").innerHTML = "";
      document.getElementById("contenedor-test").style.display = "none";
      document.getElementById("btn-finalizar").style.display = "none";
      document.getElementById("btn-guardar-salir").style.display = "none";
      const cont = document.getElementById("contenedor-resultados");
      cont.style.display = "block";

      const { renderizarResultadosTest } = await import("/assets/resultados-test.js");
      ultimasEstadisticas = renderizarResultadosTest({
        contenedor: cont,
        preguntas,
        respuestasUsuario,
        listaTemas: listaTemasGlobal,
        marcadasDuda,
        siguientePaso: true
      });
      aciertos = ultimasEstadisticas.aciertos;
      fallos = ultimasEstadisticas.fallos;
      sinResponder = ultimasEstadisticas.sinResponder;
      porcentaje = ultimasEstadisticas.porcentaje;

      const { obtenerPlan } = await import("/assets/plan.js");
      if ((await obtenerPlan()).tiene_plan_de_pago) {
        document.getElementById("btn-descargar-pdf").style.display = "block";
      }
      guardarTestAutomaticamente();
    }

    document.addEventListener("DOMContentLoaded", function() {
      const btnFinalizar = document.getElementById("btn-finalizar");
      if (!btnFinalizar) return;
      btnFinalizar.addEventListener("click", () => {
        const sinContestar = respuestasUsuario.filter(r => r === null).length;
        const numDudasSinResolver = marcadasDuda.filter(Boolean).length;
        const avisos = [];
        if (sinContestar > 0) avisos.push(`has dejado ${sinContestar} pregunta${sinContestar > 1 ? 's' : ''} sin contestar`);
        if (numDudasSinResolver > 0) avisos.push(`has marcado ${numDudasSinResolver} pregunta${numDudasSinResolver > 1 ? 's' : ''} como duda${numDudasSinResolver > 1 ? 's' : ''}`);
        let mensaje = avisos.length
          ? avisos.join(' y ').replace(/^./, (c) => c.toUpperCase()) + '.'
          : '¿Quieres finalizar el test y ver los resultados?';
        Swal.fire({
          icon: 'question',
          title: '¿Deseas finalizar el test?',
          text: mensaje,
          showCancelButton: true,
          confirmButtonText: 'Sí, corregir',
          cancelButtonText: 'Seguir revisando',
        }).then((result) => {
          if (result.isConfirmed) {
            mostrarResultados();
          }
        });
      });
    });

    document.getElementById("btn-descargar-pdf").addEventListener("click", async function() {
      const { descargarResultadosPDF } = await import("/assets/resultados-test.js");
      descargarResultadosPDF({
        preguntas,
        respuestasUsuario,
        stats: ultimasEstadisticas,
        titulo: "Resultados del Test"
      });
    });

    // Reanuda un test guardado "en_progreso" (llegado desde "Mis Tests" con
    // ?resume=<id>) exactamente donde se dejó: mismas preguntas, mismas
    // respuestas ya marcadas, misma pregunta actual y -- si era
    // cronometrado -- el cronómetro continúa desde los segundos restantes
    // guardados la última vez, no se reinicia por reloj real transcurrido.
    async function reanudarTest(resumeId) {
      const { usarTestId, cargarTestEnProgreso, activarGuardadoAlSalir } = await import("/assets/test-progreso.js");
      const guardado = await cargarTestEnProgreso(resumeId);
      if (!guardado || !guardado.contenido || !guardado.contenido.length) {
        Swal.fire({
          icon: 'error',
          title: 'No se pudo reanudar',
          text: 'No se ha encontrado ese test guardado.',
          confirmButtonText: 'Entendido'
        });
        return;
      }
      usarTestId(resumeId);
      preguntas = guardado.contenido;
      respuestasUsuario = Array.isArray(guardado.respuestas_usuario) && guardado.respuestas_usuario.length === preguntas.length
        ? guardado.respuestas_usuario
        : Array(preguntas.length).fill(null);
      marcadasRevision = Array.isArray(guardado.marcadas_revision) && guardado.marcadas_revision.length === preguntas.length
        ? guardado.marcadas_revision
        : Array(preguntas.length).fill(false);
      marcadasDuda = Array.isArray(guardado.marcadas_duda) && guardado.marcadas_duda.length === preguntas.length
        ? guardado.marcadas_duda
        : Array(preguntas.length).fill(false);
      indicePreguntaActual = guardado.indice_actual || 0;
      // No se guarda un historial de "visitadas" -- se asume que se llegó
      // hasta indice_actual avanzando en orden, así que se marcan como
      // visitadas todas las preguntas hasta ahí.
      visitadas = Array(preguntas.length).fill(false);
      for (let k = 0; k <= indicePreguntaActual && k < visitadas.length; k++) visitadas[k] = true;
      const { obtenerOposicionActual } = await import("/assets/oposicion.js");
      oposicionActual = guardado.oposicion || obtenerOposicionActual();
      const favoritasApi = await import("/assets/favoritas.js");
      botonFavoritaHTML = favoritasApi.botonFavoritaHTML;
      activarBotonFavorita = favoritasApi.activarBotonFavorita;
      textosFavoritas = await favoritasApi.cargarTextosFavoritas(oposicionActual);

      ocultarSelectorTestOficial();
      document.getElementById("contenedor-test").style.display = "block";

      if (guardado.modo_cronometrado) {
        document.getElementById('modo_cronometrado').checked = true;
        tiempoTotalAsignado = guardado.tiempo_total_asignado_segundos || guardado.tiempo_restante_segundos || 0;
        iniciarTemporizador(guardado.tiempo_restante_segundos ?? tiempoTotalAsignado);
      } else {
        iniciarTemporizador(null, guardado.tiempo_transcurrido_segundos || 0);
      }
      document.getElementById("navegador-preguntas").style.display = "flex";
      mostrarPregunta(indicePreguntaActual);
      activarGuardadoAlSalir(() => ({
        respuestas_usuario: respuestasUsuario,
        marcadas_revision: marcadasRevision,
        marcadas_duda: marcadasDuda,
        indice_actual: indicePreguntaActual,
        modo_cronometrado: tiempoLimite !== null,
        tiempo_restante_segundos: tiempoLimite,
        tiempo_transcurrido_segundos: tiempoTranscurridoActual()
      }));
    }

    // Primer test corto (?primer=1): 10 preguntas oficiales, sin cronómetro y de todos los temas, lanzado
    // directamente para que quien acaba de registrarse empiece en un clic. El aviso de arriba ofrece salir a otra
    // cosa (otro tipo de test o volver a la zona).
    function iniciarPrimerTest() {
      const aviso = document.getElementById("aviso-primer-test");
      if (aviso) aviso.hidden = false;
      document.getElementById("num_preguntas").value = 10;
      document.getElementById("modo_cronometrado").checked = false;
      document.getElementById("form-generar-test").requestSubmit();
    }

    window.addEventListener("load", async () => {
      const { protegerPagina } = await import("/assets/plan.js");
      if (!(await protegerPagina("basico"))) {
        marcarContenidoListo();
        return;
      }
      // cargarTemas() (fetch a /temas-disponibles) y los tres inicializadores
      // de abajo (fetch a /oposiciones-disponibles, memoizado en
      // obtenerInfoOposicionActual, una sola petición real compartida entre
      // los tres) se lanzan a la vez -- antes cargarTemas() se esperaba
      // entera ANTES de que empezara siquiera la petición del simulacro,
      // sumando ambas esperas en vez de solaparlas (07/08/2026).
      //
      // La página se revela en cuanto termina cargarTemas(), SIN esperar a
      // los otros tres -- llegó a probarse lo contrario (esperar también a
      // oposiciones-disponibles antes de revelar nada) y el resultado era
      // peor: si esa petición iba lenta, se notaba como "la página entera
      // tarda más", no solo el simulacro. En vez de bloquear toda la
      // página por una tarjeta, esa tarjeta empieza ya VISIBLE en estado
      // "cargando" (ver el HTML y .simulacro-card.cargando en el CSS) --
      // así nunca aparece de la nada, cargue rápido o lento, sin retrasar
      // el resto de la página.
      const promesaTemas = cargarTemas();
      iniciarBotonSimulacroOficial();
      iniciarSelectorRepartoRealista();
      iniciarSelectorPsicotecnicas();
      await promesaTemas;
      // Al reanudar un test guardado no se revela la página hasta que el
      // test ya está listo para mostrarse -- si no, se veía un parpadeo
      // del selector de tipo de test/formulario a tamaño completo antes
      // de que apareciera el test de verdad (bug real reportado con
      // capturas, 09/08/2026).
      const { idDesdeUrlResume } = await import("/assets/test-progreso.js");
      const resumeId = idDesdeUrlResume();
      if (resumeId) {
        await reanudarTest(resumeId);
      } else if (new URLSearchParams(window.location.search).get("primer") === "1") {
        iniciarPrimerTest();
      }
      marcarContenidoListo();
    });
