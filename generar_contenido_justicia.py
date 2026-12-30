"""Genera las guías y los artículos de blog PÚBLICOS de las
tres oposiciones de Justicia: Auxilio Judicial, Tramitación Procesal y Gestión Procesal.

  frontend/oposicion-<slug>/index.html           guía de cada cuerpo (temario oficial, examen)
  frontend/blog/<slug>/index.html                artículos del blog

Fuentes (todas verificables): programa oficial de la Orden PJC/1549/2025 (BOE-A-2025-27053; en
especificaciones_temario/programa_justicia.json), estructura de los ejercicios y plantillas de los exámenes oficiales
del Ministerio de Justicia (PJC/64/2024, PJC/1437/2024, PJC/1549/2025) y el reparto por temas de sus preguntas
(datos_examenes/justicia/temas_<cuerpo>.json). Estructura de los ejercicios, tiempos, puntuaciones y plazas: texto de
las bases de la Orden PJC/1549/2025 (anexos II a V; ver docs/bases-oposiciones-justicia.md). No se publica ninguna cifra
de sueldos ni plazas que no esté verificada en el BOE.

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
from politica_seguridad_web import ETIQUETA as CSP

RAIZ = os.path.dirname(os.path.abspath(__file__))
DESTINO = os.path.join(RAIZ, "frontend")
SITIO = "https://www.dominatuopo.com"
ROMANOS = ["I", "II", "III", "IV", "V", "VI"]


# ---------------------------------------------------------------------------
# Bases oficiales (Orden PJC/1549/2025, BOE-A-2025-27053, anexos II-V) -- ver docs/bases-oposiciones-justicia.md
# ---------------------------------------------------------------------------
BASES = {
    "gestion-procesal": {"plazas": 725, "reserva": 73, "ejercicios": [
        # (nombre, preguntas, reservas, minutos, valor acierto, penalización, máximo, mínimo)
        ("Primer ejercicio (test)", 100, 4, 100, 0.60, 0.15, 60, 30),
        ("Segundo ejercicio (caso práctico)", 10, 2, 30, 1.5, 0.30, 15, 7.5),
    ]},
    "tramitacion-procesal": {"plazas": 1155, "reserva": 116, "ejercicios": [
        ("Primer ejercicio (test)", 100, 4, 100, 0.60, 0.15, 60, 30),
        ("Segundo ejercicio (caso práctico)", 10, 2, 30, 2.0, 0.50, 20, 10),
        ("Tercer ejercicio (ofimática)", 20, 4, 40, 1.0, 0.25, 20, 10),
    ]},
    "auxilio-judicial": {"plazas": 425, "reserva": 43, "ejercicios": [
        ("Primer ejercicio (test)", 100, 4, 100, 0.60, 0.15, 60, 30),
        ("Segundo ejercicio (2 casos prácticos)", 40, 2, 60, 1.0, 0.25, 40, 20),
    ]},
}
ANEXOS = {"gestion-procesal": "III", "tramitacion-procesal": "IV", "auxilio-judicial": "V"}
CITA_BASES = "Orden PJC/1549/2025, de 22 de diciembre (BOE de 30-12-2025, BOE-A-2025-27053)"

# Convocatoria vigente: Orden PJC/1411/2026 (BOE-A-2026-27553, BOE de 30-12-2026). Mismo programa y misma puntuación
# que la de 2025; cambian las plazas y el primer ejercicio dura 110 minutos (antes 100). BASES se conserva para lo que
# describe la convocatoria de 2025 y los exámenes ya celebrados.
_PLAZAS_2026 = {"gestion-procesal": (658, 66), "tramitacion-procesal": (1010, 101), "auxilio-judicial": (335, 34)}
BASES_2026 = {
    slug: {"plazas": _PLAZAS_2026[slug][0], "reserva": _PLAZAS_2026[slug][1],
           "ejercicios": [(n, p, res, 110 if n.startswith("Primer") else m, v, pe, mx, mi) for n, p, res, m, v, pe, mx, mi in b["ejercicios"]]}
    for slug, b in BASES.items()
}
CITA_BASES_2026 = "Orden PJC/1411/2026, de 21 de diciembre (BOE de 30-12-2026, BOE-A-2026-27553)"
ARTICULO_2026 = "convocatoria-justicia-oep-2026"


def cuenta_atras():
    """Cuenta atrás del plazo de la convocatoria 2026 (assets/plazo.js): se oculta sola al pasar el 29-01-2027."""
    return ('    <div class="plazo-cuenta" data-plazo-hasta="2027-01-29" data-plazo-etiqueta="Convocatoria Justicia 2026: solicitudes desde el 31 de diciembre" '
            'data-plazo-enlace="/blog/como-inscribirse-oposicion-justicia-ips-ambito-y-tasas/">Plazo de inscripción: hasta el 29 de enero de 2027 '
            '(20 días hábiles desde el BOE de 30 de diciembre de 2026; fecha calculada).</div>\n')


def _n(x):
    """Número a la española como en las bases: 0,60 · 0,15 · 1,5 · 7,5 · 60."""
    if x == int(x):
        return str(int(x))
    t = f"{x:.2f}"
    if x >= 1:
        t = t.rstrip("0")
    return t.replace(".", ",")


def min_aciertos(n, valor, pen, minimo, contestando_todo=True):
    """Aciertos mínimos para llegar a la nota mínima: sin fallos (dejando el resto en blanco) o contestando las n."""
    a = 0
    while True:
        puntos = valor * a - (pen * (n - a) if contestando_todo else 0)
        if puntos >= minimo - 1e-9:
            return a
        a += 1


def e(t):
    return html.escape(t, quote=True)


# ---------------------------------------------------------------------------
# Datos de cada cuerpo
# ---------------------------------------------------------------------------
# Clave de cada cuerpo en la app (oposiciones.py), para enlazar con /demo/.
CLAVE_DEMO = {
    "gestion-procesal": "GESTION_PROCESAL", "tramitacion-procesal": "TRAMITACION_PROCESAL", "auxilio-judicial": "AUXILIO_JUDICIAL",
}
CUERPOS = {
    "gestion-procesal": {
        "clave": "GESTION", "nombre": "Gestión Procesal y Administrativa", "corto": "Gestión Procesal", "grupo": "A2",
        "lista": c.GESTION, "bloques": c.BLOQUES_GESTION, "cortos": tc.GESTION_PROCESAL,
        "titulo_req": "un título universitario de Grado (o equivalente)",
        "ejercicios": [
            ("Primer ejercicio", "Test de 100 preguntas (más 4 de reserva) con cuatro respuestas, una correcta, sobre el programa. En los exámenes publicados se reparten dos modelos (A y B) con las mismas preguntas en distinto orden."),
            ("Segundo ejercicio", "Caso práctico con 10 preguntas tipo test (más 2 de reserva) que se contestan con el enunciado delante."),
            ("Tercer ejercicio", "Cinco preguntas de contenido procesal a desarrollar por escrito (temas 17 a 39 y 43 a 67), sin ayuda de texto. El Tribunal valora capacidad de análisis, sistemática y expresión escrita."),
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
            ("Primer ejercicio", "Test de 100 preguntas (más 4 de reserva) con cuatro respuestas sobre los temas 1 a 31 (Organización del Estado, de la Administración de Justicia y Derecho procesal)."),
            ("Segundo ejercicio", "Caso práctico con 10 preguntas tipo test (más 2 de reserva) sobre un único enunciado, referido a los temas 1 a 31."),
            ("Tercer ejercicio", "Cuestionario de 20 preguntas tipo test (más 4 de reserva) sobre Windows 11 y Microsoft 365 de escritorio (temas 32 a 37)."),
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
            ("Primer ejercicio", "Test de 100 preguntas (más 4 de reserva) con cuatro respuestas sobre el programa."),
            ("Segundo ejercicio", "Ejercicio práctico: 40 preguntas tipo test (más 2 de reserva) referidas a 2 casos prácticos de diligencia judicial."),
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
FECHA_PUBLICACION = "2026-12-14"


def titulo_seo(titulo, maximo=60):
    """Título de <title> de como mucho `maximo` caracteres (Google recorta el resto): se queda con lo anterior a «: »
    si es lo bastante largo y, si no, corta en una palabra."""
    if len(titulo) <= maximo:
        return titulo
    cabeza = titulo.split(": ")[0]
    if 25 <= len(cabeza) <= maximo:
        return cabeza
    corte = titulo[: maximo - 1].rsplit(" ", 1)[0].rstrip(" ,:;(")
    return corte + "…"


def descripcion_seo(texto, maximo=160):
    """Meta descripción de como mucho `maximo` caracteres, cortada en una palabra."""
    if len(texto) <= maximo:
        return texto
    corte = texto[: maximo - 1].rsplit(" ", 1)[0].rstrip(" ,:;(")
    return corte + "…"


# Con la convocatoria de 2026 se revisaron el 30-12-2026 todos los artículos salvo los de estos grupos.
_SIN_REVISAR_30_12 = ("sueldo-", "funciones-", "nota-de-corte-", "notas-", "concurso-", "bolsas-", "ley-organica-")


def fechas_articulo(slug):
    """(publicado, modificado) para el marcado del artículo: Google lee estas fechas."""
    publicado = "2026-12-30" if slug == ARTICULO_2026 else FECHA_PUBLICACION
    return publicado, publicado if slug.startswith(_SIN_REVISAR_30_12) else "2026-12-30"


def article_ld(slug, titulo, descripcion):
    """Marcado schema.org Article (con fecha de modificación) de un artículo del blog."""
    url = f"{SITIO}/blog/{slug}/"
    publicado, modificado = fechas_articulo(slug)
    return ('  <script type="application/ld+json">\n{\n  "@context": "https://schema.org",\n  "@type": "Article",\n'
            f'  "headline": {json.dumps(titulo, ensure_ascii=False)},\n  "description": {json.dumps(descripcion, ensure_ascii=False)},\n'
            f'  "datePublished": "{publicado}",\n  "dateModified": "{modificado}",\n  "inLanguage": "es",\n'
            f'  "mainEntityOfPage": "{url}",\n  "image": "{SITIO}/assets/og-image.png",\n'
            f'  "author": {{\n    "@type": "Organization",\n    "name": "Domina tu Opo",\n    "url": "{SITIO}/"\n  }},\n'
            f'  "publisher": {{\n    "@type": "Organization",\n    "name": "Domina tu Opo",\n    "url": "{SITIO}/"\n  }}\n}}\n  </script>\n')


def cabecera(titulo, descripcion, ruta, extra_ld=""):
    url = f"{SITIO}/{ruta}/" if ruta.startswith("blog") else f"{SITIO}/oposicion-{ruta}/"
    titulo_largo, desc_larga = titulo, descripcion
    titulo, descripcion = titulo_seo(titulo), descripcion_seo(descripcion)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <script src="/assets/arranque.js"></script>
  <meta charset="UTF-8" />
  {CSP}
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg" />
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png" />
  <link rel="manifest" href="/manifest.json" />
  <meta name="theme-color" content="#ffa633" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{e(titulo)}</title>
  <meta name="description" content="{e(descripcion)}" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{e(titulo_largo)}" />
  <meta property="og:description" content="{e(desc_larga)}" />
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


AVISO_BORRADOR = ""  # las páginas ya son públicas (14-12-2026); se mantiene el nombre por compatibilidad

# Novedades destacadas (arriba de /blog/, /blog/justicia/ y de la guía del cuerpo): lo último y más buscado, para que no quede
# enterrado entre decenas de tarjetas. La más reciente va primero. «guia» = slug del cuerpo cuya guía la muestra.
NOVEDADES = [
    {"slug": "convocatoria-justicia-oep-2026", "cuerpo": "JUSTICIA", "guia": "*",
     "fecha": "30-12-2026", "etiqueta": "Convocatoria",
     "titulo": "Convocatoria de Justicia 2026: 2.003 plazas de turno libre y cómo inscribirte",
     "resumen": "El BOE del 30 de diciembre publica la convocatoria: 658 plazas de Gestión Procesal, 1.010 de Tramitación y 335 de Auxilio Judicial, "
                "más 834 de promoción interna. Plazo hasta el 29 de enero de 2027 (calculado) y primer ejercicio de 110 minutos."},
    {"slug": "notas-gestion-procesal-pjc-1549-2025-resultados-y-nota-de-corte", "cuerpo": "GESTION", "guia": "gestion-procesal",
     "fecha": "21-12-2026", "etiqueta": "Resultados",
     "titulo": "Notas de Gestión Procesal 2026: aptos, no aptos y estado de la nota de corte",
     "resumen": "El Tribunal ha publicado las notas de los ejercicios 1 y 2: 2.223 aptos en el primero y 1.914 que superan los dos. Cifras, tramos, aspirantes por plaza, "
                "aviso del cupo de reserva y enlaces a las listas oficiales. Aún no hay nota de corte: falta el tercer ejercicio."},
    {"slug": "notas-auxilio-judicial-pjc-1549-2025-resultados-y-nota-de-corte", "cuerpo": "AUXILIO", "guia": "auxilio-judicial",
     "fecha": "18-12-2026", "etiqueta": "Resultados",
     "titulo": "Notas de Auxilio Judicial 2026: aptos, no aptos y nota de corte orientativa",
     "resumen": "El Tribunal ha publicado las notas de los ejercicios 1 y 2: 1.365 aptos en el primero y 1.057 que superan los dos. Cifras, tramos, aspirantes por plaza, "
                "nota de corte orientativa por ámbito y enlaces a las listas oficiales."},
]

# Sin estos scripts la barra superior (<nav class="age-nav">) se queda vacía:
# auth.js pinta el menú y la cuenta; iconos-pagina.js, los iconos data-icon.
PIE = """  </div>
  <script type="module" src="/assets/auth.js"></script>
  <script type="module" src="/assets/iconos-pagina.js"></script>
