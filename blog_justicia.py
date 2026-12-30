"""Blog de Justicia (público desde el 14-12-2026): un blog POR OPOSICIÓN (Gestión Procesal,
Tramitación Procesal, Auxilio Judicial) más artículos generales de Justicia, y el selector de blog
«Administración del Estado / Justicia».

Todo sale de fuentes verificables:
  * Orden PJC/1411/2026, de 21 de diciembre (BOE de 30-12-2026, BOE-A-2026-27553): la convocatoria vigente.
  * Orden PJC/1549/2025, de 22 de diciembre (BOE de 30-12-2025, BOE-A-2025-27053): plazas, distribución territorial,
    tasas, requisitos, ejercicios, lenguas cooficiales, nombramiento (ver docs/bases-oposiciones-justicia.md).
  * Exámenes oficiales del Ministerio de Justicia ya cargados (datos_examenes/justicia/): preguntas, plantillas,
    reparto por temas y decisiones de vigencia.
Nada de sueldos, notas de corte ni calendarios históricos hasta tener el documento oficial (ver docs/pendientes-justicia.md).

Salida (bajo frontend/):
  blog/index.html                          selector (Estado / Justicia)
  blog/justicia/                           listado de Justicia, con filtro por oposición
  blog/<slug>/index.html                   artículos (los de este módulo y los de generar_contenido_justicia)
El listado del Estado (blog/administracion-del-estado/) es un fichero propio que se mantiene a mano.
"""
import json
import math
import os
import re

import generar_contenido_justicia as g
from generar_contenido_justicia import (BASES, BASES_2026, CITA_BASES, CITA_BASES_2026, CONVOCATORIAS, CUERPOS, DESTINO, GRUPOS, RAIZ, SITIO,
                                        _n, aviso, breadcrumb, cabecera, e, estadisticas, h2, min_aciertos, tabla,
                                        temas_de)

CLAVES = {"gestion-procesal": "GESTION", "tramitacion-procesal": "TRAMITACION", "auxilio-judicial": "AUXILIO"}
SLUGS = list(CUERPOS)

# ---------------------------------------------------------------------------
# Datos de la convocatoria (Orden PJC/1549/2025): anexo II (distribución territorial) y base 5.4 (tasas)
# ---------------------------------------------------------------------------
# (ámbito, (general, reserva) Gestión, Tramitación, Auxilio)
AMBITOS = [
    ("Andalucía", (84, 10), (117, 13), (47, 5)),
    ("Aragón", (20, 2), (32, 4), (28, 3)),
    ("Asturias", (23, 3), (34, 4), (8, 1)),
    ("Canarias", (39, 4), (65, 7), (26, 3)),
    ("Cantabria", (4, 0), (15, 2), (1, 0)),
    ("Cataluña", (112, 12), (163, 18), (10, 2)),
    ("Comunidad Valenciana", (74, 8), (91, 10), (27, 3)),
    ("Galicia", (0, 0), (31, 3), (23, 3)),
    ("La Rioja", (9, 1), (11, 1), (8, 0)),
    ("Madrid", (142, 17), (221, 25), (88, 10)),
    ("Navarra", (26, 3), (28, 3), (22, 3)),
    ("País Vasco", (20, 2), (42, 5), (13, 1)),
    ("Ministerio de la Presidencia, Justicia y Relaciones con las Cortes", (99, 11), (189, 21), (81, 9)),
]
INDICE = {"gestion-procesal": 0, "tramitacion-procesal": 1, "auxilio-judicial": 2}
TASAS = {"gestion-procesal": ("23,33", "11,67"), "tramitacion-procesal": ("15,57", "7,79"), "auxilio-judicial": ("11,66", "5,83")}
TITULACION = {
    "gestion-procesal": "Grado, Licenciatura, Diplomatura universitaria, Ingeniería Técnica, Arquitectura Técnica o equivalente (o estar en condiciones de obtenerlo)",
    "tramitacion-procesal": "Bachillerato o equivalente (o estar en condiciones de obtenerlo)",
    "auxilio-judicial": "Graduado en Educación Secundaria Obligatoria o equivalente (o estar en condiciones de obtenerlo)",
}
TEMAS_EJ1 = {"gestion-procesal": "los 68 temas del programa", "tramitacion-procesal": "los temas 1 a 31", "auxilio-judicial": "los 26 temas del programa"}


def plazas(slug):
    i = INDICE[slug]
    gen = sum(a[1 + i][0] for a in AMBITOS)
    res = sum(a[1 + i][1] for a in AMBITOS)
    return gen + res, gen, res


def filas_ambitos(slug):
    i = INDICE[slug]
    return [(a[0], a[1 + i][0], a[1 + i][1], a[1 + i][0] + a[1 + i][1]) for a in AMBITOS]


# ---------------------------------------------------------------------------
# Plantilla de artículo con FAQ
# ---------------------------------------------------------------------------
def articulo_faq(slug, titulo, descripcion, etiqueta, intro, cuerpo_html, faqs=(), cta_href="/borrador-oposiciones/", demo=None):
    ld = breadcrumb([("Inicio", f"{SITIO}/"), ("Blog", f"{SITIO}/blog/"), (titulo, f"{SITIO}/borrador-oposiciones/blog/{slug}/")])
    ld += g.article_ld(slug, titulo, descripcion)
    if faqs:
        entidades = ",\n".join(
            '    {\n      "@type": "Question",\n      "name": %s,\n      "acceptedAnswer": {\n        "@type": "Answer",\n        "text": %s\n      }\n    }'
            % (json.dumps(q, ensure_ascii=False), json.dumps(re.sub(r"<[^>]+>", "", a), ensure_ascii=False)) for q, a in faqs)
        ld += ('  <script type="application/ld+json">\n{\n  "@context": "https://schema.org",\n  "@type": "FAQPage",\n  "mainEntity": [\n'
               f'{entidades}\n  ]\n}}\n  </script>\n')
    h = cabecera(titulo, descripcion, f"blog/{slug}", ld)
    h += f'''    <p class="guia-migas"><a href="/">Inicio</a> / <a href="/blog/">Blog</a> / {e(titulo)}</p>
    <span class="guia-hero-etiqueta">{e(etiqueta)}</span>
    <h1>{e(titulo)}</h1>
    <p class="guia-intro">{intro}</p>
'''
    if demo:  # clave de la oposición: probar sin registro es la acción principal
        botones = (f'    <div class="guia-cta-fila"><a class="age-btn age-btn-primary" href="/demo/?oposicion={demo}">Pruébalo ahora, sin registrarte</a> '
                   '<a class="age-btn age-btn-outline" href="/login/?modo=registro">Crear cuenta gratis</a></div>\n')
        h += botones
    h += g.AVISO_BORRADOR + cuerpo_html
    if faqs:
        h += h2("informacion", "Preguntas frecuentes")
        for q, a in faqs:
            h += f"    <h3>{e(q)}</h3>\n    <p>{a}</p>\n"
    if demo:
        return h + botones + g.PIE
    h += (f'    <div class="guia-cta-fila"><a class="age-btn age-btn-primary" href="/login/?modo=registro">Empezar gratis</a> '
          f'<a class="age-btn age-btn-outline" href="{cta_href}">Ver las oposiciones</a></div>\n')
    return h + g.PIE


def esencial(items):
    return h2("trofeo", "Lo esencial en 30 segundos") + "    <ul>\n" + "".join(f"      <li>{x}</li>\n" for x in items) + "    </ul>\n"


def enlaces_cuerpo(slug, excepto=None):
    """Lista de enlaces a los demás artículos del mismo cuerpo (dentro del blog del cuerpo)."""
    filas = [a for a in registro() if CLAVES[slug] in a["cuerpos"] and a["slug"] != excepto]
    if not filas:
        return ""
    h = h2("libros", f"Más sobre {CUERPOS[slug]['corto']}")
    h += "    <ul>\n" + "".join(f'      <li><a href="/borrador-oposiciones/blog/{a["slug"]}/">{e(a["titulo"])}</a></li>\n' for a in filas) + "    </ul>\n"
    return h


