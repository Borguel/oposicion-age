"""Genera las 3 páginas «Temario <oposición> en PDF» y sus PDF descargables.

Qué hace
--------
Lee el listado oficial de bloques y temas que ya está en las guías de cada
oposición (frontend/oposicion-*/index.html) -- una sola fuente de verdad -- y
escribe:
  - frontend/temario-gace/index.html (y las otras dos), páginas pensadas para
    quien busca «temario GACE pdf gratis» (lo que más clics trae según Search
    Console): lista completa y legible de temas, descarga del índice en PDF y
    enlace al código electrónico oficial del BOE (el texto legal completo).
  - frontend/assets/temario/temario-<slug>.pdf (solo con --pdf): el PDF del
    índice del temario con enlaces al BOE y la fecha de actualización.

El PDF es un ÍNDICE del programa oficial con enlaces al BOE: no redistribuye
los textos legales (que siguen en el BOE, siempre actualizados).

Uso (script de mantenimiento, como generar_sitemap.py):
    python generar_paginas_temario.py          # solo las páginas HTML
    python generar_paginas_temario.py --pdf    # además, los PDF (Chromium)
Después: python generar_sitemap.py
"""
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

from politica_seguridad_web import ETIQUETA as CSP

RAIZ = Path(__file__).resolve().parent
FRONTEND = RAIZ / "frontend"
BASE_URL = "https://www.dominatuopo.com"

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

OPOSICIONES = {
    "temario-gace": {
        "guia": "oposicion-gace", "clave": "GACE", "corto": "GACE", "nombre": "Cuerpo de Gestión de la Administración Civil del Estado",
        "subgrupo": "A2", "boe": "https://www.boe.es/biblioteca_juridica/codigos/codigo.php?modo=2&id=443_Normativa_para_ingreso_en_el_Cuerpo_de_Gestion_de_la_Administracion_Civil_del_Estado",
        "titulo": "Temario GACE 2026 en PDF (turno libre): {n} temas",
        "descripcion": "Temario oficial de GACE (Cuerpo de Gestión, A2) turno libre en PDF gratis: los {n} temas por bloques, enlace al BOE y tests por tema. Convocatoria 2026.",
        "convocatoria": ("1.255 plazas", "/blog/convocatoria-gace-oep-2026/"),
    },
    "temario-administrativo-estado": {
        "guia": "oposicion-administrativo-estado-c1", "clave": "AGE", "corto": "Administrativo del Estado", "nombre": "Cuerpo General Administrativo de la Administración del Estado",
        "subgrupo": "C1", "boe": "https://www.boe.es/biblioteca_juridica/codigos/codigo.php?modo=2&id=442_Normativa_para_ingreso_en_el_Cuerpo_General_Administrativo_de_la_Administracion_del_Estado",
        "titulo": "Temario Administrativo del Estado 2026 PDF, turno libre",
        "descripcion": "Temario oficial de Administrativo del Estado (C1) turno libre en PDF gratis: los {n} temas por bloques, enlace al BOE y tests por tema. Convocatoria 2026.",
        "convocatoria": ("2.300 plazas", "/blog/convocatoria-administrativo-estado-oep-2026/"),
    },
    "temario-auxiliar-administrativo": {
        "guia": "oposicion-auxiliar-administrativo-estado", "clave": "AUXILIAR", "corto": "Auxiliar Administrativo", "nombre": "Cuerpo General Auxiliar de la Administración del Estado",
        "subgrupo": "C2", "boe": "https://www.boe.es/biblioteca_juridica/codigos/codigo.php?id=435&modo=2&nota=0",
        "titulo": "Temario Auxiliar Administrativo 2026 PDF, turno libre",
        "descripcion": "Temario oficial de Auxiliar Administrativo del Estado (C2) turno libre en PDF gratis: los {n} temas, enlace al BOE y tests por tema. Convocatoria 2026.",
        "convocatoria": ("1.450 plazas", "/blog/convocatoria-auxiliar-administrativo-estado-oep-2026/"),
    },
}

