"""Genera en BORRADOR (noindex, sin enlaces, fuera del sitemap) las guías y los artículos de blog de las
tres oposiciones de Justicia: Auxilio Judicial, Tramitación Procesal y Gestión Procesal.

  frontend/borrador-oposiciones/<slug>/index.html           guía de cada cuerpo (temario oficial, examen)
  frontend/borrador-oposiciones/blog/<slug>/index.html      artículos del blog

Fuentes (todas verificables): programa oficial de la Orden PJC/1549/2025 (BOE-A-2025-27053; en
especificaciones_temario/programa_justicia.json), estructura de los ejercicios y plantillas de los exámenes oficiales
del Ministerio de Justicia (PJC/64/2024, PJC/1437/2024, PJC/1549/2025) y el reparto por temas de sus preguntas
(datos_examenes/justicia/temas_gestion.json). No se publica ninguna cifra de plazas, sueldos ni tiempos que no
esté verificada: cuando falta, el texto remite a las bases de la convocatoria.

Al LIBERAR Justicia: mover cada carpeta a su ruta definitiva (/oposicion-<slug>/ y /blog/<slug>/), quitar el
`noindex` y el aviso de borrador, añadir canonical definitivo y enlazar desde el hub, el blog y el sitemap.

Uso:  python generar_contenido_justicia.py
"""
import collections
import html
import json
import os
import re

from especificaciones_temario import justicia_comun as c
from especificaciones_temario import titulos_cortos as tc

RAIZ = os.path.dirname(os.path.abspath(__file__))
DESTINO = os.path.join(RAIZ, "frontend", "borrador-oposiciones")
SITIO = "https://www.dominatuopo.com"
ROMANOS = ["I", "II", "III", "IV", "V", "VI"]


def e(t):
    return html.escape(t, quote=True)


# ---------------------------------------------------------------------------
# Datos de cada cuerpo
# ---------------------------------------------------------------------------
CUERPOS = {
    "gestion-procesal": {
        "clave": "GESTION", "nombre": "Gestión Procesal y Administrativa", "corto": "Gestión Procesal", "grupo": "A2",
        "lista": c.GESTION, "bloques": c.BLOQUES_GESTION, "cortos": tc.GESTION_PROCESAL,
        "titulo_req": "un título universitario de Grado (o equivalente)",
        "ejercicios": [
            ("Primer ejercicio", "Test de 100 preguntas más 4 de reserva, con respuestas A-D. Se reparten dos modelos de examen (A y B) con las mismas preguntas en distinto orden."),
            ("Segundo ejercicio", "Un caso práctico con 10 preguntas tipo test (más 2 de reserva) que se contestan con el enunciado delante."),
            ("Tercer ejercicio", "Cinco preguntas a desarrollar por escrito sobre el temario. El Tribunal publica los criterios de valoración (conocimientos y claridad de expresión)."),
        ],
        "resumen_ej": "3: test, caso práctico y desarrollo",
        "cuerpo_texto": "Es el cuerpo de gestión de la Administración de Justicia: tramita y colabora con los Letrados de la Administración de Justicia en procedimientos de mayor complejidad y asume tareas de gestión en las oficinas judiciales y fiscales.",
        "descripcion": "Guía de la oposición a Gestión Procesal y Administrativa (A2): 68 temas del programa oficial, estructura de los tres ejercicios y exámenes anteriores.",
    },
    "tramitacion-procesal": {
        "clave": "TRAMITACION", "nombre": "Tramitación Procesal y Administrativa", "corto": "Tramitación Procesal", "grupo": "C1",
        "lista": c.TRAMITACION, "bloques": c.BLOQUES_TRAMITACION, "cortos": tc.TRAMITACION_PROCESAL,
        "titulo_req": "el título de Bachiller o Técnico (o equivalente)",
        "ejercicios": [
            ("Primer ejercicio", "Test sobre el temario de Organización del Estado y Derecho procesal, con preguntas de reserva."),
            ("Segundo ejercicio", "Caso práctico con 10 preguntas tipo test sobre un único enunciado."),
            ("Tercer ejercicio", "Test de ofimática (Windows y Microsoft 365). Cada convocatoria se refiere a la versión de los programas vigente entonces."),
        ],
        "resumen_ej": "3: test, caso práctico y ofimática",
        "cuerpo_texto": "Es el cuerpo que tramita los procedimientos en juzgados, tribunales y fiscalías: el trabajo diario de la oficina judicial, entre el Letrado de la Administración de Justicia y el Auxilio Judicial.",
        "descripcion": "Guía de la oposición a Tramitación Procesal y Administrativa (C1): 37 temas del programa oficial (con ofimática), ejercicios y exámenes anteriores.",
    },
    "auxilio-judicial": {
        "clave": "AUXILIO", "nombre": "Auxilio Judicial", "corto": "Auxilio Judicial", "grupo": "C2",
        "lista": c.AUXILIO, "bloques": c.BLOQUES_AUXILIO, "cortos": tc.AUXILIO_JUDICIAL,
        "titulo_req": "el título de Graduado en Educación Secundaria Obligatoria (o equivalente)",
        "ejercicios": [
            ("Primer ejercicio", "Test sobre el temario, con preguntas de reserva."),
            ("Segundo ejercicio", "Ejercicio práctico: 40 preguntas tipo test sobre 2 casos de diligencia judicial."),
        ],
        "resumen_ej": "2: test y ejercicio práctico",
        "cuerpo_texto": "Es el cuerpo de apoyo de la oficina judicial: realiza actos de comunicación, ejecución y auxilio, y colabora en las actuaciones del juzgado, de la sala y del servicio común.",
        "descripcion": "Guía de la oposición a Auxilio Judicial (C2): 26 temas del programa oficial, ejercicios y exámenes anteriores.",
    },
}