# ---------------------------------------------------------------------------
# 0) Convocatoria 2026 (la vigente): un artículo para los tres cuerpos
# ---------------------------------------------------------------------------
def blog_convocatoria_2026():
    import datos_justicia as d
    conv, pi = d.CONVOCATORIA_2026, d.PI_2026
    claves = ("GESTION", "TRAMITACION", "AUXILIO")
    nombres = ("Gestión Procesal", "Tramitación Procesal", "Auxilio Judicial")
    libre = [d.OEP_2026_LIBRE[k] for k in claves]
    total = sum(x[2] for x in libre)
    total_pi = d.OEP_2026_PI["GESTION"][2] + d.OEP_2026_PI["TRAMITACION"][2]
    for i, k in enumerate(claves):  # el anexo II tiene que sumar lo que dice la orden
        if (sum(a[1 + i][0] for a in d.AMBITOS_2026), sum(a[1 + i][1] for a in d.AMBITOS_2026)) != libre[i][:2]:
            raise ValueError(f"El anexo II de 2026 no suma las plazas de {k}")
    mil = lambda n: f"{n:,}".replace(",", ".")

    h = g.cuenta_atras()
    h += esencial([
        f"<strong>{mil(total)} plazas de turno libre:</strong> {libre[0][2]} de Gestión Procesal, {mil(libre[1][2])} de Tramitación Procesal y {libre[2][2]} de Auxilio Judicial.",
        f"<strong>{total_pi} plazas de promoción interna:</strong> {d.OEP_2026_PI['GESTION'][2]} a Gestión y {d.OEP_2026_PI['TRAMITACION'][2]} a Tramitación.",
        f"<strong>Plazo:</strong> 20 días hábiles desde el día siguiente al BOE de {conv['fecha']}. Según nuestro cálculo, del 31-12-2026 al <strong>{conv['fin_plazo']}</strong>.",
        "<strong>Tasas (turno libre):</strong> Gestión 23,33 €, Tramitación 15,57 € y Auxilio 11,66 €.",
        "<strong>Cambios respecto a 2025:</strong> el primer ejercicio pasa de 100 a <strong>110 minutos</strong>, la ofimática de Tramitación es solo de <strong>Windows 11</strong> y cambia mucho el reparto por comunidades.",
        "<strong>Temario:</strong> el mismo que en 2025 (68, 37 y 26 temas).",
        "<strong>Fecha del examen:</strong> pendiente de publicación oficial.",
    ])
    botones = "".join(f'<a class="age-btn age-btn-outline" href="/demo/?oposicion={g.CLAVE_DEMO[s]}">Probar {e(CUERPOS[s]["corto"])} sin registrarte</a> '
                      for s in SLUGS)
    h += f'    <div class="guia-cta-fila">{botones}</div>\n'

    h += h2("calendario", "Qué se ha publicado")
    h += ('    <ul>\n'
          f'      <li><a href="{conv["url"]}" target="_blank" rel="noopener">{conv["orden"]} ({conv["boe"]})</a>: acceso libre a los tres cuerpos.</li>\n'
          f'      <li><a href="{pi["GESTION"]["url"]}" target="_blank" rel="noopener">{pi["GESTION"]["orden"]} ({pi["GESTION"]["boe"]})</a>: promoción interna a Gestión Procesal.</li>\n'
          f'      <li><a href="{pi["TRAMITACION"]["url"]}" target="_blank" rel="noopener">{pi["TRAMITACION"]["orden"]} ({pi["TRAMITACION"]["boe"]})</a>: promoción interna a Tramitación Procesal.</li>\n'
          '    </ul>\n'
          f'    <p>Las tres salen en el BOE de {conv["fecha"]}, dentro de la Oferta de Empleo Público 2026 (Real Decreto 387/2026).</p>\n')

    h += h2("grafico", "Plazas por cuerpo")
    h += tabla(["Cuerpo (turno libre)", "Cupo general", "Reserva discapacidad", "Total", "Ministerio", "Comunidades"],
               [(n, d.OEP_2026_LIBRE[k][0], d.OEP_2026_LIBRE[k][1], mil(d.OEP_2026_LIBRE[k][2]), d.OEP_2026_LIBRE_MINISTERIO[k][2], d.OEP_2026_LIBRE_CCAA[k][2])
                for k, n in zip(claves, nombres)])
    h += tabla(["Promoción interna", "Cupo general", "Reserva discapacidad", "Total", "Ministerio", "Comunidades"],
               [(n, d.OEP_2026_PI[k][0], d.OEP_2026_PI[k][1], d.OEP_2026_PI[k][2], d.OEP_2026_PI_MINISTERIO[k][2], d.OEP_2026_PI_CCAA[k][2])
                for k, n in (("GESTION", "Gestión Procesal"), ("TRAMITACION", "Tramitación Procesal"))])

    h += h2("mapa", "Plazas de turno libre por comunidad autónoma")
    h += tabla(["Ámbito", *nombres], [(a[0], *[a[1 + i][0] + a[1 + i][1] for i in range(3)]) for a in d.AMBITOS_2026]
               + [("Total", *[mil(x[2]) for x in libre])])
    h += aviso("Anexo II de la Orden PJC/1411/2026 (cupo general más reserva de discapacidad). Solo puedes presentarte por <strong>un ámbito</strong> y no se puede cambiar después. "
               "Este año no hay plazas de Gestión Procesal en Asturias ni en el País Vasco, ni de Tramitación en el País Vasco.")

    h += h2("calendario", "Plazos y calendario")
    h += ('    <ul>\n'
          f'      <li><strong>Solicitudes:</strong> veinte días hábiles desde el día siguiente a la publicación (base 4.7). La fecha de fin, {conv["fin_plazo_texto"]}, la hemos calculado descontando sábados, domingos, el 1 y el 6 de enero: compruébala al inscribirte.</li>\n'
          '      <li><strong>Lista provisional de admitidos:</strong> como máximo un mes después de cerrar el plazo (base 5.1), y diez días hábiles para subsanar (base 5.2).</li>\n'
          '      <li><strong>Examen:</strong> la fase de oposición tiene lugar dentro de los cinco meses siguientes a la publicación (base 7.2) y el examen se celebra en los 45 días siguientes a la lista definitiva de admitidos (base 8.1). La fecha concreta está pendiente de publicación oficial.</li>\n'
          '      <li>Los tres cuerpos se examinan el mismo día y a la misma hora (base 7.3). El Tribunal debe publicar un cronograma orientativo (base 7.4).</li>\n'
          '    </ul>\n')

    h += h2("lista", "Requisitos")
    h += ('    <ul>\n'
          '      <li>Nacionalidad española, 16 años cumplidos sin superar la jubilación forzosa, capacidad funcional y no estar inhabilitado ni separado del servicio (bases 3.2 a 3.7).</li>\n'
          + "".join(f'      <li><strong>{e(CUERPOS[s]["corto"])}:</strong> {e(TITULACION[s])}.</li>\n' for s in SLUGS) +
          '    </ul>\n')

    h += h2("lista", "Cómo inscribirte")
    h += ('    <ol>\n'
          '      <li>Consigue un <strong>certificado digital</strong> de persona física (base 4.6).</li>\n'
          '      <li>Entra en <a href="https://administracion.gob.es/PAG/ips" target="_blank" rel="noopener">Inscripción en Procesos Selectivos (IPS)</a> y rellena el <strong>modelo 790</strong>.</li>\n'
          '      <li>Elige cuerpo, ámbito territorial y, si te corresponde, el cupo de discapacidad.</li>\n'
          '      <li><strong>Paga la tasa</strong> dentro del plazo, o justifica la exención. Pagar no sustituye a presentar la solicitud.</li>\n'
          '      <li>Guarda el justificante y revisa la lista provisional.</li>\n'
          '    </ol>\n')
    h += tabla(["Cuerpo", "Turno libre", "Familia numerosa general", "Promoción interna", "Familia numerosa general"], [
        ("Gestión Procesal", "23,33 €", "11,67 €", "11,67 €", "5,84 €"),
        ("Tramitación Procesal", "15,57 €", "7,79 €", "7,79 €", "3,90 €"),
        ("Auxilio Judicial", "11,66 €", "5,83 €", "—", "—")])
    h += ('    <p><strong>Exentos</strong> (base 4.14): personas con discapacidad igual o superior al 33 %, demandantes de empleo desde al menos un mes antes del 30-12-2026 que cumplan las condiciones de las bases, familias numerosas de categoría especial y víctimas del terrorismo en los términos de la orden.</p>\n')

    h += h2("reloj", "El examen en 2026")
    filas = [(CUERPOS[s]["corto"], n, f"{p} (+{r})", f"{m} min", f"+{_n(v)} / −{_n(pe)}", f"{_n(mi)} de {_n(mx)}")
             for s in SLUGS for n, p, r, m, v, pe, mx, mi in BASES_2026[s]["ejercicios"]]
    filas.insert(2, ("Gestión Procesal", "Tercer ejercicio (desarrollo)", "5", "45 min", "hasta 5 por pregunta", "12,5 de 25"))
    h += tabla(["Cuerpo", "Ejercicio", "Preguntas (+reserva)", "Tiempo", "Acierto / fallo", "Mínimo"], filas)
    h += aviso("Anexos III, IV y V de la Orden PJC/1411/2026. Todos los ejercicios son eliminatorios y se hacen seguidos, en un único acto. Las respuestas en blanco no restan.")
    h += ('    <p>Para desempatar se mira la nota del primer ejercicio, después la del segundo y la del tercero, y por último la primera letra del primer apellido, empezando por la «B» (base 6.3).</p>\n'
          '    <p><a href="/borrador-oposiciones/blog/como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima/">Cuántos aciertos necesitas para aprobar →</a></p>\n')

    h += h2("graduacion", "Temario y cómo prepararte")
    h += ('    <p>El programa del anexo VI es el mismo que el de 2025, tema a tema, así que lo que hayas estudiado sigue valiendo: '
          + ", ".join(f'<a href="/borrador-oposiciones/{s}/">{e(CUERPOS[s]["corto"])} ({len(CUERPOS[s]["lista"])} temas)</a>' for s in SLUGS)
          + '. Para practicar con preguntas reales: '
          + ", ".join(f'<a href="/borrador-oposiciones/blog/{slug_examen(s)}/">examen de {e(CUERPOS[s]["corto"])}</a>' for s in SLUGS) + '.</p>\n')
    # La convocatoria ya ha salido: aquí el formulario sirve para las listas y la fecha del examen.
    h += g.avisame(",".join(g.CLAVE_DEMO[s] for s in SLUGS), f"/blog/{g.ARTICULO_2026}/", "Avísame de las listas y la fecha del examen")
    faqs = [
        ("¿Cuántas plazas de Justicia se convocan en 2026?", f"{mil(total)} plazas de turno libre: {libre[0][2]} de Gestión Procesal, {mil(libre[1][2])} de Tramitación Procesal y {libre[2][2]} de Auxilio Judicial. Además, {total_pi} de promoción interna."),
        ("¿Hasta cuándo puedo inscribirme?", f"El plazo es de 20 días hábiles desde el día siguiente al BOE de {conv['fecha']}. Según nuestro cálculo termina el {conv['fin_plazo_texto']}."),
        ("¿Cuándo es el examen?", "La fecha está pendiente de publicación oficial. Las bases dicen que la fase de oposición tiene lugar dentro de los cinco meses siguientes a la publicación de la convocatoria."),
        ("¿Ha cambiado el temario?", "No: el programa de 2026 es el mismo que el de 2025. Cambian el tiempo del primer ejercicio (110 minutos) y la versión de Windows del tercer ejercicio de Tramitación."),
        ("¿Puedo presentarme a dos cuerpos?", "Los tres procesos se celebran el mismo día y a la misma hora, así que en la práctica solo puedes examinarte de uno."),
    ]
    return g.ARTICULO_2026, articulo_faq(
        g.ARTICULO_2026, "Convocatoria de Justicia 2026: plazas, plazo, tasas y examen",
        f"Convocatoria de Auxilio, Tramitación y Gestión Procesal (BOE {conv['fecha']}): {mil(total)} plazas de turno libre por comunidad, plazo hasta el {conv['fin_plazo']}, tasas, requisitos, inscripción y examen.",
        "Convocatoria",
        "Lo publicado en el BOE para los tres cuerpos generales de Justicia: plazas por comunidad, plazo, tasas, requisitos, cómo inscribirte y qué cambia en el examen.", h, faqs)


# ---------------------------------------------------------------------------
# 1) Convocatoria 2025 de cada cuerpo (anterior a la de 2026; su proceso sigue abierto)
# ---------------------------------------------------------------------------
def slug_convocatoria(slug):
    return f"convocatoria-{slug}-orden-pjc-1549-2025"