# Cuerpos Generales de Justicia (públicos desde el 14-12-2026). No hay «código electrónico» del BOE para ellos: se enlaza
# la Orden PJC/1549/2025, que contiene el programa oficial (anexo VI) y las bases.
_BOE_JUSTICIA = "https://www.boe.es/boe/dias/2025/12/30/pdfs/BOE-A-2025-27053.pdf"
_AVISO_JUSTICIA = ('<strong>Última convocatoria:</strong> la Orden PJC/1549/2025 (BOE de 30-12-2025) convocó {plazas} plazas de turno libre; '
                   'la Oferta de Empleo Público 2026 ya está aprobada y su convocatoria debe publicarse antes del 31-12-2026. '
                   '<a href="{url}">Requisitos, examen y cómo inscribirte</a>.')
OPOSICIONES.update({
    "temario-gestion-procesal": {
        "guia": "oposicion-gestion-procesal", "clave": "GESTION_PROCESAL", "corto": "Gestión Procesal", "nombre": "Cuerpo de Gestión Procesal y Administrativa",
        "subgrupo": "A2", "boe": _BOE_JUSTICIA, "boe_texto": "Programa y bases en el BOE ↗", "boe_normativa": "Orden PJC/1549/2025 (programa oficial y bases)",
        "titulo": "Temario Gestión Procesal 2026 en PDF: {n} temas",
        "descripcion": "Temario oficial de Gestión Procesal y Administrativa (Justicia, A2) en PDF gratis: los {n} temas por bloques, enlace al BOE y tests por tema.",
        "convocatoria": ("725", "/blog/convocatoria-gestion-procesal-orden-pjc-1549-2025/"), "aviso_justicia": True,
    },
    "temario-tramitacion-procesal": {
        "guia": "oposicion-tramitacion-procesal", "clave": "TRAMITACION_PROCESAL", "corto": "Tramitación Procesal", "nombre": "Cuerpo de Tramitación Procesal y Administrativa",
        "subgrupo": "C1", "boe": _BOE_JUSTICIA, "boe_texto": "Programa y bases en el BOE ↗", "boe_normativa": "Orden PJC/1549/2025 (programa oficial y bases)",
        "titulo": "Temario Tramitación Procesal 2026 en PDF: {n} temas",
        "descripcion": "Temario oficial de Tramitación Procesal y Administrativa (Justicia, C1) en PDF gratis: los {n} temas con ofimática, enlace al BOE y tests por tema.",
        "convocatoria": ("1.155", "/blog/convocatoria-tramitacion-procesal-orden-pjc-1549-2025/"), "aviso_justicia": True,
    },
    "temario-auxilio-judicial": {
        "guia": "oposicion-auxilio-judicial", "clave": "AUXILIO_JUDICIAL", "corto": "Auxilio Judicial", "nombre": "Cuerpo de Auxilio Judicial",
        "subgrupo": "C2", "boe": _BOE_JUSTICIA, "boe_texto": "Programa y bases en el BOE ↗", "boe_normativa": "Orden PJC/1549/2025 (programa oficial y bases)",
        "titulo": "Temario Auxilio Judicial 2026 en PDF: {n} temas",
        "descripcion": "Temario oficial de Auxilio Judicial (Justicia, C2) en PDF gratis: los {n} temas por bloques, enlace al BOE y tests por tema.",
        "convocatoria": ("425", "/blog/convocatoria-auxilio-judicial-orden-pjc-1549-2025/"), "aviso_justicia": True,
    },
})