def temas_de(slug):
    """[(bloque_num, bloque_titulo, [(numero_oficial, enunciado, corto)])]"""
    cu = CUERPOS[slug]
    enun = c.PROGRAMA[cu["clave"]]
    salida = []
    for i, (titulo, ini, fin) in enumerate(cu["bloques"], 1):
        salida.append((i, titulo, [(n, enun[n - 1], cu["cortos"][n - 1]) for n in range(ini, fin + 1)]))
    return salida


# ---------------------------------------------------------------------------
# Piezas HTML
# ---------------------------------------------------------------------------
def cabecera(titulo, descripcion, ruta, extra_ld=""):
    url = f"{SITIO}/borrador-oposiciones/{ruta}/"
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <script src="/assets/arranque.js"></script>
  <meta charset="UTF-8" />
  <meta name="robots" content="noindex, nofollow" />
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg" />
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png" />
  <link rel="manifest" href="/manifest.json" />
  <meta name="theme-color" content="#ffa633" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>BORRADOR · {e(titulo)}</title>
  <meta name="description" content="{e(descripcion)}" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{e(titulo)}" />
  <meta property="og:description" content="{e(descripcion)}" />
  <meta property="og:image" content="{SITIO}/assets/og-image.png" />
  <meta property="og:url" content="{url}" />
  <meta name="twitter:card" content="summary_large_image" />
  <link rel="canonical" href="{url}" />
  <link rel="stylesheet" href="/assets/theme.css" />
  <link rel="stylesheet" href="/assets/guia-articulo.css" />
  <link rel="stylesheet" href="/assets/avisame.css" />
  <link rel="stylesheet" href="/assets/guias.css" />
{extra_ld}</head>
<body>
  <nav class="age-nav"></nav>
  <div class="guia-wrap">