def blog_convocatoria(slug):
    cu = CUERPOS[slug]
    total, gen, res = plazas(slug)
    tasa, tasa_fn = TASAS[slug]
    ejercicios = BASES[slug]["ejercicios"]
    n_ej = len(cu["ejercicios"])
    if (total, res) != (BASES[slug]["plazas"], BASES[slug]["reserva"]):
        raise ValueError(f"Las plazas por ámbito de {slug} no suman las de las bases")
    corto = cu["corto"]
    h = esencial([
        f"<strong>Plazas:</strong> {total} de turno libre ({gen} de cupo general y {res} reservadas a personas con discapacidad igual o superior al 33 %), "
        "repartidas entre el Ministerio de Justicia y 12 comunidades autónomas (Real Decreto 651/2025, OEP 2025).",
        f"<strong>Tasa:</strong> {tasa} € ({tasa_fn} € para familias numerosas de categoría general). Exentas las personas con discapacidad ≥ 33 %, los demandantes de empleo en las condiciones de las bases y las familias numerosas de categoría especial.",
        f"<strong>Título:</strong> {e(TITULACION[slug])}.",
        "<strong>Solicitud:</strong> solo electrónica (modelo 790 en el servicio IPS, con certificado digital), en 20 días hábiles desde el día siguiente a la publicación en el BOE (30-12-2025).",
        f"<strong>Examen:</strong> {n_ej} ejercicios eliminatorios el mismo día; el primero es un test de 100 preguntas en 100 minutos.",
        "<strong>Importante:</strong> solo puedes concurrir por <strong>un ámbito territorial</strong> y no se puede cambiar después de presentar la solicitud.",
        ("<strong>Estado:</strong> examen ordinario celebrado el 03-10-2026; el 18-12-2026 el Tribunal publicó las notas de los ejercicios 1 y 2 "
         f'(<a href="/borrador-oposiciones/blog/notas-auxilio-judicial-pjc-1549-2025-resultados-y-nota-de-corte/">ver resultados →</a>); falta la lista de aprobados.'
         if slug == "auxilio-judicial" else
         ("<strong>Estado:</strong> examen ordinario celebrado el 03-10-2026; el 21-12-2026 se publicaron las notas de los ejercicios 1 y 2 (acuerdo del Tribunal de 18-12-2026) "
          f'(<a href="/borrador-oposiciones/blog/notas-gestion-procesal-pjc-1549-2025-resultados-y-nota-de-corte/">ver resultados →</a>); falta el tercer ejercicio y la lista de aprobados.'
          if slug == "gestion-procesal" else
          "<strong>Estado:</strong> examen ordinario celebrado el 03-10-2026; a 19-12-2026 solo se han publicado las plantillas.")),
    ])
    import blog_justicia_extra as x  # import tardío
    fila = next(f for f in x.cargar("calendario.json")["cuerpos"][{"GESTION": "gestion", "TRAMITACION": "tramitacion", "AUXILIO": "auxilio"}[CLAVES[slug]]]["tabla"]["filas"] if "1549" in f[0])
    h += h2("calendario", "Fechas clave del proceso")
    h += x.tabla_md(["Hito", "Fecha"], [
        ("Publicación en el BOE", "30-12-2025"), ("Fin del plazo de solicitudes", fila[2]), ("Primer ejercicio (examen ordinario)", fila[3]),
        ("Plantilla provisional", fila[4]), ("Plantilla definitiva", fila[5]), ("Examen de incidencias", "19-11-2026"),
        ("Notas de los ejercicios", "Publicadas el 18-12-2026 (aptos y no aptos de los ejercicios 1 y 2)" if slug == "auxilio-judicial"
         else "Publicadas el 21-12-2026, acuerdo del Tribunal de 18-12-2026 (aptos y no aptos de los ejercicios 1 y 2)" if slug == "gestion-procesal"
         else "Pendiente: a 19-12-2026 no se han publicado notas"),
        ("Lista de aprobados", "Pendiente: falta el tercer ejercicio y la lista de aprobados con la nota final" if slug == "gestion-procesal"
         else "Pendiente: a 19-12-2026 no se ha publicado la lista de aprobados con la nota final")])
    h += aviso("Fechas de los acuerdos del Tribunal Calificador Único y de la convocatoria (BOE-A-2025-27053), leídas el "
               + ("22-12-2026" if slug == "gestion-procesal" else "19-12-2026") + ". "
               f'<a href="/borrador-oposiciones/blog/{x.slug_calendario(slug)}/">Calendario de las seis últimas convocatorias →</a>')
    h += h2("calendario", "Qué es esta convocatoria")
    h += (f'    <p>La <strong>{CITA_BASES}</strong>, convoca conjuntamente los procesos selectivos de acceso libre a los cuerpos de Gestión Procesal y Administrativa ({BASES["gestion-procesal"]["plazas"]} plazas), '
          f'Tramitación Procesal y Administrativa ({BASES["tramitacion-procesal"]["plazas"]}) y Auxilio Judicial ({BASES["auxilio-judicial"]["plazas"]}). '
          f'Este artículo recoge lo que afecta al cuerpo de <strong>{e(cu["nombre"])}</strong> (grupo {cu["grupo"]}). '
          'Los tres procesos se celebran el mismo día y a la misma hora, y el primer ejercicio se realiza dentro de los tres meses siguientes a la publicación (base 7.1).</p>\n')
    h += aviso("Esta es la convocatoria de 2025: su plazo de solicitudes terminó el 29-01-2026 y el proceso sigue en curso. "
               f'Ya hay una convocatoria más reciente, publicada el 30-12-2026: <a href="/borrador-oposiciones/blog/{g.ARTICULO_2026}/">convocatoria de Justicia 2026 →</a>')
    h += h2("lista", "Requisitos para presentarte")
    h += ('    <p>Hay que cumplirlos el último día del plazo de solicitudes y mantenerlos hasta la toma de posesión (bases 4.1 a 4.6):</p>\n'
          '    <ul>\n'
          '      <li><strong>Nacionalidad española.</strong></li>\n'
          '      <li><strong>Edad:</strong> 16 años cumplidos y no haber alcanzado la edad legal de jubilación forzosa.</li>\n'
          f'      <li><strong>Titulación:</strong> {e(TITULACION[slug])}. Si es extranjera, credencial de homologación o certificado de equivalencia.</li>\n'
          '      <li><strong>Capacidad funcional</strong> para las funciones del cuerpo.</li>\n'
          '      <li><strong>Habilitación:</strong> no haber sido condenado por delito doloso a pena privativa de libertad (salvo cancelación de antecedentes o rehabilitación), no estar separado del servicio de ninguna Administración ni inhabilitado, y no ser ya funcionario de carrera del mismo cuerpo.</li>\n'
          '    </ul>\n')
    h += h2("reloj", "El examen: ejercicios, tiempos y puntuación")
    h += tabla(["Ejercicio", "Preguntas", "Tiempo", "Acierto / fallo", "Máximo", "Mínimo"],
               [(n, f"{p} (+{r} reserva)", f"{m} min", f"+{_n(v)} / −{_n(pe)}", f"{_n(mx)} pts", f"{_n(mi)} pts") for n, p, r, m, v, pe, mx, mi in ejercicios])
    h += "    <ul>\n"
    for nombre, texto in cu["ejercicios"]:
        h += f"      <li><strong>{e(nombre)}:</strong> {e(texto.replace('Windows 11', 'Windows 10 y 11'))}</li>\n"
    h += "    </ul>\n"
    h += ('    <p>Las preguntas en blanco no puntúan y las de respuesta múltiple cuentan como fallo. Si el Tribunal anula preguntas ordinarias, las sustituye por las de reserva por su orden. '
          f'La nota final es la suma de {"los tres ejercicios" if n_ej == 3 else "los dos ejercicios"}.</p>\n')
    h += '    <p><a href="/borrador-oposiciones/blog/como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima/">Cuántos aciertos necesitas para aprobar →</a></p>\n'
    h += h2("mapa", "Plazas por ámbito territorial")
    filas = filas_ambitos(slug)
    h += tabla(["Ámbito", "Cupo general", "Reserva discapacidad", "Total"], filas + [("Total", gen, res, total)])
    h += aviso("Anexo II de la Orden PJC/1549/2025. «Ámbito» es el territorio por el que concurres: el Ministerio de Justicia (territorio sin competencias transferidas) o una comunidad autónoma con competencias en medios personales. "
               + ("Galicia no ofertaba plazas de Gestión Procesal en esta convocatoria. " if slug == "gestion-procesal" else "")
               + "Las plazas desiertas de un ámbito no se acumulan a otro.")
    h += h2("informacion", "Cómo elegir ámbito territorial")
    h += ('    <ul>\n'
          '      <li><strong>Solo puedes elegir uno</strong> y, si apruebas, el destino será <strong>obligatoriamente una vacante de ese ámbito</strong> (bases 1.1 y 1.3).</li>\n'
          '      <li><strong>No se puede modificar</strong> una vez presentada la solicitud inicial (base 1.4).</li>\n'
          '      <li>Puedes examinarte en una sede distinta a la de tu ámbito: el Ministerio puede agrupar territorios solo a efectos de organizar el examen.</li>\n'
          '      <li>Si en un ámbito quedan plazas sin cubrir, el Ministerio puede hacer un <strong>llamamiento</strong> a quienes sacaron al menos el 50 % de la nota máxima del último ejercicio y no aprobaron, ordenados por su nota (base 1.3).</li>\n'
          '      <li>En ámbitos con lengua cooficial o derecho civil propio se puede puntuar el conocimiento de la lengua, solo para ordenar a los aprobados de ese ámbito: <a href="/borrador-oposiciones/blog/lenguas-cooficiales-derecho-civil-foral-oposiciones-justicia/">cómo funciona</a>.</li>\n'
          '    </ul>\n')
    h += h2("lista", "Cómo inscribirte paso a paso")
    h += ('    <ol>\n'
          '      <li>Ten a mano un <strong>certificado digital</strong> de persona física (la solicitud es solo electrónica).</li>\n'
          '      <li>Entra en el servicio de <strong>Inscripción en Pruebas Selectivas (IPS)</strong> del Punto de Acceso General y abre el modelo 790 de esta convocatoria.</li>\n'
          f'      <li>Elige el <strong>cuerpo ({e(corto)})</strong>, el <strong>ámbito territorial</strong> y, si procede, el <strong>cupo de discapacidad</strong> (quien se presenta por el cupo de reserva solo puede presentarse por él).</li>\n'
          '      <li>Adjunta, si procede, la documentación de exención o reducción de tasa y el dictamen técnico para adaptaciones por discapacidad.</li>\n'
          f'      <li><strong>Paga la tasa</strong> en el mismo trámite ({tasa} €). Pagarla no sustituye a presentar la solicitud: sin solicitud en plazo quedas excluido.</li>\n'
          '      <li>Guarda el justificante. Si hay una incidencia técnica, 060 o el formulario de incidencias del servicio IPS.</li>\n'
          '    </ol>\n')
    h += '    <p><a href="/borrador-oposiciones/blog/como-inscribirse-oposicion-justicia-ips-ambito-y-tasas/">Guía completa de inscripción en Justicia →</a></p>\n'
    h += h2("graduacion", "Temario")
    cu_bloques = ", ".join(f"{t} ({fin - ini + 1})" for t, ini, fin in cu["bloques"])
    h += (f'    <p>El examen se basa en el programa oficial de la convocatoria: {len(cu["lista"])} temas en {len(cu["bloques"])} bloques — {e(cu_bloques)}. '
          f'El primer ejercicio cubre {TEMAS_EJ1[slug]}. <a href="/borrador-oposiciones/{slug}/">Ver el temario completo →</a></p>\n')
    h += h2("calendario", "Desempate y nombramiento")
    h += ('    <p>Si hay empate en la nota total, se resuelve por la nota del primer ejercicio, luego del segundo'
          + (", luego del tercero" if n_ej == 3 else "") +
          ' y, por último, por la letra «U» del primer apellido (Resolución de 28 de julio de 2025 de la Secretaría de Estado de Función Pública). '
          'Aprobar todos los ejercicios no basta: hay que quedar dentro del número de plazas de tu ámbito (base 7.4). '
          'Los aprobados presentan documentación en 10 días hábiles y son nombrados funcionarios de carrera por orden del Ministerio, sin curso selectivo previsto en las bases.</p>\n')
    h += '    <p><a href="/borrador-oposiciones/blog/que-pasa-despues-de-aprobar-oposicion-justicia/">Qué pasa después de aprobar →</a></p>\n'
    h += enlaces_cuerpo(slug, slug_convocatoria(slug))
    faqs = [
        (f"¿Cuántas plazas tenía la convocatoria de {corto}?", f"{total} plazas de turno libre: {gen} de cupo general y {res} reservadas a personas con discapacidad igual o superior al 33 %, según la Orden PJC/1549/2025 (BOE de 30-12-2025)."),
        (f"¿Cuánto cuesta presentarse a {corto}?", f"La tasa es de {tasa} euros ({tasa_fn} euros para familias numerosas de categoría general). Están exentas las personas con discapacidad igual o superior al 33 %, los demandantes de empleo que cumplan las condiciones de las bases y las familias numerosas de categoría especial."),
        (f"¿Qué título hace falta para {corto}?", f"{TITULACION[slug][0].upper() + TITULACION[slug][1:]}."),
        ("¿Puedo cambiar de ámbito territorial después de inscribirme?", "No. Las bases (1.4) establecen que no se admite modificar el ámbito territorial elegido una vez presentada la solicitud inicial, y que el destino será siempre dentro de ese ámbito."),
        ("¿Hay curso selectivo?", "Las bases de la Orden PJC/1549/2025 no prevén curso selectivo: tras aprobar y presentar la documentación, los aspirantes son nombrados funcionarios de carrera mediante orden del Ministerio."),
    ]
    return slug_convocatoria(slug), articulo_faq(
        slug_convocatoria(slug), f"Convocatoria 2025 de {corto} (Orden PJC/1549/2025): plazas, tasa, requisitos y examen",
        f"La convocatoria de turno libre de 2025 de {cu['nombre']}: {total} plazas por ámbito, tasa de {tasa} €, requisitos, ejercicios y elección de ámbito.",
        "Convocatoria",
        f"Resumen de la convocatoria de turno libre de 2025 de {e(cu['nombre'])}, leída directamente del BOE: plazas por comunidad, tasa, requisitos, ejercicios, inscripción y elección de ámbito.",
        h, faqs)