def fecha_larga(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _limpio(txt):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", txt)).split())


def leer_bloques(guia):
    """[{"num", "titulo", "n_temas", "temas": [str], "descripcion"}] de la guía."""
    t = (FRONTEND / guia / "index.html").read_text(encoding="utf-8")
    bloques = []
    for b in re.findall(r'<details class="guia-bloque">(.*?)</details>', t, re.S):
        n_txt = re.search(r'guia-bloque-temas-num">(\d+)', b)
        desc = re.search(r'<p class="guia-bloque-lista-vacio">(.*?)</p>', b, re.S)
        bloques.append({
            "num": _limpio(re.search(r'guia-bloque-num">(.*?)</span>', b, re.S).group(1)),
            "titulo": _limpio(re.search(r'guia-bloque-titulo">(.*?)</div>', b, re.S).group(1)),
            "n_temas": int(n_txt.group(1)) if n_txt else 0,
            "temas": [_limpio(x) for x in re.findall(r"<li>(.*?)</li>", b, re.S)],
            "descripcion": _limpio(desc.group(1)) if desc else "",
        })
    return bloques


def total_temas(bloques):
    return sum(b["n_temas"] or len(b["temas"]) for b in bloques)


def _e(s):
    return html.escape(s, quote=True)


def _lista_bloques_html(bloques):
    partes = []
    for b in bloques:
        n = b["n_temas"] or len(b["temas"])
        partes.append(f'    <h3 class="temario-bloque-titulo">Bloque {_e(b["num"])}. {_e(b["titulo"])} <span class="temario-bloque-n">({n} temas)</span></h3>')
        if b["temas"]:
            partes.append('    <ol class="temario-lista">')
            partes += [f"      <li>{_e(t)}</li>" for t in b["temas"]]
            partes.append("    </ol>")
        elif b["descripcion"]:
            partes.append(f'    <p class="guia-seccion-sub">{_e(b["descripcion"])}</p>')
    return "\n".join(partes)


def _faq(cfg, n, slug, bloques=()):
    c = cfg["corto"]
    sin_lista = [b for b in bloques if not b["temas"]]
    nota_bloques = (
        " De los bloques " + ", ".join(b["num"] for b in sin_lista) + " se resumen las normas que cubren; el enunciado exacto de cada tema lo tienes en tu Zona Opositor."
        if sin_lista else " Los ves todos en esta página."
    )
    return [
        (f"¿Dónde descargo el temario de {c} en PDF?",
         f"En esta página: el botón «Descargar el índice del temario (PDF)» te da el programa oficial por bloques con enlaces al BOE. "
         f"El texto legal completo de las normas está en " + ("la legislación consolidada del BOE" if cfg.get("aviso_justicia") else "el Código electrónico oficial del BOE") + ", gratuito y siempre actualizado."),
        (f"¿Cuántos temas tiene el temario de {c}?",
         f"El programa oficial de {c} ({cfg['subgrupo']}) tiene {n} temas, organizados en bloques." + nota_bloques),
        ("¿Es gratis y está actualizado?",
         "Sí, es gratis y sin registro. El texto legal que enlazamos es el consolidado del BOE, que se actualiza cada vez que cambia una norma. "
         "El listado de temas es el del programa oficial de la última convocatoria."),
        (f"¿Es el temario de {c} de turno libre o de promoción interna?",
         f"La lista de esta página es el programa del turno libre (acceso libre) de {c}. La promoción interna tiene su propia convocatoria y su propio programa: consúltalo en la convocatoria oficial."),
        (f"¿Cómo estudio el temario de {c} después de descargarlo?",
         f"En Domina tu Opo tienes el temario de {c} dividido en temas, con tests ilimitados por tema o por bloque, simulacros con preguntas de exámenes oficiales y seguimiento de tus fallos."),
    ]


def _aviso_convocatoria(cfg):
    """Aviso de convocatoria de la página de temario: abierto (Estado, caduca) o última convocatoria (Justicia)."""
    if cfg.get("aviso_justicia"):
        texto = _AVISO_JUSTICIA.format(plazas=cfg["convocatoria"][0], url=cfg["convocatoria"][1])
        return f'<div class="guia-aviso-fuente">\n      <span data-icon="informacion" data-icon-size="16"></span>\n      <span>{texto}</span>\n    </div>'
    return (f'<div class="plazo-cuenta" data-plazo-hasta="2026-12-29" data-plazo-etiqueta="Plazo de inscripción abierto: {cfg["corto"]} ({cfg["subgrupo"]})" '
            f'data-plazo-enlace="/blog/como-inscribirse-oposicion-estado/">Plazo de inscripción abierto hasta el 29 de diciembre de 2026 (convocatoria publicada en el BOE de 26 de noviembre de 2026).</div>\n    '
            f'<div class="guia-aviso-fuente" data-visible-hasta="2026-12-29">\n      <span data-icon="informacion" data-icon-size="16"></span>\n'
            f'      <span><strong>Convocatoria abierta:</strong> el BOE del 26 de noviembre de 2026 publicó {cfg["convocatoria"][0]} y el plazo de inscripción sigue abierto hasta finales de diciembre. '
            f'<a href="{cfg["convocatoria"][1]}">Requisitos, examen y cómo inscribirte</a>.</span>\n    </div>')


def html_pagina(slug, cfg, bloques, hoy):
    n = total_temas(bloques)
    titulo = cfg["titulo"].format(n=n)
    desc = cfg["descripcion"].format(n=n)
    url = f"{BASE_URL}/{slug}/"
    pdf = f"/assets/temario/{slug}.pdf"
    faq = _faq(cfg, n, slug, bloques)
    articulo = {
        "@context": "https://schema.org", "@type": "Article", "headline": titulo, "description": desc,
        "datePublished": hoy.isoformat(), "dateModified": hoy.isoformat(), "inLanguage": "es", "mainEntityOfPage": url,
        "image": f"{BASE_URL}/assets/og-image.png",
        "author": {"@type": "Organization", "name": "Domina tu Opo", "url": f"{BASE_URL}/"},
        "publisher": {"@type": "Organization", "name": "Domina tu Opo", "url": f"{BASE_URL}/"},
    }
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    migas = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"{BASE_URL}/"},
        {"@type": "ListItem", "position": 2, "name": "Oposiciones", "item": f"{BASE_URL}/oposiciones/"},
        {"@type": "ListItem", "position": 3, "name": f"Temario {cfg['corto']}", "item": url},
    ]}
    ld = "\n".join(
        '  <script type="application/ld+json">\n' + json.dumps(d, ensure_ascii=False, indent=2) + "\n  </script>"
        for d in (articulo, faq_ld, migas))
    faq_html = "\n".join(
        f'    <details class="guia-bloque temario-faq"><summary class="guia-bloque-resumen"><div class="guia-bloque-cuerpo"><div class="guia-bloque-titulo">{_e(q)}</div></div><span class="guia-bloque-flecha">▾</span></summary><p class="guia-bloque-lista-vacio">{_e(a)}</p></details>'
        for q, a in faq)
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
  <title>{_e(titulo)}</title>
  <meta name="description" content="{_e(desc)}" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{_e(titulo)}" />
  <meta property="og:description" content="{_e(desc)}" />
  <meta property="og:image" content="{BASE_URL}/assets/og-image.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:url" content="{url}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{_e(titulo)}" />
  <meta name="twitter:description" content="{_e(desc)}" />
  <meta name="twitter:image" content="{BASE_URL}/assets/og-image.png" />
  <link rel="canonical" href="{url}" />
  <link rel="stylesheet" href="/assets/theme.css" />
  <link rel="stylesheet" href="/assets/guia-articulo.css" />
  <link rel="stylesheet" href="/assets/avisame.css" />
  <link rel="stylesheet" href="/assets/guias.css" />
{ld}
</head>
<body>
  <nav class="age-nav"></nav>

  <div class="guia-wrap">
    <p class="guia-migas"><a href="/">Inicio</a> / <a href="/oposiciones/">Oposiciones</a> / Temario {_e(cfg['corto'])}</p>

    <span class="guia-hero-etiqueta">Temario oficial · actualizado el {fecha_larga(hoy)}</span>
    <h1>Temario {_e(cfg['corto'])} 2026 en PDF: {n} temas oficiales</h1>
    <p class="guia-intro">
      El programa oficial del <strong>{_e(cfg['nombre'])}</strong> ({cfg['subgrupo']}) por turno libre, con sus {n} temas
      organizados por bloques. Descarga gratis el índice del temario en PDF, con enlaces al BOE, o entra
      {"a la legislación consolidada del BOE" if cfg.get("aviso_justicia") else "al Código electrónico oficial"} para tener el texto legal completo y siempre actualizado.
    </p>
    {_aviso_convocatoria(cfg)}
    <div class="guia-cta-fila">
      <a class="age-btn age-btn-primary" href="{pdf}" download>Descargar el índice del temario (PDF)</a>
      <a class="age-btn age-btn-outline" href="{_e(cfg['boe'])}" target="_blank" rel="noopener">{_e(cfg.get('boe_texto', 'Código oficial del BOE ↗'))}</a>
    </div>

    <div class="guia-aviso-fuente">
      <span data-icon="escudo" data-icon-size="16"></span>
      <span>El PDF de esta página es el <strong>índice del programa oficial</strong> (bloques y temas) con enlaces al BOE. El texto legal completo no lo alojamos nosotros: lo enlazamos desde el Código electrónico del BOE, que lo mantiene consolidado y al día.</span>
    </div>

    <h2><span class="guia-h2-icono" data-icon="libros" data-icon-size="20"></span>Los {n} temas del programa oficial, por bloques</h2>
{_lista_bloques_html(bloques)}

    <h2><span class="guia-h2-icono" data-icon="documento" data-icon-size="20"></span>Cómo descargar el texto legal completo</h2>
    <p>
      Los temas se estudian sobre normas (Constitución, leyes, reales decretos…). El BOE las reúne,
      consolidadas, en un código electrónico gratuito para este cuerpo:
      <a href="{_e(cfg['boe'])}" target="_blank" rel="noopener">{_e(cfg.get("boe_normativa") or "Normativa para ingreso en el " + cfg["nombre"])}</a>.
      Más recursos y los códigos de las otras dos oposiciones en
      <a href="/blog/descarga-temario-oficial-gratis/">Descarga el temario oficial gratis</a>.
    </p>

    <h2><span class="guia-h2-icono" data-icon="check" data-icon-size="20"></span>Convierte el temario en tests, tema a tema</h2>
    <div class="guia-requisitos">
      <div class="guia-requisito"><span class="guia-requisito-icono" data-icon="check" data-icon-size="14"></span><span class="guia-requisito-texto"><strong>Tests ilimitados por tema o bloque</strong>Con IA sobre el temario oficial de {_e(cfg['corto'])}, con corrección y explicación de cada respuesta.</span></div>
      <div class="guia-requisito"><span class="guia-requisito-icono" data-icon="check" data-icon-size="14"></span><span class="guia-requisito-texto"><strong>Simulacros con preguntas de exámenes oficiales</strong>Con el mismo reparto y penalización que el examen real.</span></div>
      <div class="guia-requisito"><span class="guia-requisito-icono" data-icon="check" data-icon-size="14"></span><span class="guia-requisito-texto"><strong>Seguimiento de tus fallos por tema</strong>Para repasar justo lo que no sabes en vez de releer el temario entero.</span></div>
    </div>

    <h2><span class="guia-h2-icono" data-icon="pregunta" data-icon-size="20"></span>Preguntas frecuentes</h2>
    <div class="guia-bloques">
{faq_html}
    </div>

    <div data-avisame data-oposicion="{cfg['clave']}" data-origen="/{slug}/"></div>

    <div class="guia-cta-final">
      <h2>Prepara {_e(cfg['corto'])} con el temario oficial y tests ilimitados</h2>
      <p>Tests oficiales, generador con IA por tema, tarjetas de memoria y seguimiento de tu progreso, todo en un mismo sitio.</p>
      <div class="guia-cta-fila">
        <a class="age-btn age-btn-primary" href="/login/?modo=registro">Crear cuenta gratis</a>
        <a class="age-btn age-btn-outline" href="/demo/?oposicion={cfg['clave']}">Probar un test sin registrarte</a>
      </div>
    </div>

    <div class="guia-otras">
      <p><strong>Sigue con:</strong></p>
      <div class="guia-otras-lista"><a href="/{cfg['guia']}/">Guía completa de {_e(cfg['corto'])}</a>
        <a href="/planes/">Planes y precios</a>
        <a href="/blog/descarga-temario-oficial-gratis/">Descarga el temario oficial gratis</a>
        <a href="/comparativa-oposiciones-estado/">Comparativa: cuál oposición elegir</a>
      </div>
    </div>
  </div>

  <script type="module" src="/assets/auth.js"></script>
  <script type="module" src="/assets/iconos-pagina.js"></script>
  <script type="module" src="/assets/avisame.js"></script>
  <script src="/assets/caducidad.js" defer></script>
  <script src="/assets/plazo.js" defer></script>