"""


def breadcrumb(items):
    elementos = ",\n".join(
        f'    {{ "@type": "ListItem", "position": {i}, "name": {json.dumps(n, ensure_ascii=False)}, "item": {json.dumps(u)} }}'
        for i, (n, u) in enumerate(items, 1))
    return (f'  <script type="application/ld+json">\n{{\n  "@context": "https://schema.org",\n  "@type": "BreadcrumbList",\n'
            f'  "itemListElement": [\n{elementos}\n  ]\n}}\n  </script>\n')


AVISO_BORRADOR = ('    <div class="guia-aviso-fuente"><span data-icon="informacion" data-icon-size="16"></span>'
                  '<span><strong>BORRADOR sin publicar.</strong> Esta página no está enlazada, no sale en el sitemap y lleva '
                  '<code>noindex</code>. La oposición sigue oculta hasta que se apruebe su lanzamiento.</span></div>\n')

PIE = """  </div>
</body>
</html>
"""


def h2(icono, texto):
    return f'    <h2><span class="guia-h2-icono" data-icon="{icono}" data-icon-size="20"></span>{e(texto)}</h2>\n'


def aviso(texto_html):
    return f'    <div class="guia-aviso-fuente"><span data-icon="informacion" data-icon-size="16"></span><span>{texto_html}</span></div>\n'


def bloques_html(slug):
    partes = ['    <div class="guia-bloques">\n']
    for num, titulo, temas in temas_de(slug):
        items = "\n".join(f"          <li>{e(enun)}</li>" for _n, enun, _c in temas)
        partes.append(
            f'''      <details class="guia-bloque">
        <summary class="guia-bloque-resumen">
          <span class="guia-bloque-num">{ROMANOS[num - 1]}</span>
          <div class="guia-bloque-cuerpo"><div class="guia-bloque-titulo">{e(titulo)}</div></div>
          <span class="guia-bloque-temas-num">{len(temas)} temas</span>
          <span class="guia-bloque-flecha">▾</span>
        </summary>
        <ol class="guia-bloque-lista" start="{temas[0][0]}">
{items}
        </ol>
      </details>
''')
    partes.append("    </div>\n")
    return "".join(partes)


def tabla(cabeceras, filas):
    th = "".join(f"<th>{e(x)}</th>" for x in cabeceras)
    tr = "".join("<tr>" + "".join(f"<td>{e(str(x))}</td>" for x in f) + "</tr>" for f in filas)
    return f'    <div class="guia-tabla-scroll"><table class="guia-tabla guia-tabla--texto"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>\n'


# ---------------------------------------------------------------------------
# Estadísticas de los exámenes ya cargados (reparto de preguntas por tema)
# ---------------------------------------------------------------------------
_BLOQ_GESTION = [(1, 5), (6, 24), (25, 68)]
GRUPOS_GESTION = [("Organización del Estado", 1, 5), ("Organización de la Administración de Justicia", 6, 16),
                  ("Proceso civil", 17, 39), ("Registro Civil", 40, 42), ("Proceso penal", 43, 56),
                  ("Contencioso-administrativo", 57, 64), ("Proceso laboral", 65, 67), ("Concurso de acreedores", 68, 68)]
CONVOCATORIAS = [("pjc_64_2024", "PJC/64/2024"), ("pjc_1437_2024", "PJC/1437/2024"), ("pjc_1549_2025", "PJC/1549/2025")]


def _numero_tema(tema_id):
    m = re.match(r"bloque_(\d+)-tema_(\d+)", tema_id)
    return _BLOQ_GESTION[int(m[1]) - 1][0] + int(m[2]) - 1


def estadisticas_gestion():
    with open(os.path.join(RAIZ, "datos_examenes", "justicia", "temas_gestion.json"), encoding="utf-8") as f:
        temas = json.load(f)
    por_grupo = {k: collections.Counter() for k, _ in CONVOCATORIAS}
    por_tema = collections.Counter()
    for clave, v in temas.items():
        conv, examen, _ej, n = clave.split("|")
        if examen != "ordinario" or int(n) > 100 or conv not in por_grupo:
            continue
        t = _numero_tema(v["tema"])
        por_tema[t] += 1
        for nombre, ini, fin in GRUPOS_GESTION:
            if ini <= t <= fin:
                por_grupo[conv][nombre] += 1
    return por_grupo, por_tema


# ---------------------------------------------------------------------------
# Guías
# ---------------------------------------------------------------------------
def guia(slug):
    cu = CUERPOS[slug]
    total = sum(len(t) for _n, _t, t in temas_de(slug))
    titulo = f"Oposición {cu['corto']} ({cu['grupo']}): temario y examen"
    ld = breadcrumb([("Inicio", f"{SITIO}/"), ("Oposiciones", f"{SITIO}/oposiciones/"), (cu["corto"], f"{SITIO}/borrador-oposiciones/{slug}/")])
    h = cabecera(titulo, cu["descripcion"], slug, ld)
    h += f'''    <p class="guia-migas"><a href="/">Inicio</a> / <a href="/oposiciones/">Oposiciones</a> / {e(cu["corto"])}</p>
    <span class="guia-hero-etiqueta">Guía de la oposición</span>
    <h1>Oposición {e(cu["nombre"])} (grupo {cu["grupo"]})</h1>
    <p class="guia-intro">
      Cómo se organiza el temario oficial de {total} temas, cómo son los ejercicios, qué ha caído en las últimas
      convocatorias y cómo preparar el examen con tests por tema y exámenes oficiales reales.
    </p>
'''
    h += AVISO_BORRADOR
    h += h2("edificio", "Qué es esta oposición")
    h += f"    <p>El Cuerpo de <strong>{e(cu['nombre'])}</strong> (grupo <strong>{cu['grupo']}</strong>) es uno de los tres cuerpos generales de la Administración de Justicia, junto con los otros dos niveles. {e(cu['cuerpo_texto'])}</p>\n"
    h += h2("lista", "Requisitos para presentarte")
    h += f'''    <div class="guia-requisitos">
      <div class="guia-requisito"><span class="guia-requisito-icono" data-icon="check" data-icon-size="14"></span><span class="guia-requisito-texto"><strong>Titulación: {e(cu["titulo_req"])}</strong>Es la que corresponde al grupo {cu["grupo"]} según el Estatuto Básico del Empleado Público (art. 76).</span></div>
      <div class="guia-requisito"><span class="guia-requisito-icono" data-icon="check" data-icon-size="14"></span><span class="guia-requisito-texto"><strong>Requisitos generales de acceso al empleo público</strong>Nacionalidad, edad mínima de 16 años, capacidad funcional y no estar separado del servicio ni inhabilitado (art. 56 del Estatuto Básico del Empleado Público).</span></div>
    </div>
'''
    h += aviso("Las bases de cada convocatoria pueden añadir requisitos o concretar titulaciones: revísalas siempre en el BOE antes de inscribirte. "
               "Todavía no hay una convocatoria vigente confirmada para esta oposición en nuestra web: te avisaremos cuando se publique.")
    h += h2("reloj", "Cómo es el examen")
    h += f"    <p>La oposición consta de <strong>{len(cu['ejercicios'])} ejercicios</strong>. Esta es la estructura según los exámenes oficiales publicados por el Ministerio de Justicia:</p>\n"
    h += tabla(["Ejercicio", "En qué consiste"], cu["ejercicios"])
    h += aviso("Tiempos, penalización por error y notas mínimas se fijan en las bases de cada convocatoria. No los damos como cifra hasta confirmarlos con la convocatoria vigente.")
    h += h2("libros", "Cómo se organiza el temario")
    nb = len(cu["bloques"])
    h += f'    <p class="guia-seccion-sub">{nb} bloques, {total} temas en total, con el enunciado literal del programa oficial (Orden PJC/1549/2025, BOE de 30 de diciembre de 2025). Despliega cada bloque para ver sus temas.</p>\n'
    h += bloques_html(slug)
    h += h2("trofeo", "Exámenes oficiales anteriores")
    if slug == "gestion-procesal":
        h += ('    <p>Hemos cargado los exámenes oficiales de las tres últimas convocatorias (PJC/64/2024, PJC/1437/2024 y PJC/1549/2025), con las preguntas anuladas '
              'por el Tribunal ya descartadas y cada pregunta clasificada por tema. Puedes practicarlos en Test Oficial y filtrar por tema.</p>\n'
              '    <p><a href="/borrador-oposiciones/blog/examenes-gestion-procesal-2024-2026-que-temas-caen/">Qué temas caen en el examen de Gestión Procesal →</a></p>\n')
    else:
        h += "    <p>Estamos preparando los exámenes oficiales anteriores de este cuerpo para practicarlos en Test Oficial, con las anuladas descartadas y cada pregunta clasificada por tema.</p>\n"
    h += h2("graduacion", "Cómo prepararla con Domina tu Opo")
    h += ('    <ul>\n      <li><strong>Temario oficial con texto del BOE</strong>, por tema, sin resúmenes de terceros.</li>\n'
          '      <li><strong>Tests por tema</strong> generados a partir de la propia ley, con explicación de cada opción.</li>\n'
          '      <li><strong>Test Oficial</strong> con las preguntas reales de convocatorias anteriores.</li>\n'
          '      <li><strong>Vigilancia del BOE</strong>: te avisamos si cambia una norma de tu temario.</li>\n    </ul>\n')
    h += '    <div class="guia-cta-fila"><a class="age-btn age-btn-primary" href="/login/">Empezar gratis</a> <a class="age-btn age-btn-outline" href="/planes/">Ver planes</a></div>\n'
    return h + PIE


# ---------------------------------------------------------------------------
# Artículos de blog
# ---------------------------------------------------------------------------
def articulo(slug, titulo, descripcion, etiqueta, intro, cuerpo_html):
    ld = breadcrumb([("Inicio", f"{SITIO}/"), ("Blog", f"{SITIO}/blog/"), (titulo, f"{SITIO}/borrador-oposiciones/blog/{slug}/")])
    h = cabecera(titulo, descripcion, f"blog/{slug}", ld)
    h += f'''    <p class="guia-migas"><a href="/">Inicio</a> / <a href="/blog/">Blog</a> / {e(titulo)}</p>
    <span class="guia-hero-etiqueta">{e(etiqueta)}</span>
    <h1>{e(titulo)}</h1>
    <p class="guia-intro">{intro}</p>
'''
    h += AVISO_BORRADOR + cuerpo_html
    h += '    <div class="guia-cta-fila"><a class="age-btn age-btn-primary" href="/login/">Empezar gratis</a> <a class="age-btn age-btn-outline" href="/borrador-oposiciones/">Ver las oposiciones</a></div>\n'
    return h + PIE


def blog_examenes_gestion():
    por_grupo, por_tema = estadisticas_gestion()
    total = {n: sum(por_grupo[k][n] for k, _ in CONVOCATORIAS) for n, _a, _b in GRUPOS_GESTION}
    suma = sum(total.values())
    filas = [(n, *[por_grupo[k][n] for k, _ in CONVOCATORIAS], total[n], f"{total[n] / suma * 100:.0f} %") for n, _a, _b in GRUPOS_GESTION]
    cortos = tc.GESTION_PROCESAL
    top = por_tema.most_common(8)
    filas_top = [(f"Tema {t}", cortos[t - 1], n) for t, n in top]
    h = h2("trofeo", "Lo esencial en 30 segundos")
    h += ('    <ul>\n'
          '      <li><strong>Cerca del 80 % del examen es Derecho procesal</strong> (temas 17 a 68). Dentro de él, el proceso civil pesa por sí solo más de un tercio de todas las preguntas y el penal, algo más de una quinta parte.</li>\n'
          '      <li><strong>El reparto es muy estable</strong> de una convocatoria a otra: apenas cambia un punto o dos entre 2024, 2025 y 2026.</li>\n'
          '      <li><strong>Hay anuladas</strong> en las tres convocatorias (entre 1 y 4 preguntas), que el Tribunal sustituye por las de reserva.</li>\n'
          '    </ul>\n')
    h += h2("lista", "Cómo es cada ejercicio")
    h += ('    <p>Los tres últimos procesos de Gestión Procesal (Órdenes PJC/64/2024, PJC/1437/2024 y PJC/1549/2025) han mantenido la misma estructura:</p>\n'
          '    <ul>\n'
          '      <li><strong>Primer ejercicio:</strong> test de 100 preguntas y 4 de reserva. Se reparten dos modelos (A y B) con las mismas preguntas en distinto orden.</li>\n'
          '      <li><strong>Segundo ejercicio:</strong> caso práctico con 10 preguntas tipo test (y 2 de reserva).</li>\n'
          '      <li><strong>Tercer ejercicio:</strong> 5 preguntas a desarrollar por escrito.</li>\n'
          '    </ul>\n'
          '    <p>Además del examen ordinario hay un examen de incidencias para quien no pudo presentarse por causa justificada (en 2024 hubo también una prueba adicional), con preguntas distintas.</p>\n')
    h += h2("grafico", "Dónde caen las preguntas del primer ejercicio")
    h += (f'    <p>Hemos clasificado por tema las {suma} preguntas del primer ejercicio ordinario de las tres convocatorias (las de reserva no cuentan). '
          'Esta es la distribución por materias:</p>\n')
    h += tabla(["Materia", "2024 (PJC/64)", "2025 (PJC/1437)", "2026 (PJC/1549)", "Total", "Peso"], filas)
    h += aviso("Clasificación propia de cada pregunta según la norma y el artículo que cita (y, si no cita ninguno, según su materia), revisada a mano. "
               "Una pregunta puede encajar en dos temas parecidos: toma las cifras como orientación, no como una estadística oficial.")
    h += h2("libros", "Los temas que más se repiten")
    h += tabla(["Tema", "Materia", "Preguntas en 3 exámenes"], filas_top)
    h += ('    <p>Lo normal es que cada tema del bloque de Derecho procesal dé entre 1 y 3 preguntas por examen, así que no conviene dejar ninguno en blanco: '
          'el juicio ordinario, el verbal, la ejecución, los recursos y el procedimiento penal abreviado son la columna vertebral.</p>\n')
    h += h2("informacion", "Preguntas anuladas y reserva")
    h += ('    <p>El Tribunal publica una plantilla provisional, recibe las alegaciones y publica la definitiva con un acuerdo que lista las preguntas anuladas. '
          'Las anuladas se sustituyen por las de reserva, que por eso son preguntas tan válidas como las demás. Estas son las de cada convocatoria:</p>\n')
    h += tabla(["Convocatoria", "Anuladas en el primer ejercicio", "Cómo se resolvió"], [
        ("PJC/64/2024", "2 (7 y 75 del modelo A)", "Sustituidas por las de reserva 101 y 102; se corrigió además la respuesta de las preguntas 34 y 76."),
        ("PJC/1437/2024", "4 (9, 79, 98 y 103 del modelo A)", "Anuladas por el Tribunal; en el tercer ejercicio se anuló también la pregunta 3 (embargos, art. 692 LEC)."),
        ("PJC/1549/2025", "1 (27 del modelo A)", "Sustituida por la pregunta de reserva 101."),
    ])
    h += h2("calendario", "Cómo usar estos datos para estudiar")
    h += ('    <ul>\n'
          '      <li><strong>Reparte tu tiempo según el peso</strong>, pero no dejes temas a cero: cada tema puede dar preguntas.</li>\n'
          '      <li><strong>Practica con exámenes reales</strong> y fíjate en cómo se redactan: casi todas las preguntas citan un artículo concreto.</li>\n'
          '      <li><strong>Repasa los plazos y las formas de las resoluciones</strong> (providencia, auto, decreto, diligencia): son un clásico.</li>\n'
          '      <li><strong>Cuidado con las preguntas anteriores a la Ley Orgánica 1/2025</strong>: hablan de juzgados que hoy son secciones de los Tribunales de Instancia.</li>\n'
          '    </ul>\n')
    h += '    <p><a href="/borrador-oposiciones/gestion-procesal/">Guía completa de Gestión Procesal →</a></p>\n'
    return articulo(
        "examenes-gestion-procesal-2024-2026-que-temas-caen",
        "Gestión Procesal: cómo son los exámenes y qué temas caen (2024-2026)",
        "Estructura de los ejercicios de Gestión Procesal y reparto por temas de las 294 preguntas del primer ejercicio en las convocatorias PJC/64/2024, PJC/1437/2024 y PJC/1549/2025.",
        "Exámenes oficiales",
        "Hemos analizado los exámenes oficiales de las tres últimas convocatorias de Gestión Procesal y Administrativa: cómo son los ejercicios, "
        "qué se anuló y, sobre todo, <strong>de qué materias salen las preguntas</strong>.", h)


def blog_diferencias():
    filas = []
    for slug, cu in CUERPOS.items():
        filas.append((cu["corto"], cu["grupo"], sum(len(t) for _n, _t, t in temas_de(slug)), len(cu["bloques"]),
                      cu["resumen_ej"]))
    h = h2("trofeo", "Lo esencial en 30 segundos")
    h += ('    <ul>\n'
          '      <li><strong>Auxilio Judicial (C2)</strong>: 26 temas y un examen más corto; es el cuerpo de entrada.</li>\n'
          '      <li><strong>Tramitación Procesal (C1)</strong>: 37 temas, de ellos 6 de ofimática, y un ejercicio de ofimática.</li>\n'
          '      <li><strong>Gestión Procesal (A2)</strong>: 68 temas y tres ejercicios, el último de desarrollo.</li>\n'
          '      <li>Los 15 primeros temas (organización del Estado y de la Administración de Justicia) son <strong>comunes a Auxilio y Tramitación</strong>, y casi todos a Gestión.</li>\n'
          '    </ul>\n')
    h += h2("lista", "Comparativa")
    h += tabla(["Cuerpo", "Grupo", "Temas", "Bloques", "Ejercicios"], filas)
    h += aviso("Temas y bloques del programa oficial de la Orden PJC/1549/2025 (BOE de 30 de diciembre de 2025). Los bloques son la agrupación que usamos en Domina tu Opo.")
    h += h2("libros", "Qué tienen en común")
    h += ('    <p>Los tres cuerpos comparten la base: Constitución, igualdad, Gobierno y Administración, organización territorial, Unión Europea, Poder Judicial, '
          'la organización de los tribunales, la Carta de Derechos de los Ciudadanos ante la Justicia, la oficina judicial, el Letrado de la Administración de Justicia, '
          'los cuerpos de funcionarios y la libertad sindical. A partir de ahí se separan.</p>\n')
    h += h2("graduacion", "Qué cambia de uno a otro")
    h += ('    <ul>\n'
          '      <li><strong>Auxilio</strong> estudia el proceso a grandes rasgos: los procedimientos declarativos y de ejecución civiles, el penal, el contencioso y el laboral, y los actos de comunicación. El segundo ejercicio es práctico, sobre casos de diligencia judicial.</li>\n'
          '      <li><strong>Tramitación</strong> añade más detalle procesal (medios adecuados de solución de controversias, procesos especiales, jurisdicción voluntaria, recursos) y un bloque de ofimática con Windows, Word, Outlook e Internet.</li>\n'
          '      <li><strong>Gestión</strong> estudia cada procedimiento por separado y en profundidad, incluido el Registro Civil, el concurso de acreedores y el proceso laboral por fases. Su tercer ejercicio es escrito.</li>\n'
          '    </ul>\n')
    h += h2("informacion", "Cómo elegir")
    h += ('    <p>La titulación manda: cada cuerpo exige la del grupo al que pertenece (A2, C1 o C2). Si cumples varias, piensa en tu tiempo: '
          'el temario de Gestión es más del doble que el de Auxilio.</p>\n')
    h += '    <p><a href="/borrador-oposiciones/">Ver las tres guías →</a></p>\n'
    return articulo(
        "auxilio-tramitacion-gestion-procesal-diferencias",
        "Auxilio, Tramitación y Gestión Procesal: diferencias y cuál elegir",
        "Compara los tres cuerpos generales de la Administración de Justicia: grupo, número de temas, ejercicios y a quién le encaja cada uno.",
        "Elegir oposición",
        "Los tres cuerpos generales de Justicia comparten buena parte del temario pero no el nivel, el número de temas ni los ejercicios. "
        "Esto es lo que cambia de uno a otro, para que elijas con datos.", h)


def blog_lo_1_2025():
    h = h2("trofeo", "Lo esencial en 30 segundos")
    h += ('    <ul>\n'
          '      <li>La <strong>Ley Orgánica 1/2025</strong>, de medidas en materia de eficiencia del Servicio Público de Justicia, reorganiza los órganos judiciales en <strong>Tribunales de Instancia</strong>.</li>\n'
          '      <li>El programa oficial de 2025 ya habla de «Tribunales de Instancia», «Tribunal Central de Instancia» y «Secciones», y el examen de 2026 pregunta por ello.</li>\n'
          '      <li>Muchas preguntas de exámenes anteriores usan la terminología antigua (Juzgado de Primera Instancia, Juzgado de lo Mercantil…): <strong>la respuesta puede seguir siendo válida o no</strong>.</li>\n'
          '    </ul>\n')
    h += h2("edificio", "Qué es un Tribunal de Instancia")
    h += ('    <p>Según el artículo 84 de la Ley Orgánica del Poder Judicial en su redacción actual, <strong>habrá un Tribunal de Instancia en cada partido judicial, con sede en su capital, de la que tomará su nombre</strong>. '
          'Dentro de cada Tribunal de Instancia hay secciones por materias (civil, instrucción, mercantil, violencia sobre la mujer, familia…), que sustituyen a los antiguos juzgados. '
          'Esa frase se ha preguntado literalmente en un examen de 2026.</p>\n')
    h += h2("libros", "Qué lo ha cambiado en el temario")
    h += ('    <ul>\n'
          '      <li>El tema 8 del programa oficial se titula «De los Tribunales de Instancia y del Tribunal Central de Instancia».</li>\n'
          '      <li>El tema 52 de Gestión habla de la tutela judicial ante «Secciones de violencia sobre la mujer», y el 56, de la «Sección de Vigilancia Penitenciaria».</li>\n'
          '      <li>El tema 9 habla de la Justicia de Paz y de las <strong>Oficinas de Justicia en el municipio</strong> y sus agrupaciones.</li>\n'
          '      <li>El examen de 2026 pregunta también por las <strong>Secciones de Violencia contra la Infancia y la Adolescencia</strong>.</li>\n'
          '    </ul>\n')
    h += h2("informacion", "Qué hacer con los exámenes antiguos")
    h += ('    <p>Los exámenes de 2024 y 2025 se redactaron antes de que la reforma se aplicara y mencionan juzgados que hoy son secciones. '
          'En Domina tu Opo revisamos una a una las preguntas que nombran esos órganos: si la respuesta sigue siendo correcta con la ley actual, la conservamos con una nota; '
          'si el enunciado ya no tiene sentido (por ejemplo, la sede de los Juzgados de Vigilancia Penitenciaria o las Secretarías de los Juzgados de Paz), la dejamos fuera de los tests.</p>\n')
    h += aviso("Consulta siempre el texto consolidado de la ley en el BOE: el calendario de implantación de los Tribunales de Instancia es gradual y puede variar según el partido judicial.")
    h += '    <p><a href="/borrador-oposiciones/gestion-procesal/">Temario de Gestión Procesal →</a></p>\n'
    return articulo(
        "ley-organica-1-2025-tribunales-de-instancia-oposiciones-justicia",
        "Ley Orgánica 1/2025 y los Tribunales de Instancia: qué cambia para opositar a Justicia",
        "Qué son los Tribunales de Instancia, cómo aparecen en el programa oficial y el examen de 2026 y qué hacer con las preguntas anteriores a la reforma.",
        "Normativa",
        "La reforma de la organización judicial cambia nombres y estructura de los órganos que se estudian en el temario. "
        "Te explicamos qué es lo nuevo y cómo afecta a los exámenes anteriores.", h)


def blog_temario_gestion():
    h = h2("trofeo", "Lo esencial en 30 segundos")
    h += ('    <ul>\n'
          '      <li>68 temas en 3 bloques: <strong>Organización del Estado</strong> (5), <strong>Organización y funcionamiento de la Administración de Justicia</strong> (19) y <strong>Derecho procesal</strong> (44).</li>\n'
          '      <li>Programa oficial de la Orden PJC/1549/2025 (BOE de 30 de diciembre de 2025).</li>\n'
          '      <li>El Derecho procesal agrupa civil, Registro Civil, penal, contencioso-administrativo, laboral y concurso.</li>\n'
          '    </ul>\n')
    h += h2("libros", "Los 68 temas, uno a uno")
    for num, titulo, temas in temas_de("gestion-procesal"):
        h += f'    <h3>Bloque {ROMANOS[num - 1]}. {e(titulo)}</h3>\n    <ol start="{temas[0][0]}">\n'
        h += "".join(f"      <li>{e(corto)}</li>\n" for _n, _t, corto in temas)
        h += "    </ol>\n"
    h += aviso("Etiquetas cortas de los temas; el enunciado literal está en la <a href=\"/borrador-oposiciones/gestion-procesal/\">guía de Gestión Procesal</a>.")
    h += h2("graduacion", "Cómo planificarlo")
    h += ('    <p>El primer bloque se estudia rápido y da pocas preguntas; el segundo es memorístico (órganos, competencias, cuerpos); el tercero es donde se gana el examen, '
          'con alrededor de dos tercios de las preguntas. Empieza por el proceso civil: es el más largo y el que más preguntas da. '
          'Mira <a href="/borrador-oposiciones/blog/examenes-gestion-procesal-2024-2026-que-temas-caen/">qué temas caen</a> en los últimos exámenes.</p>\n')
    return articulo(
        "temario-gestion-procesal-68-temas",
        "Temario de Gestión Procesal 2026: los 68 temas por bloques",
        "Los 68 temas del programa oficial de Gestión Procesal y Administrativa (Orden PJC/1549/2025), agrupados en tres bloques.",
        "Temario",
        "El programa oficial de Gestión Procesal tiene 68 temas. Aquí los tienes agrupados por bloques, con etiquetas cortas "
        "y consejos para organizarte.", h)


def generar():
    paginas = {slug: guia(slug) for slug in CUERPOS}
    articulos = {
        "examenes-gestion-procesal-2024-2026-que-temas-caen": blog_examenes_gestion(),
        "auxilio-tramitacion-gestion-procesal-diferencias": blog_diferencias(),
        "ley-organica-1-2025-tribunales-de-instancia-oposiciones-justicia": blog_lo_1_2025(),
        "temario-gestion-procesal-68-temas": blog_temario_gestion(),
    }
    for slug, contenido in paginas.items():
        _escribir(os.path.join(DESTINO, slug, "index.html"), contenido)
    for slug, contenido in articulos.items():
        _escribir(os.path.join(DESTINO, "blog", slug, "index.html"), contenido)
    return list(paginas) + [f"blog/{s}" for s in articulos]


def _escribir(ruta, contenido):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido)


if __name__ == "__main__":
    for ruta in generar():
        print("escrito", ruta)