# ---------------------------------------------------------------------------
# 2) Examen resuelto: 15 preguntas del primer ejercicio de PJC/1549/2025
# ---------------------------------------------------------------------------
def slug_examen(slug):
    return f"examen-{slug}-pjc-1549-2025-preguntas-y-solucionario"


def _preguntas_muestra(slug, conv="pjc_1549_2025", cuantas=15):
    clave = g.CLAVE_ARCHIVO[slug]
    base = os.path.join(RAIZ, "datos_examenes", "justicia")
    ex = json.load(open(os.path.join(base, f"justicia_{clave}_{conv}_ordinario_ej1.json"), encoding="utf-8"))
    temas = json.load(open(os.path.join(base, f"temas_{clave}.json"), encoding="utf-8"))
    vig = json.load(open(os.path.join(base, f"vigencia_{clave}.json"), encoding="utf-8"))
    cu = CUERPOS[slug]
    validas = []
    for p in ex["preguntas"]:
        n = p["numero"]
        k = f"{conv}|ordinario|1|{n}"
        if n > 100 or p["anulada"] or p["reserva"] or k not in temas:
            continue
        if k in vig and vig[k]["estado"] != "vigente":
            continue
        m = re.match(r"bloque_(\d+)-tema_(\d+)", temas[k]["tema"])
        t = cu["bloques"][int(m[1]) - 1][1] + int(m[2]) - 1
        validas.append((n, p, t))
    paso = len(validas) / cuantas
    return [validas[int(i * paso)] for i in range(cuantas)], len(validas)


def blog_examen(slug):
    cu = CUERPOS[slug]
    muestra, validas = _preguntas_muestra(slug)
    corto = cu["corto"]
    h = esencial([
        "Examen oficial del <strong>primer ejercicio</strong> de la Orden PJC/1549/2025 (modelo A del Ministerio de Justicia): 100 preguntas más 4 de reserva.",
        f"Aquí tienes <strong>{len(muestra)} preguntas reales</strong>, repartidas a lo largo del examen, con la respuesta de la plantilla definitiva y el tema del programa al que pertenecen.",
        "Hemos dejado fuera las preguntas anuladas y las que dependen de normas ya modificadas, para que no estudies algo que hoy no es correcto.",
        "Puedes practicar el examen completo, con corrección automática y por temas, en Test Oficial.",
    ])
    h += h2("libros", f"{len(muestra)} preguntas del examen de {corto}")
    for i, (n, p, t) in enumerate(muestra, 1):
        h += f'    <div class="guia-bloque-resumen" style="display:block;margin:14px 0;padding:14px 16px">\n'
        h += f'      <p><strong>Pregunta {n}.</strong> {e(p["pregunta"])}</p>\n      <ol type="A" style="margin:6px 0 8px 20px">\n'
        h += "".join(f"        <li>{e(txt)}</li>\n" for txt in (p["opciones"][k] if isinstance(p["opciones"], dict) else p["opciones"][j] for j, k in enumerate("ABCD")))
        h += (f'      </ol>\n      <p><strong>Respuesta correcta: {p["respuesta_correcta"]}.</strong> '
              f'<span class="guia-seccion-sub">Tema {t}: {e(cu["cortos"][t - 1])}.</span></p>\n    </div>\n')
    h += h2("informacion", "Cómo sacarle partido")
    h += ('    <ul>\n'
          '      <li><strong>Hazlo cronometrado:</strong> 100 preguntas en 110 minutos, como en la convocatoria de 2026 (en el examen de 2026 fueron 100 minutos). En la web, el botón «Simulacro oficial» lo prepara con un clic.</li>\n'
          f'      <li><strong>Apunta el tema</strong> de cada fallo y vuelve al temario de {e(corto)}: casi todas las preguntas citan un artículo concreto.</li>\n'
          '      <li><strong>Revisa las anuladas</strong> y la plantilla definitiva: la provisional puede cambiar.</li>\n'
          '    </ul>\n')
    h += aviso(f"Preguntas extraídas del cuadernillo oficial (modelo A) y de la plantilla definitiva publicados por el Ministerio de Justicia. Se muestran {len(muestra)} de las {validas} preguntas vigentes y evaluables del examen.")
    h += f'    <p><a href="/borrador-oposiciones/blog/examenes-{slug}-2024-2026-que-temas-caen/">Qué temas caen en {e(corto)} →</a></p>\n'
    h += enlaces_cuerpo(slug, slug_examen(slug))
    faqs = [
        (f"¿Dónde puedo ver el examen oficial de {corto}?", "El Ministerio de Justicia publica en su web los cuadernillos y las plantillas de cada ejercicio. En Domina tu Opo tienes las preguntas cargadas para practicarlas con corrección automática."),
        ("¿Cuántas preguntas tiene el primer ejercicio?", "100 preguntas evaluables con cuatro respuestas, más 4 de reserva que solo puntúan si el Tribunal anula alguna ordinaria. Duró 100 minutos; en la convocatoria de 2026 son 110."),
        ("¿Cuánto resta un fallo?", "0,15 puntos, una cuarta parte de lo que vale un acierto (0,60). Las preguntas en blanco no restan."),
    ]
    return slug_examen(slug), articulo_faq(
        slug_examen(slug), f"Examen {corto} (PJC/1549/2025): preguntas y solucionario",
        f"{len(muestra)} preguntas reales del primer ejercicio de {cu['nombre']} con la respuesta de la plantilla oficial y el tema al que corresponde.",
        "Examen resuelto",
        f"Las preguntas reales del examen de 2026 de {e(cu['nombre'])}, con la respuesta correcta y el tema del programa, para que veas cómo pregunta el Tribunal.", h, faqs,
        demo=g.CLAVE_DEMO[slug])


# ---------------------------------------------------------------------------
# 3) Plan de estudio por cuerpo (con el peso real de cada materia en los exámenes cargados)
# ---------------------------------------------------------------------------
def slug_plan(slug):
    return f"plan-de-estudio-{slug}"


def _grupos_para_plan(slug):
    """[(materia, nº de temas, preguntas en 3 exámenes)] — Gestión usa sus grupos propios."""
    if slug == "gestion-procesal":
        por_grupo, _ = g.estadisticas_gestion()
        grupos = g.GRUPOS_GESTION
    else:
        por_grupo, _, _ = estadisticas(slug)
        grupos = GRUPOS[slug]
    return [(n, fin - ini + 1, sum(por_grupo[k][n] for k, _ in CONVOCATORIAS)) for n, ini, fin in grupos]


def blog_plan(slug):
    cu = CUERPOS[slug]
    grupos = _grupos_para_plan(slug)
    total_preg = sum(x[2] for x in grupos)
    total_temas = sum(x[1] for x in grupos)
    corto = cu["corto"]
    filas = [(n, t, f"{pr / total_preg * 100:.0f} %", f"{pr / total_preg * 100 / t:.1f} %") for n, t, pr in grupos]
    ritmos = [(r, math.ceil(total_temas / r)) for r in (2, 3, 4)]
    h = esencial([
        f"El temario de {corto} tiene <strong>{len(cu['lista'])} temas</strong>; el primer ejercicio cubre {TEMAS_EJ1[slug]}.",
        "Estudia en <strong>cuatro fases</strong>: primera vuelta con tests por tema, segunda vuelta con los fallos, repaso espaciado y simulacros cronometrados.",
        "Reparte el tiempo según el <strong>peso real</strong> de cada materia en los últimos exámenes oficiales, sin dejar ninguna a cero.",
        "El plan es orientativo: lo que cuenta es la constancia y medir tu nota con simulacros.",
    ])
    h += h2("grafico", "Qué pesa cada materia en el examen")
    h += tabla(["Materia", "Temas", "Peso en 3 exámenes", "Peso medio por tema"], filas)
    h += aviso("Peso calculado con las preguntas del primer ejercicio de PJC/64/2024, PJC/1437/2024 y PJC/1549/2025 ya clasificadas por tema. Es una estimación propia, no una cifra oficial: úsala para priorizar, no para descartar temas.")
    h += h2("calendario", "Las cuatro fases")
    h += ('    <ol>\n'
          '      <li><strong>Primera vuelta (lectura + test por tema).</strong> Lee el tema en el temario oficial, subraya los artículos clave y haz un test de ese tema el mismo día. Empieza por las materias de mayor peso.</li>\n'
          '      <li><strong>Segunda vuelta (fallos).</strong> Repasa solo lo que has fallado: preguntas falladas, tarjetas de memoria y resúmenes propios.</li>\n'
          '      <li><strong>Repaso espaciado.</strong> Cada semana, un test mixto de los temas ya vistos para que no se olviden los primeros.</li>\n'
          '      <li><strong>Simulacros.</strong> Los últimos meses, un simulacro oficial por semana: 100 preguntas en 110 minutos, con la nota calculada como en el examen real.</li>\n'
          '    </ol>\n')
    h += h2("reloj", "¿Cuánto dura la primera vuelta?")
    h += (f'    <p>Depende de cuántos temas completes por semana. Con {total_temas} temas en la primera vuelta:</p>\n')
    h += tabla(["Ritmo", "Duración de la primera vuelta"], [(f"{r} temas por semana", f"{s} semanas") for r, s in ritmos])
    h += ('    <p>Súmale el tiempo de segunda vuelta, repaso y simulacros: la primera vuelta es solo el principio. '
          'Si estudias a la vez que trabajas, el ritmo realista es el que puedas mantener durante meses.</p>\n')
    h += h2("informacion", "Pautas para cada tipo de materia")
    if slug == "tramitacion-procesal":
        h += ('    <ul>\n      <li><strong>Organización del Estado y de la Administración de Justicia (temas 1-15):</strong> memoria y precisión: órganos, competencias y cuerpos.</li>\n'
              '      <li><strong>Derecho procesal (16-31):</strong> la parte más extensa: procedimientos, plazos y resoluciones.</li>\n'
              '      <li><strong>Ofimática (32-37):</strong> es el tercer ejercicio; practica en Windows 11 y Microsoft 365 de escritorio, no solo teoría.</li>\n    </ul>\n')
    elif slug == "gestion-procesal":
        h += ('    <ul>\n      <li><strong>Organización del Estado y de la Administración de Justicia:</strong> memoria y precisión.</li>\n'
              '      <li><strong>Derecho procesal (civil, penal, contencioso, laboral):</strong> es lo que más pesa. Estudia cada procedimiento por fases y con sus plazos.</li>\n'
              '      <li><strong>Tercer ejercicio (desarrollo):</strong> practica escribir a mano, con límite de tiempo (45 minutos para 5 preguntas de los temas 17-39 y 43-67).</li>\n    </ul>\n')
    else:
        h += ('    <ul>\n      <li><strong>Organización del Estado y de la Administración de Justicia (1-15):</strong> concentra la mayor parte del primer ejercicio.</li>\n'
              '      <li><strong>Derecho procesal (16-26):</strong> menos temas, pero base del segundo ejercicio.</li>\n'
              '      <li><strong>Segundo ejercicio (casos prácticos):</strong> 40 preguntas sobre 2 casos de diligencia judicial en 60 minutos; practica con casos reales.</li>\n    </ul>\n')
    h += f'    <p><a href="/borrador-oposiciones/{slug}/">Guía y temario de {e(corto)} →</a></p>\n'
    h += enlaces_cuerpo(slug, slug_plan(slug))
    faqs = [
        (f"¿Cuánto se tarda en preparar {corto}?", "Depende de tu punto de partida y de las horas semanales. Con el plan de cuatro fases y un ritmo constante, la primera vuelta del temario se calcula dividiendo los temas entre los que completes por semana; después faltan segunda vuelta, repaso y simulacros."),
        ("¿Qué temas son más importantes?", "Los que más pesan en los exámenes oficiales de las últimas convocatorias. En la tabla de este artículo tienes el peso por materia calculado con las preguntas reales."),
        ("¿Conviene hacer simulacros?", "Sí: el simulacro oficial reproduce el primer ejercicio (100 preguntas en 110 minutos) y te permite medir tu nota con la penalización real."),
    ]
    return slug_plan(slug), articulo_faq(
        slug_plan(slug), f"Plan de estudio de {corto}: cómo organizar el temario",
        f"Plan de estudio para {cu['nombre']}: peso de cada materia en los exámenes oficiales, cuatro fases de estudio y cuánto dura la primera vuelta según tu ritmo.",
        "Plan de estudio",
        f"Cómo repartir el tiempo entre los {len(cu['lista'])} temas de {e(cu['nombre'])} según lo que realmente pesa en el examen.", h, faqs)