</body>
</html>
"""


def html_pdf(slug, cfg, bloques, hoy):
    n = total_temas(bloques)
    cuerpo = []
    for b in bloques:
        cuerpo.append(f"<h2>Bloque {_e(b['num'])}. {_e(b['titulo'])} ({b['n_temas'] or len(b['temas'])} temas)</h2>")
        if b["temas"]:
            cuerpo.append("<ol>" + "".join(f"<li>{_e(t)}</li>" for t in b["temas"]) + "</ol>")
        elif b["descripcion"]:
            cuerpo.append(f"<p class='desc'>{_e(b['descripcion'])}</p>")
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Temario {_e(cfg['corto'])} 2026 — índice oficial</title>
<style>
 @page {{ size: A4; margin: 18mm 16mm; }}
 body {{ font-family: Arial, Helvetica, sans-serif; color: #16181d; font-size: 10.5pt; line-height: 1.45; }}
 .cab {{ background: #1b1f2e; color: #fff; padding: 14px 18px; border-radius: 8px; margin-bottom: 14px; }}
 .cab small {{ color: #ffa633; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; }}
 h1 {{ font-size: 19pt; margin: 4px 0 2px; }}
 .sub {{ color: #cfd3dd; font-size: 10pt; }}
 h2 {{ font-size: 12.5pt; margin: 16px 0 5px; padding-bottom: 3px; border-bottom: 2px solid #ffa633; break-after: avoid; }}
 ol {{ margin: 4px 0 0; padding-left: 22px; }} li {{ margin-bottom: 4px; break-inside: avoid; }}
 .desc {{ color: #444; }}
 .nota {{ margin-top: 18px; padding: 10px 12px; background: #f6f7f9; border-radius: 6px; font-size: 9.5pt; }}
 a {{ color: #b4690e; }}
</style></head><body>
<div class="cab"><small>Domina tu Opo · dominatuopo.com</small>
<h1>Temario {_e(cfg['corto'])} 2026 — índice oficial</h1>
<div class="sub">{_e(cfg['nombre'])} ({cfg['subgrupo']}) · {n} temas · Actualizado el {fecha_larga(hoy)}</div></div>
{''.join(cuerpo)}
<div class="nota"><strong>Texto legal completo (gratis, siempre actualizado):</strong>
<a href="{_e(cfg['boe'])}">{_e(cfg.get("boe_normativa") or "Código electrónico oficial del BOE para este cuerpo")}</a>.<br>
Este documento es un índice del programa oficial con enlaces al BOE; no sustituye al texto de las normas.<br>
Tests por tema, simulacros con preguntas de exámenes oficiales y seguimiento de tus fallos: <a href="{BASE_URL}/{slug}/">{BASE_URL}/{slug}/</a></div>
</body></html>"""


def generar(pdf=False, hoy=None):
    hoy = hoy or date.today()
    resultados = {}
    for slug, cfg in OPOSICIONES.items():
        bloques = leer_bloques(cfg["guia"])
        carpeta = FRONTEND / slug
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "index.html").write_text(html_pagina(slug, cfg, bloques, hoy), encoding="utf-8")
        resultados[slug] = total_temas(bloques)
        if pdf:
            _escribir_pdf(slug, html_pdf(slug, cfg, bloques, hoy))
    return resultados


def _escribir_pdf(slug, contenido_html):
    from playwright.sync_api import sync_playwright

    destino = FRONTEND / "assets" / "temario"
    destino.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        navegador = p.chromium.launch(executable_path="/opt/pw-browsers/chromium") if Path("/opt/pw-browsers/chromium").exists() else p.chromium.launch()
        pagina = navegador.new_page()
        pagina.set_content(contenido_html)
        pagina.pdf(path=str(destino / f"{slug}.pdf"), format="A4", print_background=True)
        navegador.close()


if __name__ == "__main__":
    for slug, n in generar(pdf="--pdf" in sys.argv).items():
        print(f"{slug}: {n} temas")