</body>
</html>
"""


def h2(icono, texto):
    return f'    <h2><span class="guia-h2-icono" data-icon="{icono}" data-icon-size="20"></span>{e(texto)}</h2>\n'


def avisame(oposiciones, origen, titulo=""):
    """Formulario de avisos por correo (assets/avisame.js). «oposiciones»: claves de la app separadas por comas."""
    extra = f' data-titulo="{e(titulo)}"' if titulo else ""
    return f'\n    <div data-avisame data-oposicion="{oposiciones}" data-origen="{origen}"{extra}></div>\n'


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
# Estadísticas por cuerpo (Auxilio y Tramitación; Gestión conserva su versión por compatibilidad)
# ---------------------------------------------------------------------------
GRUPOS = {
    "auxilio-judicial": [("Organización del Estado", 1, 5), ("Poder Judicial y organización de la Administración de Justicia", 6, 15),
                         ("Proceso civil", 16, 17), ("Proceso penal", 18, 18), ("Contencioso-administrativo", 19, 19),
                         ("Proceso laboral", 20, 20), ("Actos y comunicaciones procesales", 21, 24),
                         ("Registro Civil y archivos judiciales", 25, 26)],
    "tramitacion-procesal": [("Organización del Estado", 1, 5), ("Poder Judicial y organización de la Administración de Justicia", 6, 15),
                             ("Proceso civil", 16, 19), ("Proceso penal", 20, 21), ("Contencioso-administrativo", 22, 22),
                             ("Proceso laboral", 23, 23), ("Recursos", 24, 24), ("Actos y comunicaciones procesales", 25, 28),
                             ("Registro Civil y archivos judiciales", 29, 31)],
}
CLAVE_ARCHIVO = {"gestion-procesal": "gestion", "tramitacion-procesal": "tramitacion", "auxilio-judicial": "auxilio"}


def estadisticas(slug):
    """(por_grupo {conv: Counter}, por_tema Counter, anuladas {conv: [números]}) del 1.er ejercicio ordinario
    (preguntas 1-100, modelo A) de las tres convocatorias PJC ya cargadas."""
    cu = CUERPOS[slug]
    clave = CLAVE_ARCHIVO[slug]
    with open(os.path.join(RAIZ, "datos_examenes", "justicia", f"temas_{clave}.json"), encoding="utf-8") as f:
        temas = json.load(f)
    por_grupo = {k: collections.Counter() for k, _ in CONVOCATORIAS}
    por_tema = collections.Counter()
    for k, v in temas.items():
        conv, examen, ej, n = k.split("|")
        if examen != "ordinario" or ej != "1" or int(n) > 100 or conv not in por_grupo:
            continue
        m = re.match(r"bloque_(\d+)-tema_(\d+)", v["tema"])
        t = cu["bloques"][int(m[1]) - 1][1] + int(m[2]) - 1
        por_tema[t] += 1
        for nombre, ini, fin in GRUPOS[slug]:
            if ini <= t <= fin:
                por_grupo[conv][nombre] += 1
    anuladas = {}
    for conv, _n in CONVOCATORIAS:
        with open(os.path.join(RAIZ, "datos_examenes", "justicia", f"justicia_{clave}_{conv}_ordinario_ej1.json"), encoding="utf-8") as f:
            anuladas[conv] = [p["numero"] for p in json.load(f)["preguntas"] if p["anulada"] and p["numero"] <= 100]
    return por_grupo, por_tema, anuladas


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
    h += cuenta_atras()
    for n in NOVEDADES:
        if n["guia"] in (slug, "*"):
            h += aviso(f'<strong>Novedad ({n["fecha"]}):</strong> {e(n["resumen"])} <a href="/borrador-oposiciones/blog/{n["slug"]}/">{e(n["titulo"])} →</a>')
    h += h2("edificio", "Qué es esta oposición")
    h += f"    <p>El Cuerpo de <strong>{e(cu['nombre'])}</strong> (grupo <strong>{cu['grupo']}</strong>) es uno de los tres cuerpos generales de la Administración de Justicia, junto con los otros dos niveles. {e(cu['cuerpo_texto'])}</p>\n"
    h += h2("lista", "Requisitos para presentarte")
    h += f'''    <div class="guia-requisitos">
      <div class="guia-requisito"><span class="guia-requisito-icono" data-icon="check" data-icon-size="14"></span><span class="guia-requisito-texto"><strong>Titulación: {e(cu["titulo_req"])}</strong>Es la que corresponde al grupo {cu["grupo"]} según el Estatuto Básico del Empleado Público (art. 76).</span></div>
      <div class="guia-requisito"><span class="guia-requisito-icono" data-icon="check" data-icon-size="14"></span><span class="guia-requisito-texto"><strong>Requisitos generales de acceso al empleo público</strong>Nacionalidad, edad mínima de 16 años, capacidad funcional y no estar separado del servicio ni inhabilitado (art. 56 del Estatuto Básico del Empleado Público).</span></div>
    </div>
'''
    h += aviso("Las bases de cada convocatoria pueden añadir requisitos o concretar titulaciones: revísalas siempre en el BOE antes de inscribirte. "
               f'La convocatoria vigente de turno libre es la Orden PJC/1411/2026 (BOE de 30-12-2026): <a href="/borrador-oposiciones/blog/{ARTICULO_2026}/">plazas, plazo y cómo inscribirte</a>.')
    h += h2("reloj", "Cómo es el examen")
    h += f"    <p>La oposición consta de <strong>{len(cu['ejercicios'])} ejercicios</strong>. Esta es la estructura según las bases de 2026 y los exámenes oficiales publicados por el Ministerio de Justicia:</p>\n"
    h += tabla(["Ejercicio", "En qué consiste"], cu["ejercicios"])
    h += h2("reloj", "Tiempos, puntuación y nota mínima")
    h += tabla(["Ejercicio", "Preguntas", "Tiempo", "Acierto / fallo", "Máximo", "Mínimo para aprobar"],
               [(n, f"{p} (+{r} reserva)", f"{m} min", f"+{_n(v)} / −{_n(pe)}", f"{_n(mx)} pts", f"{_n(mi)} pts")
                for n, p, r, m, v, pe, mx, mi in BASES_2026[slug]["ejercicios"]])
    h += aviso(f"Datos de las bases de la {CITA_BASES_2026}, anexo {ANEXOS[slug]}. Las preguntas en blanco no puntúan y las de respuesta múltiple cuentan como fallo. "
               f"Esta convocatoria oferta {BASES_2026[slug]['plazas']} plazas de turno libre, {BASES_2026[slug]['reserva']} de ellas reservadas a personas con discapacidad. "
               "En 2025 el primer ejercicio duraba 100 minutos; en 2026 son 110.")
    h += f'    <p><a href="/borrador-oposiciones/blog/como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima/">Cuántos aciertos necesitas para aprobar →</a></p>\n'
    h += h2("libros", "Cómo se organiza el temario")
    nb = len(cu["bloques"])
    h += f'    <p class="guia-seccion-sub">{nb} bloques, {total} temas en total, con el enunciado literal del programa oficial (Orden PJC/1411/2026, BOE de 30 de diciembre de 2026; los temas son los mismos que en 2025). Despliega cada bloque para ver sus temas.</p>\n'
    h += bloques_html(slug)
    h += f'    <p><a href="/temario-{slug}/">Descargar el temario de {e(cu["corto"])} en PDF (gratis) →</a></p>\n'
    h += h2("trofeo", "Exámenes oficiales anteriores")
    h += ('    <p>Hemos cargado los exámenes oficiales de las tres últimas convocatorias (PJC/64/2024, PJC/1437/2024 y PJC/1549/2025), con las preguntas anuladas '
          'por el Tribunal ya descartadas y cada pregunta clasificada por tema. Puedes practicarlos en Test Oficial y filtrar por tema.</p>\n'
          f'    <p><a href="/borrador-oposiciones/blog/examenes-{slug}-2024-2026-que-temas-caen/">Qué temas caen en el examen de {e(cu["corto"])} →</a></p>\n')
    import blog_justicia  # import tardío: blog_justicia importa este módulo
    h += blog_justicia.enlaces_cuerpo(slug)
    h += h2("graduacion", "Cómo prepararla con Domina tu Opo")
    h += ('    <ul>\n      <li><strong>Temario oficial con texto del BOE</strong>, por tema, sin resúmenes de terceros.</li>\n'
          '      <li><strong>Tests por tema</strong> generados a partir de la propia ley, con explicación de cada opción.</li>\n'
          '      <li><strong>Test Oficial</strong> con las preguntas reales de convocatorias anteriores.</li>\n'
          '      <li><strong>Vigilancia del BOE</strong>: te avisamos si cambia una norma de tu temario.</li>\n    </ul>\n')
    h += '    <div class="guia-cta-fila"><a class="age-btn age-btn-primary" href="/login/?modo=registro">Empezar gratis</a> '
    h += f'<a class="age-btn age-btn-outline" href="/demo/?oposicion={CLAVE_DEMO[slug]}">Probar un test sin registrarte</a> '
    h += '<a class="age-btn age-btn-outline" href="/planes/">Ver planes</a></div>\n'
    h += avisame(CLAVE_DEMO[slug], f"/oposicion-{slug}/")
    return h + PIE


# ---------------------------------------------------------------------------
# Artículos de blog
# ---------------------------------------------------------------------------
def articulo(slug, titulo, descripcion, etiqueta, intro, cuerpo_html):
    ld = breadcrumb([("Inicio", f"{SITIO}/"), ("Blog", f"{SITIO}/blog/"), (titulo, f"{SITIO}/borrador-oposiciones/blog/{slug}/")])
    ld += article_ld(slug, titulo, descripcion)
    h = cabecera(titulo, descripcion, f"blog/{slug}", ld)
    h += f'''    <p class="guia-migas"><a href="/">Inicio</a> / <a href="/blog/">Blog</a> / {e(titulo)}</p>
    <span class="guia-hero-etiqueta">{e(etiqueta)}</span>
    <h1>{e(titulo)}</h1>
    <p class="guia-intro">{intro}</p>
'''
    h += AVISO_BORRADOR + cuerpo_html
    h += '    <div class="guia-cta-fila"><a class="age-btn age-btn-primary" href="/login/?modo=registro">Empezar gratis</a> <a class="age-btn age-btn-outline" href="/borrador-oposiciones/">Ver las oposiciones</a></div>\n'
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
          '      <li><strong>Primer ejercicio:</strong> test de 100 preguntas y 4 de reserva, 100 minutos, de 0 a 60 puntos (acierto +0,60, fallo −0,15; mínimo 30). Se reparten dos modelos (A y B) con las mismas preguntas en distinto orden.</li>\n'
          '      <li><strong>Segundo ejercicio:</strong> caso práctico con 10 preguntas tipo test (y 2 de reserva), 30 minutos, de 0 a 15 puntos (acierto +1,5, fallo −0,30; mínimo 7,5).</li>\n'
          '      <li><strong>Tercer ejercicio:</strong> 5 preguntas de contenido procesal a desarrollar por escrito, 45 minutos, de 0 a 25 puntos (mínimo 12,5).</li>\n'
          '    </ul>\n'
          f'    <p class="guia-seccion-sub">Datos de las bases de la {CITA_BASES}, anexo III. <strong>En la convocatoria de 2026 el primer ejercicio pasa a 110 minutos.</strong> <a href="/borrador-oposiciones/blog/como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima/">Cuántos aciertos necesitas →</a></p>\n'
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


def blog_que_cae(slug):
    cu = CUERPOS[slug]
    por_grupo, por_tema, anuladas = estadisticas(slug)
    total = {n: sum(por_grupo[k][n] for k, _ in CONVOCATORIAS) for n, _a, _b in GRUPOS[slug]}
    suma = sum(total.values())
    filas = [(n, *[por_grupo[k][n] for k, _ in CONVOCATORIAS], total[n], f"{total[n] / suma * 100:.0f} %") for n, _a, _b in GRUPOS[slug]]
    cortos = cu["cortos"]
    filas_top = [(f"Tema {t}", cortos[t - 1], n) for t, n in por_tema.most_common(8)]
    comun = total["Organización del Estado"] + total["Poder Judicial y organización de la Administración de Justicia"]
    proc = suma - comun
    corto, grupo, ej1 = cu["corto"], cu["grupo"], BASES_2026[slug]["ejercicios"][0]
    temas_ej1 = "los temas 1 a 31" if slug == "tramitacion-procesal" else f"los {len(cu['lista'])} temas"
    anul_filas = []
    for k, nombre in CONVOCATORIAS:
        a = anuladas[k]
        anul_filas.append((nombre, ", ".join(str(x) for x in a) if a else "ninguna", f"{len(a)}"))
    h = h2("trofeo", "Lo esencial en 30 segundos")
    h += (f'    <ul>\n'
          f'      <li><strong>Unas {comun / suma * 100:.0f} de cada 100 preguntas</strong> de {corto} ({grupo}) son de organización del Estado y de la Administración de Justicia '
          f'(temas 1 a 15); el resto, de Derecho procesal.</li>\n'
          f'      <li>Dentro de ese bloque común, <strong>la organización de la Administración de Justicia pesa más que el resto</strong> '
          f'({total["Poder Judicial y organización de la Administración de Justicia"]} de {suma} preguntas): Poder Judicial, tribunales, oficina judicial, Letrados de la Administración de Justicia y cuerpos de funcionarios.</li>\n'
          f'      <li>El examen tiene <strong>{ej1[1]} preguntas más {ej1[2]} de reserva y dura {ej1[3]} minutos</strong>; se aprueba con {_n(ej1[7])} de {_n(ej1[6])} puntos.</li>\n'
          f'    </ul>\n')
    h += h2("lista", "Cómo es el examen")
    h += f"    <p>Estructura según las bases de la {CITA_BASES_2026}:</p>\n    <ul>\n"
    for nombre, texto in cu["ejercicios"]:
        h += f"      <li><strong>{e(nombre)}:</strong> {e(texto)}</li>\n"
    h += "    </ul>\n"
    h += '    <p><a href="/borrador-oposiciones/blog/como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima/">Cómo se puntúa y cuántos aciertos necesitas →</a></p>\n'
    h += h2("grafico", "Dónde caen las preguntas del primer ejercicio")
    h += (f'    <p>Hemos clasificado por tema las {suma} preguntas del primer ejercicio ordinario de las tres últimas convocatorias '
          f'(las de reserva no cuentan). El examen cubre {temas_ej1} del programa. Distribución por materias:</p>\n')
    h += tabla(["Materia", "2024 (PJC/64)", "2025 (PJC/1437)", "2026 (PJC/1549)", "Total", "Peso"], filas)
    h += aviso("Clasificación propia de cada pregunta según la norma y el artículo que cita (y, si no cita ninguno, según su materia), revisada a mano. "
               "Algunas preguntas pueden encajar en dos temas parecidos y unas pocas no se han podido clasificar: toma las cifras como orientación, no como una estadística oficial.")
    h += h2("libros", "Los temas que más se repiten")
    h += tabla(["Tema", "Materia", "Preguntas en 3 exámenes"], filas_top)
    h += (f'    <p>De las {suma} preguntas clasificadas, {proc} son de Derecho procesal repartidas entre muchos temas, así que cada uno da pocas. '
          f'El peso de cada materia puede variar varias preguntas de un examen a otro: lo prudente es llevar todo el temario con un nivel mínimo y reforzar los temas que más pesan.</p>\n')
    h += h2("informacion", "Preguntas anuladas y reserva")
    h += ('    <p>El Tribunal publica una plantilla provisional, recibe alegaciones y publica la definitiva con un acuerdo que lista las preguntas anuladas. '
          'Las anuladas se sustituyen por las de reserva por su orden (así lo fijan las bases), de modo que las de reserva son tan válidas como las demás. '
          'Anuladas del primer ejercicio (numeración del modelo A):</p>\n')
    h += tabla(["Convocatoria", "Preguntas anuladas", "Nº"], anul_filas)
    h += h2("calendario", "Cómo usar estos datos para estudiar")
    h += ('    <ul>\n'
          '      <li><strong>Reparte tu tiempo según el peso</strong>, sin dejar temas a cero: cada tema puede dar preguntas.</li>\n'
          '      <li><strong>Practica con exámenes reales</strong> y fíjate en cómo se redactan: casi todas las preguntas citan un artículo concreto.</li>\n'
          '      <li><strong>Cuidado con las preguntas anteriores a la Ley Orgánica 1/2025</strong>: usan nombres de juzgados que hoy son secciones de los Tribunales de Instancia.</li>\n'
          '    </ul>\n')
    h += f'    <p><a href="/borrador-oposiciones/{slug}/">Guía completa de {e(corto)} →</a></p>\n'
    slug_art = f"examenes-{slug}-2024-2026-que-temas-caen"
    return slug_art, articulo(
        slug_art,
        f"{corto}: cómo son los exámenes y qué temas caen (2024-2026)",
        f"Estructura de los ejercicios de {cu['nombre']} y reparto por temas de las {suma} preguntas clasificadas del primer ejercicio en PJC/64/2024, PJC/1437/2024 y PJC/1549/2025.",
        "Exámenes oficiales",
        f"Hemos analizado los exámenes oficiales de las tres últimas convocatorias de {cu['nombre']}: cómo son los ejercicios, "
        "qué se anuló y, sobre todo, <strong>de qué materias salen las preguntas</strong>.", h)


def blog_puntuacion():
    h = h2("trofeo", "Lo esencial en 30 segundos")
    h += ('    <ul>\n'
          '      <li>El <strong>primer ejercicio</strong> de los tres cuerpos puntúa de 0 a 60: cada acierto suma 0,60, cada fallo resta 0,15 y las preguntas en blanco no cuentan. <strong>Se aprueba con 30 puntos</strong>.</li>\n'
          '      <li>Contestando las 100 preguntas necesitas <strong>60 aciertos</strong>; dejando en blanco las que no sabes y sin fallar ninguna, bastan <strong>50 aciertos</strong>.</li>\n'
          '      <li>Un fallo resta <strong>una cuarta parte</strong> de lo que suma un acierto: contestar al azar sale ligeramente a favor y, si descartas una opción, claramente a favor.</li>\n'
          '      <li>Cada ejercicio es <strong>eliminatorio</strong>: hay que superar la nota mínima de todos para aprobar.</li>\n'
          '    </ul>\n')
    h += h2("lista", "Puntuación de cada ejercicio, cuerpo a cuerpo")
    filas = []
    for slug, cu in CUERPOS.items():
        for n, p, r, m, v, pe, mx, mi in BASES_2026[slug]["ejercicios"]:
            filas.append((cu["corto"], n, f"{p} (+{r})", f"{m} min", f"+{_n(v)} / −{_n(pe)}", f"{_n(mi)} de {_n(mx)}",
                          f"{min_aciertos(p, v, pe, mi, False)} / {min_aciertos(p, v, pe, mi, True)}"))
    h += tabla(["Cuerpo", "Ejercicio", "Preguntas", "Tiempo", "Acierto / fallo", "Mínimo", "Aciertos mínimos"], filas)
    h += aviso(f"Datos de las bases de la {CITA_BASES_2026}, anexos III, IV y V. «Contestando todo» supone responder todas las preguntas del ejercicio con los fallos que resulten; "
               "«sin fallar» supone dejar en blanco el resto. En la última columna, el primer número es «sin fallar» y el segundo «contestando todo». El tercer ejercicio de Gestión Procesal es de desarrollo (0 a 25, mínimo 12,5) y no entra en la tabla.")
    h += h2("informacion", "¿Compensa contestar todas?")
    h += ('    <p>En el test de 100 preguntas, un acierto vale 0,60 y un fallo cuesta 0,15: el fallo pesa una cuarta parte del acierto. '
          'Con cuatro opciones, quien contesta completamente al azar acierta una de cada cuatro: en media gana 0,25 × 0,60 = 0,15 puntos y pierde 0,75 × 0,15 = 0,1125, '
          'es decir, <strong>+0,0375 puntos por pregunta</strong>. Es una ventaja pequeña, pero positiva. '
          'Si puedes descartar al menos una opción, contestar compensa claramente (con dos opciones posibles, la media sube a +0,225 puntos por pregunta: 0,5 × 0,60 − 0,5 × 0,15).</p>\n'
          '    <p>Cuidado: las preguntas con <strong>respuesta múltiple</strong> (marcar más de una opción) cuentan como fallo, igual que las no acertadas.</p>\n')
    h += h2("graduacion", "Cómo lo calcula Domina tu Opo")
    h += ('    <p>En los tests de Justicia, la nota de la web usa la misma regla que el examen real: cada fallo resta una cuarta parte de un acierto '
          '(en las oposiciones de la Administración del Estado, AGE, GACE y Auxiliar, resta un tercio, como en sus convocatorias). '
          'Así, 60 aciertos y 40 fallos en 100 preguntas dan un 5 sobre 10, que equivale a los 30 puntos de 60 que exige el examen. '
          'Las respuestas en blanco no restan.</p>\n')
    return articulo(
        "como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima",
        "Cómo se puntúa el examen de Justicia: penalización y nota mínima",
        "Valor del acierto, penalización por fallo y nota mínima de cada ejercicio de Auxilio Judicial, Tramitación Procesal y Gestión Procesal, y cuántos aciertos necesitas.",
        "Examen",
        "Saber cuánto resta un fallo y cuántos aciertos hacen falta cambia cómo se contesta un test. "
        "Estas son las reglas de puntuación de las bases de la última convocatoria, con las cuentas hechas.", h)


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
    h += aviso("Temas y bloques del programa oficial de la Orden PJC/1411/2026 (BOE de 30 de diciembre de 2026), el mismo que en 2025. Los bloques son la agrupación que usamos en Domina tu Opo.")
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
          '      <li>Programa oficial de la Orden PJC/1411/2026 (BOE de 30 de diciembre de 2026), el mismo que en 2025.</li>\n'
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
        "Los 68 temas del programa oficial de Gestión Procesal y Administrativa (Orden PJC/1411/2026), agrupados en tres bloques.",
        "Temario",
        "El programa oficial de Gestión Procesal tiene 68 temas. Aquí los tienes agrupados por bloques, con etiquetas cortas "
        "y consejos para organizarte.", h)


def generar():
    paginas = {slug: guia(slug) for slug in CUERPOS}
    slug_aux, art_aux = blog_que_cae("auxilio-judicial")
    slug_tra, art_tra = blog_que_cae("tramitacion-procesal")
    articulos = {
        slug_aux: art_aux,
        slug_tra: art_tra,
        "como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima": blog_puntuacion(),
        "examenes-gestion-procesal-2024-2026-que-temas-caen": blog_examenes_gestion(),
        "auxilio-tramitacion-gestion-procesal-diferencias": blog_diferencias(),
        "ley-organica-1-2025-tribunales-de-instancia-oposiciones-justicia": blog_lo_1_2025(),
        "temario-gestion-procesal-68-temas": blog_temario_gestion(),
    }
    for slug, contenido in paginas.items():
        _escribir(os.path.join(DESTINO, f"oposicion-{slug}", "index.html"), contenido)
    for slug, contenido in articulos.items():
        _escribir(os.path.join(DESTINO, "blog", slug, "index.html"), contenido)
    import blog_justicia  # import tardío: blog_justicia importa este módulo
    return list(paginas) + [f"blog/{s}" for s in articulos] + blog_justicia.generar()


def publicar_urls(contenido):
    """Los generadores enlazan con rutas «de borrador» (/borrador-oposiciones/...); aquí se pasan a las definitivas:
    artículos /blog/<slug>/, guías /oposicion-<slug>/ y hub /oposiciones/."""
    contenido = contenido.replace("/borrador-oposiciones/blog/", "/blog/")
    for slug in CUERPOS:
        contenido = contenido.replace(f"/borrador-oposiciones/{slug}/", f"/oposicion-{slug}/")
    return contenido.replace("/borrador-oposiciones/", "/oposiciones/")


def _escribir(ruta, contenido):
    contenido = publicar_urls(contenido)
    if "data-avisame" in contenido and "/assets/avisame.js" not in contenido:
        contenido = contenido.replace("</body>", '  <script type="module" src="/assets/avisame.js"></script>\n</body>')
    if "data-plazo-hasta" in contenido and "/assets/plazo.js" not in contenido:
        contenido = contenido.replace("</body>", '  <script src="/assets/plazo.js" defer></script>\n</body>')
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido)


if __name__ == "__main__":
    for ruta in generar():
        print("escrito", ruta)