# ---------------------------------------------------------------------------
# 4) Temario de Tramitación y Auxilio (el de Gestión ya existe en generar_contenido_justicia)
# ---------------------------------------------------------------------------
def slug_temario(slug):
    return {"gestion-procesal": "temario-gestion-procesal-68-temas", "tramitacion-procesal": "temario-tramitacion-procesal-37-temas",
            "auxilio-judicial": "temario-auxilio-judicial-26-temas"}[slug]


def blog_temario(slug):
    cu = CUERPOS[slug]
    corto = cu["corto"]
    bloques = temas_de(slug)
    h = esencial([
        f"{len(cu['lista'])} temas en {len(cu['bloques'])} bloques: " + "; ".join(f"<strong>{e(t)}</strong> ({fin - ini + 1})" for t, ini, fin in cu["bloques"]) + ".",
        "Programa oficial de la Orden PJC/1411/2026 (BOE de 30 de diciembre de 2026), el mismo que en 2025.",
        f"El primer ejercicio cubre {TEMAS_EJ1[slug]}.",
    ])
    h += h2("libros", f"Los {len(cu['lista'])} temas, uno a uno")
    for num, titulo, temas in bloques:
        h += f'    <h3>Bloque {g.ROMANOS[num - 1]}. {e(titulo)}</h3>\n    <ol start="{temas[0][0]}">\n'
        h += "".join(f"      <li>{e(corto_t)}</li>\n" for _n_, _t, corto_t in temas)
        h += "    </ol>\n"
    h += aviso(f"Etiquetas cortas de los temas; el enunciado literal está en la <a href=\"/borrador-oposiciones/{slug}/\">guía de {e(corto)}</a>.")
    h += enlaces_cuerpo(slug, slug_temario(slug))
    return slug_temario(slug), g.articulo(
        slug_temario(slug), f"Temario de {corto} 2026: los {len(cu['lista'])} temas por bloques",
        f"Los {len(cu['lista'])} temas del programa oficial de {cu['nombre']} (Orden PJC/1411/2026), agrupados por bloques.",
        "Temario", f"El programa oficial de {e(cu['nombre'])} tiene {len(cu['lista'])} temas. Aquí los tienes agrupados por bloques, con etiquetas cortas.", h)


# ---------------------------------------------------------------------------
# 5) Artículos generales de Justicia
# ---------------------------------------------------------------------------
def blog_inscribirse():
    slug = "como-inscribirse-oposicion-justicia-ips-ambito-y-tasas"
    h = esencial([
        "La solicitud es <strong>solo electrónica</strong>: modelo 790 en el servicio IPS del Punto de Acceso General, con certificado digital de persona física.",
        "Plazo: <strong>20 días hábiles</strong> desde el día siguiente a la publicación de la convocatoria en el BOE. Fuera de plazo, exclusión.",
        "Eliges <strong>cuerpo</strong>, <strong>ámbito territorial</strong> (no se puede cambiar) y, si procede, <strong>cupo de discapacidad</strong> (si lo eliges, solo puedes presentarte por él).",
        "Tasas (convocatoria de 2026): Gestión 23,33 €, Tramitación 15,57 € y Auxilio 11,66 €; con reducción del 50 % para familias numerosas de categoría general.",
        f'<strong>Convocatoria abierta:</strong> la de 2026 (BOE de 30-12-2026). Según nuestro cálculo, el plazo termina el 29-01-2027. <a href="/borrador-oposiciones/blog/{g.ARTICULO_2026}/">Ver la convocatoria →</a>',
    ])
    h += h2("lista", "Paso a paso")
    h += ('    <ol>\n'
          '      <li><strong>Lee las bases.</strong> Cada convocatoria concreta plazos, tasas y ámbitos: la de 2026 es la Orden PJC/1411/2026 (BOE-A-2026-27553).</li>\n'
          '      <li><strong>Consigue el certificado digital</strong> (o DNI electrónico con lector). Los sistemas de firma admitidos son los que determine el servicio IPS en cada momento.</li>\n'
          '      <li><strong>Rellena el modelo 790</strong> en IPS: datos personales, cuerpo, ámbito, cupo y, si quieres puntuar la lengua cooficial, márcalo en la instancia.</li>\n'
          '      <li><strong>Adjunta documentación</strong> solo si la necesitas: exención o reducción de tasa y dictamen técnico facultativo si pides adaptaciones por discapacidad.</li>\n'
          '      <li><strong>Paga la tasa</strong> en el mismo trámite. No sustituye a la solicitud: si no la presentas en plazo, quedas fuera.</li>\n'
          '      <li><strong>Guarda el justificante</strong> y revisa las listas de admitidos y excluidos cuando se publiquen.</li>\n'
          '    </ol>\n')
    h += h2("informacion", "Tasas, exenciones y reducciones")
    h += tabla(["Cuerpo", "Tasa", "Familia numerosa (categoría general)"],
               [(CUERPOS[s]["corto"], f"{TASAS[s][0]} €", f"{TASAS[s][1]} €") for s in SLUGS])
    h += ('    <p>Estás <strong>exento</strong> de la tasa si:</p>\n    <ul>\n'
          '      <li>tienes una discapacidad igual o superior al 33 % (con certificado, que no hace falta si se reconoció en alguna comunidad autónoma adherida a la verificación de datos);</li>\n'
          '      <li>eres demandante de empleo al menos un mes antes de la convocatoria, no has rechazado oferta adecuada ni acciones de formación y no superas el salario mínimo interprofesional en rentas;</li>\n'
          '      <li>perteneces a una familia numerosa de categoría especial (100 %); con categoría general, reducción del 50 %;</li>\n'
          '      <li>eres víctima del terrorismo, o cónyuge o hijo en los términos de las bases.</li>\n'
          '    </ul>\n')
    h += h2("mapa", "Elegir ámbito territorial: lo que dicen las bases")
    h += ('    <ul>\n'
          '      <li>Solo un ámbito por cuerpo y no se puede modificar después.</li>\n'
          '      <li>El destino, si apruebas, será una vacante de ese ámbito.</li>\n'
          '      <li>Las plazas desiertas no se acumulan a otro ámbito, salvo el llamamiento extraordinario que puede hacer el Ministerio entre quienes sacaron al menos el 50 % de la nota máxima del último ejercicio.</li>\n'
          '      <li>Puedes examinarte en una sede distinta a la de tu ámbito.</li>\n'
          '    </ul>\n')
    h += h2("graduacion", "Discapacidad: cupo de reserva y adaptaciones")
    h += ('    <ul>\n'
          '      <li>Quien se presenta por el cupo de reserva <strong>solo puede presentarse por ese cupo</strong>; y quien elige el cupo general no puede pasarse después al de reserva (con una excepción para quien obtenga el reconocimiento legal con efectos anteriores al fin del plazo).</li>\n'
          '      <li>Las plazas de reserva que queden desiertas <strong>no se acumulan</strong> al cupo general.</li>\n'
          '      <li>Si apruebas por el cupo de reserva sin plaza, pero con nota superior a la de quienes sí la obtienen por el cupo general, entras en ese cupo por orden de puntuación.</li>\n'
          '      <li>Conservas la nota de los ejercicios para la convocatoria inmediata siguiente si superaste el 50 % de la calificación máxima del ejercicio y el temario y la forma de corrección son análogos.</li>\n'
          '      <li>Para adaptaciones de tiempo y medios, adjunta el dictamen técnico facultativo con el tipo de adaptación (criterios de la Orden PJC/804/2025). Sin dictamen, no se concede.</li>\n'
          '    </ul>\n')
    h += aviso(f"Datos de la {CITA_BASES_2026}, bases 2, 4, 5 y 12. Cada convocatoria puede variar plazos, tasas o instrucciones: la de referencia siempre es la última publicada en el BOE.")
    faqs = [
        ("¿Necesito certificado digital para presentarme?", "Sí. Las bases exigen presentar la solicitud por vía electrónica y disponer de un certificado digital válido de persona física."),
        ("¿Cuántos días tengo para inscribirme?", "20 días hábiles contados desde el día siguiente a la publicación de la convocatoria en el BOE."),
        ("¿Puedo presentarme a dos cuerpos a la vez?", "Los tres procesos se celebran el mismo día y a la misma hora, así que en la práctica solo puedes examinarte de uno."),
        ("¿Se devuelve la tasa si no me presento?", "No procede la devolución de los derechos de examen en los supuestos que fijan las bases, como la exclusión por causa imputable al aspirante o la inasistencia al ejercicio."),
    ]
    return slug, articulo_faq(
        slug, "Cómo inscribirte a una oposición de Justicia: IPS, ámbito territorial y tasas",
        "Paso a paso para inscribirte en Auxilio Judicial, Tramitación o Gestión Procesal: certificado digital, modelo 790, tasas y exenciones, cómo elegir ámbito y cupo de discapacidad.",
        "Guía paso a paso",
        "Todo lo que hay que saber antes de pulsar «enviar»: certificado digital, plazo, tasa, ámbito territorial y cupo de discapacidad, según las bases de la última convocatoria.", h, faqs)


def blog_lenguas():
    slug = "lenguas-cooficiales-derecho-civil-foral-oposiciones-justicia"
    h = esencial([
        "En los ámbitos con <strong>lengua cooficial</strong> (Navarra, País Vasco, Comunidad Valenciana, Cataluña y Galicia) se puede puntuar el conocimiento de la lengua, <strong>hasta 18 puntos</strong>.",
        "Esa puntuación <strong>solo sirve para ordenar a los aprobados de ese ámbito</strong> y para elegir destino allí: no cuenta para aprobar.",
        "Se puede acreditar con certificados, con una prueba optativa y no eliminatoria, o con ambos sistemas (cuenta la puntuación más alta, sin sumar).",
        "En el País Vasco también se valora el Derecho Civil Vasco.",
    ])
    h += h2("mapa", "Baremo por ámbito (hasta 18 puntos)")
    h += tabla(["Ámbito", "6 puntos", "12 puntos", "18 puntos"], [
        ("Navarra (zonas vascófona y mixta): euskera", "Nivel B1", "Nivel B2", "Nivel C1"),
        ("País Vasco: euskera", "B2 o perfil lingüístico 2", "C1 o perfil lingüístico 3", "C2 o perfil lingüístico 4"),
        ("Comunidad Valenciana: valenciano", "Grado elemental o B1", "Grado medio o C1", "Grado superior o C2"),
        ("Cataluña: catalán", "B2", "C1", "C2 o nivel J (lenguaje jurídico)"),
        ("Galicia: gallego", "Celga 4 o similar", "Curso de Lenguaje Jurídico Medio", "Curso de Lenguaje Jurídico Superior"),
    ])
    h += h2("informacion", "Cómo funciona")
    h += ('    <ul>\n'
          '      <li>Hay que <strong>solicitarlo en la instancia</strong>. Quien no lo marque, no puntúa la lengua.</li>\n'
          '      <li>Se evalúa <strong>después de la fase de oposición</strong>, a quienes ya están en la relación de aprobados de ese ámbito, en un plazo máximo de un mes desde que se publica esa relación.</li>\n'
          '      <li>Puedes <strong>acreditarlo con certificados</strong> expedidos u homologados por el organismo competente de la comunidad, hacer la <strong>prueba</strong> o acogerte a ambos sistemas.</li>\n'
          '      <li>Si ya lo acreditaste en una convocatoria anterior, puedes hacerlo valer sin repetir la prueba.</li>\n'
          '      <li>La nota total y la de la lengua se publican por separado y <strong>su suma ordena</strong> a los aprobados en ese ámbito.</li>\n'
          '    </ul>\n')
    h += aviso(f"Datos de las bases 8.4 y 9.6 y de los anexos III.b), IV.b) y V.b) de la {CITA_BASES_2026}. Los organismos que expiden los certificados y sus equivalencias los fija cada comunidad: consulta siempre el anexo de la convocatoria vigente.")
    faqs = [
        ("¿Es obligatorio saber la lengua cooficial para aprobar?", "No. Su valoración es optativa, no eliminatoria, y solo afecta al orden de los aprobados dentro del ámbito de esa comunidad."),
        ("¿Cuánto puede sumar la lengua?", "Hasta 18 puntos, según el nivel acreditado y el ámbito: 6, 12 o 18 puntos."),
        ("¿Sirve para otra comunidad?", "No: la puntuación de la lengua solo surte efecto en el ámbito de la comunidad autónoma correspondiente."),
    ]
    return slug, articulo_faq(
        slug, "Lenguas cooficiales y Derecho civil foral en las oposiciones de Justicia",
        "Cómo puntúa el conocimiento de euskera, catalán, valenciano o gallego (hasta 18 puntos) en Auxilio Judicial, Tramitación y Gestión Procesal y qué ámbitos lo valoran.",
        "Normativa",
        "En algunos territorios el conocimiento de la lengua propia suma puntos para elegir destino. Esto es lo que establecen las bases.", h, faqs)


CONCURSO = "concurso-de-traslados-justicia-baremo-y-plazos"


def tabla_md_local(cabeceras, filas):
    th = "".join(f"<th>{e(x)}</th>" for x in cabeceras)
    tr = "".join("<tr>" + "".join(f"<td>{e(str(x))}</td>" for x in f) + "</tr>" for f in filas)
    return f'    <div class="guia-tabla-scroll"><table class="guia-tabla guia-tabla--texto"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>\n'


def blog_tras_aprobar():
    slug = "que-pasa-despues-de-aprobar-oposicion-justicia"
    import datos_justicia as d
    h = esencial([
        "Aprobar todos los ejercicios <strong>no basta</strong>: hay que quedar dentro del número de plazas de tu ámbito territorial.",
        "El Tribunal publica la relación de aprobados de cada ámbito con la nota de cada ejercicio y la total; después viene la documentación, la oferta de destinos y el nombramiento.",
        "<strong>Documentación en 10 días hábiles</strong> desde la publicación de la relación definitiva (base 9.3).",
        "<strong>Destino por orden de puntuación</strong>: pides puestos de la oferta de tu ámbito y se adjudican según tu nota; el destino es definitivo y no puedes concursar hasta pasados dos años.",
        "Nombramiento como <strong>funcionario de carrera</strong> por orden del Ministerio, <strong>sin curso selectivo</strong>; la toma de posesión es en veinte días naturales desde el día siguiente a la publicación del nombramiento en el BOE (art. 29.1 del Real Decreto 1451/2005).",
    ])
    h += h2("lista", "Los pasos, en orden")
    h += ('    <ol>\n'
          '      <li><strong>Lista de aprobados</strong> (base 9.1): una por ámbito, con número de orden, DNI, nota de cada ejercicio y nota total. Su número no puede superar el de plazas convocadas.</li>\n'
          '      <li><strong>Lengua cooficial</strong>, si procede (base 8.4): se valora a los aprobados de los ámbitos que la puntúan y se publica una nueva nota que determina el orden final.</li>\n'
          '      <li><strong>Documentación</strong> (base 9.3), en 10 días hábiles desde la publicación: solicitud de destino, certificado médico oficial de capacidad funcional y, si procede, certificado de discapacidad, copia de DNI y título.</li>\n'
          '      <li><strong>Oferta de destinos</strong>: el Ministerio y cada comunidad publican las plazas de su ámbito.</li>\n'
          '      <li><strong>Plazas no cubiertas</strong> (bases 9.2 y 2.4): si un ámbito queda con vacantes, el Ministerio puede llamar a quienes sacaron al menos el 50 % de la nota máxima del último ejercicio y no aprobaron.</li>\n'
          '      <li><strong>Nombramiento</strong> (base 9.6): orden del Ministerio publicada en el BOE y en los diarios oficiales de las comunidades; se hacen dos listas por ámbito (fases comunes y lengua propia).</li>\n'
          '      <li><strong>Toma de posesión</strong>: se adquiere la condición de funcionario de carrera al tomar posesión del primer destino, previo juramento o promesa; plazo de veinte días naturales desde el día siguiente a la publicación del nombramiento en el BOE, prorrogable en caso de fuerza mayor (art. 29.1 del Real Decreto 1451/2005).</li>\n'
          '    </ol>\n')
    h += h2("mapa", "Cómo se elige destino")
    h += ('    <p>Un ejemplo real, el de la convocatoria de la Orden PJC/64/2024, cuyas órdenes de oferta de destinos se publicaron en el BOE de 17-11-2026:</p>\n'
          '    <ul>\n'
          '      <li>Se presenta la <strong>solicitud de destino</strong> en un plazo de <strong>cinco días hábiles</strong> desde el día siguiente a la publicación de la orden de oferta de destinos de tu ámbito.</li>\n'
          '      <li>Hay que pedir <strong>como mínimo tantas plazas como número de opositor tengas</strong> (si eres el 21, al menos 21); si no pides las suficientes y ninguna te corresponde, se te adjudica un destino por orden alfabético de localidades.</li>\n'
          '      <li>La adjudicación es <strong>forzosa</strong> y por <strong>orden de puntuación</strong> en las pruebas selectivas, respetando el orden de preferencia que hayas marcado.</li>\n'
          '      <li>El destino es <strong>definitivo</strong>, a todos los efectos equivalente a uno obtenido por concurso, pero <strong>no puedes participar en el concurso de traslados hasta que pasen dos años</strong> desde la resolución que te adjudique destino definitivo.</li>\n'
          '    </ul>\n')
    h += tabla_md_local(["Cuerpo", "Relación de aprobados (proceso PJC/64/2024)", "Oferta de destinos (ámbito Ministerio)"],
                        [(CUERPOS[sl]["corto"], d.PROCESO_PJC64[CLAVES[sl]]["relacion"], d.PROCESO_PJC64[CLAVES[sl]]["oferta"]) for sl in SLUGS])
    h += aviso("Fuente: base 9 de la Orden PJC/1411/2026 (BOE-A-2026-27553), bases de las Órdenes PJC/64/2024 (BOE-A-2024-1882) y PJC/1549/2025 (BOE-A-2025-27053); Real Decreto 1451/2005 (BOE-A-2005-21264), arts. 24, 27, 28 y 29; órdenes de oferta de destinos de 17-11-2026. "
               "El nombramiento de ese proceso se publicó en el BOE de 30-12-2026 (Órdenes PJC/1398/2026 a PJC/1401/2026).")
    h += h2("informacion", "Qué pasa si renuncias o falta documentación")
    h += ('    <p>Quien no presente la documentación en plazo, salvo fuerza mayor, o no cumpla un requisito, no puede ser nombrado y se anulan sus actuaciones. '
          'En ese caso, o si alguien renuncia antes del nombramiento, el Ministerio pide al Tribunal una <strong>relación complementaria</strong> con los siguientes aspirantes que aprobaron todos los ejercicios, que tienen 5 días hábiles para presentar la documentación (base 8.3). '
          'Quien se niega a prestar juramento o promesa o no toma posesión sin causa justificada se entiende que renuncia a la condición de funcionario (art. 29.4 del Real Decreto 1451/2005).</p>\n')
    h += h2("graduacion", "¿Y el curso selectivo?")
    h += ('    <p>El Reglamento de Ingreso prevé con carácter general un curso o periodo de prácticas selectivo (art. 24.1), pero <strong>las bases de las convocatorias de los cuerpos generales por oposición no lo incluyen</strong>: ni la Orden PJC/64/2024, ni la PJC/1549/2025 ni la PJC/1411/2026 contienen las expresiones «curso selectivo», «periodo de prácticas» ni «funcionario en prácticas». '
          'Las bases pasan de la relación de aprobados y la documentación directamente al nombramiento.</p>\n')
    h += f'    <p><a href="/borrador-oposiciones/blog/{CONCURSO}/">Concurso de traslados →</a> · <a href="/borrador-oposiciones/blog/promocion-interna-oposiciones-justicia-tramitacion-gestion/">Promoción interna →</a></p>\n'
    faqs = [
        ("¿Hay curso selectivo en Justicia?", "No. Las bases de la Orden PJC/1411/2026 no lo prevén: los aprobados son nombrados funcionarios de carrera mediante orden del Ministerio."),
        ("¿Puedo elegir destino?", "Dentro del ámbito territorial por el que concursaste, entre las vacantes de la oferta, por orden de puntuación y pidiendo como mínimo tantas plazas como número de opositor tengas."),
        ("¿Cuánto tiempo tengo para presentar la documentación?", "Diez días hábiles desde la publicación de la relación definitiva de aprobados; cinco si entras por relación complementaria."),
        ("¿Cuándo hay que tomar posesión?", "En veinte días naturales desde el día siguiente a la publicación del nombramiento en el BOE (art. 29.1 del Real Decreto 1451/2005), salvo prórroga por fuerza mayor."),
        ("¿Puedo pedir traslado nada más tomar posesión?", "No: el destino adjudicado es definitivo y no se puede participar en el concurso de traslados hasta que pasen dos años desde la resolución que lo adjudica."),
    ]
    return slug, articulo_faq(
        slug, "Qué pasa después de aprobar una oposición de Justicia: lista, destino, nombramiento y toma de posesión",
        "Los pasos tras superar el examen en Auxilio Judicial, Tramitación o Gestión Procesal: relación de aprobados, documentación en 10 días hábiles, elección de destino por orden de puntuación, nombramiento y toma de posesión.",
        "Guía paso a paso", "Qué ocurre desde que termina el último ejercicio hasta tomar posesión, según las bases y el Reglamento de Ingreso.", h, faqs)


def blog_plazas():
    import datos_justicia as d
    slug = "plazas-oposiciones-justicia-por-comunidad-2025"  # la dirección se conserva; el contenido ya es el de 2026
    tot26 = [d.OEP_2026_LIBRE[k][2] for k in ("GESTION", "TRAMITACION", "AUXILIO")]
    tot25 = [plazas(s)[0] for s in SLUGS]
    mil = lambda n: f"{n:,}".replace(",", ".")

    def por_ambito(ambitos, totales):
        filas = [(a[0], *[a[1 + i][0] + a[1 + i][1] for i in range(3)]) for a in ambitos]
        return tabla(["Ámbito", "Gestión Procesal", "Tramitación Procesal", "Auxilio Judicial"], filas + [("Total", *totales)])

    h = esencial([
        f"<strong>2026:</strong> {mil(sum(tot26))} plazas de turno libre (Orden PJC/1411/2026): {tot26[0]} de Gestión Procesal, {mil(tot26[1])} de Tramitación Procesal y {tot26[2]} de Auxilio Judicial.",
        "<strong>Madrid</strong> es la comunidad con más plazas de Gestión (291) y de Tramitación (368); en Auxilio lo es la Comunidad Valenciana (60). El Ministerio de Justicia gestiona además las de los territorios sin competencias transferidas.",
        "Cada aspirante concurre por <strong>un solo ámbito</strong> y no puede cambiarlo.",
        f"<strong>2025:</strong> fueron {mil(sum(tot25))} plazas (Orden PJC/1549/2025). La tabla se mantiene abajo para comparar.",
    ])
    h += h2("mapa", "Plazas 2026 por ámbito y cuerpo (cupo general + reserva de discapacidad)")
    h += por_ambito(d.AMBITOS_2026, tot26)
    h += aviso("Anexo II de la Orden PJC/1411/2026 (BOE de 30-12-2026). Este año no hay plazas de Gestión Procesal en Asturias ni en el País Vasco, ni de Tramitación en el País Vasco.")
    h += f'    <p><a href="/borrador-oposiciones/blog/{g.ARTICULO_2026}/">Plazo, tasas y examen de la convocatoria 2026 →</a></p>\n'
    h += h2("grafico", "Plazas 2025 por ámbito (convocatoria anterior)")
    h += por_ambito(AMBITOS, tot25)
    h += aviso("Anexos I y II de la Orden PJC/1549/2025 (Real Decreto 651/2025, OEP 2025). Galicia no ofertó plazas de Gestión Procesal en aquella convocatoria.")
    h += ('    <p>Detalle de 2025 con cupo general y reserva: ' + ", ".join(
        f'<a href="/borrador-oposiciones/blog/{slug_convocatoria(s)}/">{e(CUERPOS[s]["corto"])}</a>' for s in SLUGS) + '.</p>\n')
    faqs = [
        ("¿Cuántas plazas de Justicia se convocan en 2026?", f"{mil(sum(tot26))} plazas de turno libre: {tot26[0]} de Gestión Procesal y Administrativa, {mil(tot26[1])} de Tramitación Procesal y Administrativa y {tot26[2]} de Auxilio Judicial."),
        ("¿En qué comunidad hay más plazas en 2026?", "En Madrid para Gestión (291) y Tramitación (368). En Auxilio Judicial, la Comunidad Valenciana (60). El ámbito del Ministerio de Justicia suma 146, 219 y 70."),
        ("¿Puedo presentarme por varias comunidades?", "No: solo se puede participar por un único ámbito territorial y no se puede modificar después de presentar la solicitud."),
    ]
    return slug, articulo_faq(
        slug, "Plazas de Justicia por comunidad autónoma: Auxilio, Tramitación y Gestión (2026)",
        "Plazas de 2026 por comunidad autónoma y Ministerio para Auxilio Judicial, Tramitación y Gestión Procesal (Orden PJC/1411/2026), comparadas con las de 2025.",
        "Plazas", "Cuántas plazas hay en cada comunidad autónoma y en el Ministerio para cada cuerpo de Justicia, según el anexo II de la convocatoria de 2026.", h, faqs)


# ---------------------------------------------------------------------------
# Registro de artículos de Justicia (para el listado del blog y los enlaces entre artículos)
# ---------------------------------------------------------------------------
def registro():
    """Todos los artículos del blog de Justicia: slug, cuerpos (claves), etiqueta, tipo, título, descripción."""
    r = []

    def add(slug, cuerpos, tipo, titulo, desc):
        r.append({"slug": slug, "cuerpos": cuerpos, "tipo": tipo, "titulo": titulo, "desc": desc})

    add(g.ARTICULO_2026, "GESTION TRAMITACION AUXILIO", "Convocatoria", "Convocatoria de Justicia 2026: plazas, plazo, tasas y examen",
        "2.003 plazas de turno libre por comunidad, plazo de inscripción, tasas, requisitos y qué cambia en el examen.")
    for s in SLUGS:
        cu, k = CUERPOS[s], CLAVES[s]
        total = plazas(s)[0]
        add(slug_convocatoria(s), k, "Convocatoria", f"Convocatoria 2025 de {cu['corto']} (Orden PJC/1549/2025): plazas, tasa, requisitos y examen",
            f"{total} plazas por ámbito, tasa de {TASAS[s][0]} €, requisitos, ejercicios, inscripción y elección de ámbito territorial.")
        add(slug_examen(s), k, "Examen resuelto", f"Examen {cu['corto']} (PJC/1549/2025): preguntas y solucionario",
            "Preguntas reales del primer ejercicio con la respuesta de la plantilla oficial y el tema al que corresponde.")
        add(f"examenes-{s}-2024-2026-que-temas-caen", k, "Estadísticas", f"{cu['corto']}: cómo son los exámenes y qué temas caen (2024-2026)",
            "Estructura de los ejercicios y reparto por temas de las preguntas del primer ejercicio de las tres últimas convocatorias.")
        add(slug_plan(s), k, "Plan de estudio", f"Plan de estudio de {cu['corto']}: cómo organizar el temario",
            "Peso de cada materia en los exámenes oficiales, cuatro fases de estudio y duración de la primera vuelta según tu ritmo.")
        add(slug_temario(s), k, "Temario", f"Temario de {cu['corto']} 2026: los {len(cu['lista'])} temas por bloques",
            f"Los {len(cu['lista'])} temas del programa oficial agrupados por bloques.")
    add("como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima", "GESTION TRAMITACION AUXILIO", "Examen",
        "Cómo se puntúa el examen de Justicia: penalización y nota mínima", "Valor del acierto, penalización por fallo y nota mínima de cada ejercicio, y cuántos aciertos necesitas.")
    add("auxilio-tramitacion-gestion-procesal-diferencias", "GESTION TRAMITACION AUXILIO", "Comparativa",
        "Auxilio, Tramitación y Gestión Procesal: diferencias y cuál elegir", "Grupo, número de temas, ejercicios y a quién le encaja cada uno.")
    add("ley-organica-1-2025-tribunales-de-instancia-oposiciones-justicia", "GESTION TRAMITACION AUXILIO", "Normativa",
        "Ley Orgánica 1/2025 y los Tribunales de Instancia: qué cambia para opositar a Justicia", "Qué son los Tribunales de Instancia y qué hacer con las preguntas anteriores a la reforma.")
    add("plazas-oposiciones-justicia-por-comunidad-2025", "GESTION TRAMITACION AUXILIO", "Plazas",
        "Plazas de Justicia por comunidad autónoma: Auxilio, Tramitación y Gestión (2026)", "Plazas de 2026 por ámbito territorial, comparadas con las de 2025.")
    add("como-inscribirse-oposicion-justicia-ips-ambito-y-tasas", "GESTION TRAMITACION AUXILIO", "Guía paso a paso",
        "Cómo inscribirte a una oposición de Justicia: IPS, ámbito territorial y tasas", "Certificado digital, modelo 790, tasas y exenciones, ámbito y cupo de discapacidad.")
    add("que-pasa-despues-de-aprobar-oposicion-justicia", "GESTION TRAMITACION AUXILIO", "Guía paso a paso",
        "Qué pasa después de aprobar una oposición de Justicia: lista, destino, nombramiento y toma de posesión", "Relación de aprobados, documentación, elección de destino por orden de puntuación, nombramiento y toma de posesión.")
    add("lenguas-cooficiales-derecho-civil-foral-oposiciones-justicia", "GESTION TRAMITACION AUXILIO", "Normativa",
        "Lenguas cooficiales y Derecho civil foral en las oposiciones de Justicia", "Cómo puntúa el conocimiento de la lengua propia (hasta 18 puntos) y qué ámbitos lo valoran.")
    import blog_justicia_extra  # import tardío: ese módulo importa este
    return r + blog_justicia_extra.registro_extra()


# ---------------------------------------------------------------------------
# Selector y listados
# ---------------------------------------------------------------------------
_DESC_TILE = {
    "auxilio-judicial": "Programa oficial de 26 temas. Convocatoria, plazas, examen, sueldo y plan de estudio.",
    "tramitacion-procesal": "Programa oficial de 37 temas, con ofimática. Convocatoria, plazas, examen, sueldo y plan de estudio.",
    "gestion-procesal": "Programa oficial de 68 temas. Convocatoria, plazas, examen, sueldo y plan de estudio.",
}
ETIQUETA = {"GESTION": "Gestión Procesal", "TRAMITACION": "Tramitación", "AUXILIO": "Auxilio Judicial"}


def tarjeta(href, oposiciones, badge, tipo, titulo, desc, badge_general=False):
    clase = "blog-card-badge blog-card-badge--general" if badge_general else "blog-card-badge"
    return (f'      <a class="age-option-card blog-card" href="{href}" data-oposiciones="{oposiciones}">\n'
            f'        <div class="blog-card-meta">\n          <span class="{clase}">{e(badge)}</span>\n          <span class="blog-card-tipo">{e(tipo)}</span>\n        </div>\n'
            f'        <span class="age-option-title">{e(titulo)}</span>\n        <span class="age-option-desc">{e(desc)}</span>\n      </a>\n')


def _guia_tarjetas():
    out = ""
    for s in SLUGS:
        cu = CUERPOS[s]
        out += tarjeta(f"/borrador-oposiciones/{s}/", CLAVES[s], cu["corto"], "Guía completa", f"Oposición {cu['nombre']} ({cu['grupo']})", cu["descripcion"])
    return out


def _tarjeta_segmento(href, badge, titulo, desc, filtros):
    """Tarjeta de /blog/: TODA la tarjeta lleva al segmento (enlace estirado sobre el título) y, encima, los
    accesos directos a cada oposición."""
    botones = "".join(f'\n          <a class="guia-avisos-filtro-btn" href="{href}#{k}">{n}</a>' for k, n in filtros)
    return (f'      <div class="age-option-card blog-card blog-card--segmento">\n'
            f'        <div class="blog-card-meta"><span class="blog-card-badge">{e(badge)}</span><span class="blog-card-tipo">{len(filtros)} oposiciones</span></div>\n'
            f'        <a class="blog-card-enlace age-option-title" href="{href}">{e(titulo)}</a>\n'
            f'        <span class="age-option-desc">{e(desc)}</span>\n'
            f'        <span class="guia-avisos-filtro blog-card-atajos">{botones}\n'
            f'          <a class="guia-avisos-filtro-btn" href="{href}">Ver todo</a>\n'
            f'        </span>\n      </div>\n')


def _opos_tiles(items):
    """Fila de tarjetas de oposición al principio de la página de un segmento: cada una filtra el listado de abajo
    (mismo mecanismo que los botones: /blog/inicio.js)."""
    out = '    <div class="blog-opos" role="list" aria-label="Oposiciones de este blog">\n'
    for clave, nombre, nivel, desc in items:
        out += (f'      <a class="blog-opos-tile" role="listitem" href="#{clave}" data-filtro-enlace="{clave}">\n'
                f'        <span class="blog-opos-nivel">{e(nivel)}</span>\n'
                f'        <span class="blog-opos-nombre">{e(nombre)}</span>\n'
                f'        <span class="blog-opos-desc">{e(desc)}</span>\n'
                f'        <span class="blog-opos-ir">Ver su blog →</span>\n      </a>\n')
    return out + '    </div>\n'


def bloque_novedades(titulo_seccion="Novedades"):
    """Franja destacada con las novedades (g.NOVEDADES), con enlace directo al artículo."""
    if not g.NOVEDADES:
        return ""
    h = f'    <section class="blog-novedades" aria-label="{e(titulo_seccion)}">\n'
    for n in g.NOVEDADES:
        h += (f'      <a class="blog-novedad" href="/borrador-oposiciones/blog/{n["slug"]}/">\n'
              f'        <span class="blog-novedad-etiqueta">Nuevo · {e(n["fecha"])} · {e({**ETIQUETA, "JUSTICIA": "Justicia"}[n["cuerpo"]])}</span>\n'
              f'        <span class="blog-novedad-titulo">{e(n["titulo"])}</span>\n'
              f'        <span class="blog-novedad-resumen">{e(n["resumen"])}</span>\n'
              f'        <span class="blog-novedad-cta">Leer el artículo →</span>\n      </a>\n')
    return h + "    </section>\n"


def listado_justicia():
    tarjetas = _guia_tarjetas()
    nuevas = {n["slug"] for n in g.NOVEDADES}
    arts = sorted(registro(), key=lambda a: a["slug"] not in nuevas)  # las novedades, primero en la cuadrícula
    for a in arts:
        ops = a["cuerpos"]
        general = len(ops.split()) > 1
        badge = "General" if general else ETIQUETA[ops]
        tipo = f"Nuevo · {a['tipo']}" if a["slug"] in nuevas else a["tipo"]
        tarjetas += tarjeta(f"/borrador-oposiciones/blog/{a['slug']}/", ops + (" GENERAL" if general else ""), badge, tipo, a["titulo"], a["desc"], general)
    botones = '      <button type="button" class="guia-avisos-filtro-btn is-activo" data-filtro-oposicion="">Todos</button>\n'
    for k, nombre in ETIQUETA.items():
        botones += f'      <button type="button" class="guia-avisos-filtro-btn" data-filtro-oposicion="{k}">{nombre}</button>\n'
    botones += '      <button type="button" class="guia-avisos-filtro-btn" data-filtro-oposicion="GENERAL">General Justicia</button>\n'
    titulo = "Blog de Justicia: Auxilio Judicial, Tramitación y Gestión Procesal"
    desc = "Guías, convocatoria, exámenes resueltos, planes de estudio, plazas y novedades de las oposiciones de Justicia. Un blog por cada oposición."
    ld = breadcrumb([("Inicio", f"{SITIO}/"), ("Blog", f"{SITIO}/blog/"), ("Justicia", f"{SITIO}/blog/justicia/")])
    h = cabecera(titulo, desc, "blog/justicia", ld).replace('<link rel="stylesheet" href="/assets/guias.css" />', '<link rel="stylesheet" href="/assets/guias.css" />\n  <link rel="stylesheet" href="/assets/blog.css" />')
    h += f'''    <p class="guia-migas"><a href="/">Inicio</a> / <a href="/blog/">Blog</a> / Justicia</p>
    <span class="guia-hero-etiqueta">Blog · Administración de Justicia</span>
    <h1>{e(titulo)}</h1>
    <p class="guia-intro">Un blog por cada oposición de Justicia, con la información oficial de las bases: convocatoria, plazas, examen, plan de estudio y novedades. Elige tu oposición para ver solo lo tuyo.</p>
'''
    h += g.AVISO_BORRADOR
    h += bloque_novedades()
    h += _opos_tiles([(CLAVES[s], CUERPOS[s]["corto"], f"Justicia {CUERPOS[s]['grupo']}", _DESC_TILE[s]) for s in ("auxilio-judicial", "tramitacion-procesal", "gestion-procesal")])
    h += f'    <div class="guia-avisos-filtro" role="group" aria-label="Filtrar por oposición">\n{botones}    </div>\n'
    h += f'    <div class="blog-grid" id="blog-lista">\n{tarjetas}    </div>\n'
    h += '    <p class="blog-vacio" id="blog-filtro-vacio" hidden>Todavía no hay artículos publicados para esta oposición.</p>\n'
    h += '    <p class="guia-seccion-sub"><a href="/borrador-oposiciones/blog/">← Cambiar de sección (Administración del Estado / Justicia)</a></p>\n'
    h += '  </div>\n  <script type="module" src="/assets/auth.js"></script>\n  <script type="module" src="/assets/iconos-pagina.js"></script>\n  <script src="/blog/inicio.js"></script>\n</body>\n</html>\n'
    return h


def listado_estado():
    """Listado de /blog/ (AGE, GACE, Auxiliar) tal como estaba antes del selector, para crear UNA VEZ el segmento
    /blog/administracion-del-estado/. Después ese fichero se mantiene a mano (las tarjetas de los artículos del
    Estado se añaden ahí) y este generador no vuelve a escribirlo."""
    ruta = os.path.join(RAIZ, "frontend", "blog", "index.html")
    h = open(ruta, encoding="utf-8").read()
    h = h.replace('<link rel="canonical" href="https://www.dominatuopo.com/blog/" />',
                  '<link rel="canonical" href="https://www.dominatuopo.com/blog/administracion-del-estado/" />')
    h = h.replace("<title>Blog de oposiciones del Estado: AGE, GACE y Auxiliar</title>", "<title>Blog de Administración del Estado: AGE, GACE y Auxiliar</title>")
    h = h.replace('<p class="guia-migas"><a href="/">Inicio</a> / Blog</p>',
                  '<p class="guia-migas"><a href="/">Inicio</a> / <a href="/blog/">Blog</a> / Administración del Estado</p>')
    h = h.replace('<span class="guia-hero-etiqueta">Blog</span>', '<span class="guia-hero-etiqueta">Blog · Administración del Estado</span>')
    h = h.replace('<h1>Blog de Domina tu Opo</h1>', '<h1>Blog de Administración del Estado</h1>')
    h = h.replace('<div class="guia-avisos-filtro"', '    <p class="guia-seccion-sub"><a href="/blog/">← Cambiar de sección (Administración del Estado / Justicia)</a></p>\n    <div class="guia-avisos-filtro"', 1)
    return h


def selector():
    titulo = "Blog de Domina tu Opo: elige tu área de oposición"
    desc = "Elige entre Administración del Estado (AGE, GACE, Auxiliar) y Justicia (Gestión Procesal, Tramitación, Auxilio Judicial) y entra al blog de tu oposición."
    ld = breadcrumb([("Inicio", f"{SITIO}/"), ("Blog", f"{SITIO}/blog/")])
    h = cabecera(titulo, desc, "blog", ld).replace('<link rel="stylesheet" href="/assets/guias.css" />', '<link rel="stylesheet" href="/assets/guias.css" />\n  <link rel="stylesheet" href="/assets/blog.css" />')
    h += f'''    <p class="guia-migas"><a href="/">Inicio</a> / Blog</p>
    <span class="guia-hero-etiqueta">Blog</span>
    <h1>Blog de Domina tu Opo</h1>
    <p class="guia-intro">Cada oposición tiene su propio blog. Elige primero tu área y después tu oposición: guías, convocatorias, exámenes resueltos, planes de estudio y novedades oficiales.</p>
'''
    h += g.AVISO_BORRADOR
    h += bloque_novedades("Última hora")
    h += '    <div class="blog-grid">\n'
    h += _tarjeta_segmento(
        "/borrador-oposiciones/blog/administracion-del-estado/", "Administración del Estado", "Administración General del Estado",
        "Auxiliar Administrativo (C2), Administrativo (C1) y Gestión de la Administración Civil del Estado (A2).",
        [("AUXILIAR", "Auxiliar"), ("AGE", "Administrativo"), ("GACE", "GACE")])
    h += _tarjeta_segmento(
        "/borrador-oposiciones/blog/justicia/", "Justicia", "Administración de Justicia",
        "Auxilio Judicial (C2), Tramitación Procesal (C1) y Gestión Procesal (A2): los tres cuerpos generales de Justicia.",
        [("AUXILIO", "Auxilio Judicial"), ("TRAMITACION", "Tramitación"), ("GESTION", "Gestión")])
    h += '    </div>\n  </div>\n  <script type="module" src="/assets/auth.js"></script>\n  <script type="module" src="/assets/iconos-pagina.js"></script>\n</body>\n</html>\n'
    return h


# ---------------------------------------------------------------------------
def generar():
    """Escribe todo el blog de Justicia (excepto los artículos que ya genera generar_contenido_justicia)."""
    escritos = []
    articulos = [blog_convocatoria_2026(), blog_inscribirse(), blog_lenguas(), blog_tras_aprobar(), blog_plazas()]
    for s in SLUGS:
        articulos += [blog_convocatoria(s), blog_examen(s), blog_plan(s)]
        if s != "gestion-procesal":
            articulos.append(blog_temario(s))
    import blog_justicia_extra  # import tardío: ese módulo importa este
    articulos += blog_justicia_extra.generar_articulos()
    for slug, contenido in articulos:
        g._escribir(os.path.join(DESTINO, "blog", slug, "index.html"), contenido)
        escritos.append(f"blog/{slug}")
    for ruta, contenido in (("blog/index.html", selector()), ("blog/justicia/index.html", listado_justicia())):
        g._escribir(os.path.join(DESTINO, *ruta.split("/")), contenido)
        escritos.append(ruta.rsplit("/", 1)[0])
    return escritos
