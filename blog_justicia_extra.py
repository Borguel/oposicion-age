"""Artículos del blog de Justicia (borrador) que se apoyan en los documentos oficiales de retribuciones, resultados,
calendario, OEP 2026, promoción interna, traslados y bolsas: ver datos_justicia.py y datos_justicia_blog/*.json.

Por cada cuerpo: sueldo, nota de corte, calendario y funciones. Generales: OEP 2026, promoción interna, concurso de
traslados, bolsas de interinos y sueldo comparado. Cada cifra sale de datos_justicia.py / JSON con su fuente.
"""
import html
import json
import os
import re

import datos_justicia as d
import generar_contenido_justicia as g
from blog_justicia import (CLAVES, SLUGS, TASAS, articulo_faq, enlaces_cuerpo, esencial)
from generar_contenido_justicia import CUERPOS, RAIZ, aviso, e, h2

HOY = "14-12-2026"
HOY_NOTAS = "19-12-2026"  # fecha en que se leyó la web oficial de Auxilio Judicial con las notas publicadas


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def eur(x, decimales=2):
    """Importe a la española: 16.640,16 · 1.386,68."""
    s = f"{x:,.{decimales}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def md(texto):
    """Escapa HTML y convierte los enlaces [texto](url) de los datos (solo https)."""
    t = e(texto).replace("NO ENCONTRADO", "no consta")
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", lambda m: f'<a href="{m.group(2)}" target="_blank" rel="noopener">{m.group(1)}</a>', t)


def tabla_md(cabeceras, filas, ancha=False):
    th = "".join(f"<th>{e(x)}</th>" for x in cabeceras)
    tr = "".join("<tr>" + "".join(f"<td>{md(str(x))}</td>" for x in f) + "</tr>" for f in filas)
    return f'    <div class="guia-tabla-scroll"><table class="guia-tabla guia-tabla--texto"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>\n'


def enlaces(lista):
    return "    <p>" + " · ".join(f'<a href="{u}" target="_blank" rel="noopener">{e(t)} ↗</a>' for t, u in lista) + "</p>\n"


def cargar(nombre):
    with open(os.path.join(RAIZ, "datos_justicia_blog", nombre), encoding="utf-8") as f:
        return json.load(f)


def corto(slug):
    return CUERPOS[slug]["corto"]


# ---------------------------------------------------------------------------
# 1) Sueldo de cada cuerpo
# ---------------------------------------------------------------------------
def slug_sueldo(slug):
    return f"sueldo-{slug}-2026"


def blog_sueldo(slug):
    k = CLAVES[slug]
    cu = CUERPOS[slug]
    s26, s25, s23 = (d.SUELDO_ANUAL[k][a] for a in (2026, 2025, 2023))
    as_, ar = d.ASTURIAS_2026[k], d.ARAGON_2026[k]
    cgp = d.CGP_2026[k]
    cgp_min, cgp_max = min(x[2] for x in cgp), max(x[2] for x in cgp)
    ej = d.ejemplo_mensual_asturias(k)
    h = esencial([
        f"<strong>Sueldo base 2026: {eur(s26)} € al año</strong> ({eur(d.mensual(s26))} € al mes en 12 mensualidades). Es el sueldo propio del cuerpo, fijado en el art. 28.Tres de la Ley 31/2022, no el de los grupos A2/C1/C2 de la Administración General del Estado.",
        f"<strong>Antigüedad:</strong> cada trienio es el 5 % del sueldo (art. 519.1 de la Ley Orgánica del Poder Judicial): {eur(as_['trienio'])} € al mes por trienio en 2026 según las tablas oficiales de Asturias.",
        f"<strong>Complemento general del puesto (CGP):</strong> entre {eur(cgp_min)} y {eur(cgp_max)} € al año según el tipo de destino (I a IV) y el subtipo.",
        "<strong>Complemento específico:</strong> lo fija cada puesto en la relación de puestos de trabajo del Ministerio o de la comunidad autónoma: no hay una tabla estatal única.",
        "Dos pagas extraordinarias (junio y diciembre), con sueldo, trienios y un complemento propio.",
        "No hay Ley de Presupuestos para 2026: rige la prórroga de la Ley 31/2022 con los incrementos del Real Decreto-ley 14/2025 (+1,5 % en 2026).",
    ])
    h += h2("grafico", f"Sueldo base de {corto(slug)}")
    h += tabla_md(["Año", "Sueldo anual (12 mensualidades)", "Al mes", "Norma"], [
        ("2026", f"{eur(s26)} €", f"{eur(d.mensual(s26))} €", "Ley 31/2022 prorrogada + Real Decreto-ley 14/2025 (+2,5 % en 2025 y +1,5 % en 2026)"),
        ("2025", f"{eur(s25)} €", f"{eur(d.mensual(s25))} €", "Real Decreto-ley 14/2025 (+2,5 %)"),
        ("2023 (base prorrogada)", f"{eur(s23)} €", f"{eur(d.mensual(s23))} €", "Ley 31/2022, art. 28.Tres.1.b"),
    ])
    h += aviso(f"Fuente: {e(d.FUENTE_RETRIB)}. Datos a {HOY}.")
    h += h2("lista", "Complemento general del puesto (CGP) según el destino")
    h += ("    <p>El CGP depende del <strong>tipo</strong> de destino (de la I a la IV, según la localidad y el tamaño del órgano) y del <strong>subtipo</strong>. "
          "Estas son las cuantías oficiales de 2026:</p>\n")
    h += tabla_md(["Tipo", "Subtipo", "Anual 2026", "Mensual (12 pagas)"], [(t, st, f"{eur(i)} €", f"{eur(d.mensual(i))} €") for t, st, i in cgp])
    h += "    <p><strong>Qué significa cada tipo:</strong></p>\n    <ul>\n"
    h += "".join(f"      <li><strong>Tipo {t}:</strong> {e(x)}</li>\n" for t, x in d.TIPOS_PUESTO)
    h += "    </ul>\n    <p><strong>Subtipos:</strong></p>\n    <ul>\n"
    h += "".join(f"      <li><strong>{t}:</strong> {e(x)}</li>\n" for t, x in d.SUBTIPOS_PUESTO if t in {s for _t, s, _i in cgp})
    h += "    </ul>\n"
    h += aviso("Clasificación del Real Decreto 1033/2007 (texto consolidado de 25-06-2025), que determina los puestos tipo; la cuantía la fija la ley de presupuestos (aquí, la prórroga de la Ley 31/2022 actualizada).")
    h += h2("calendario", "Pagas extraordinarias y paga adicional")
    h += (f'    <p>Cada paga extraordinaria (junio y diciembre) incluye una mensualidad de sueldo, los trienios y una cantidad del complemento general del puesto '
          f'(anexo XI de la Ley 39/2010). Además se abona una <strong>paga adicional complementaria</strong> en dos importes iguales, en junio y diciembre. '
          f'En 2026, estos son los importes oficiales de dos comunidades con tabla publicada:</p>\n')
    h += tabla_md(["Concepto (por paga)", "Asturias 2026", "Aragón 2026"], [
        ("Complemento en paga extraordinaria, tipo III", f"{eur(as_['extra_iii'])} €", f"{eur(ar['extra_iii'])} €"),
        ("Paga adicional complementaria", f"{eur(as_['paga_adicional'])} €", f"{eur(ar['paga_adicional'])} €"),
    ])
    h += aviso("Las dos comunidades imprimen importes ligeramente distintos del complemento en paga extraordinaria (unos 2 € por paga); se reproducen tal cual los publica cada boletín. Importes del complemento del tipo I en 2026: no hay tabla oficial localizada.")
    h += h2("informacion", "Complemento específico: depende de tu puesto")
    h += ('    <p>Todo puesto tiene un complemento específico y solo uno (art. 519.4 de la Ley Orgánica del Poder Judicial). Su cuantía la fija el Ministerio de Justicia o la comunidad autónoma en la relación de puestos de trabajo, '
          'así que <strong>cambia de una comunidad a otra y de un puesto a otro</strong>. Ejemplos oficiales:</p>\n')
    h += tabla_md(["Comunidad y año", "Importe mensual", "Fuente"], [
        ("Asturias 2026 (puesto base)", f"{eur(as_['ce_base'])} €", "BOPA núm. 132, 10-07-2026, anexo VI.4"),
        ("Aragón 2026 (complemento «C.A.T.» de su tabla)", f"{eur(ar['cat'])} €", "Tabla de retribuciones de Justicia 2026 del Gobierno de Aragón"),
    ])
    inc = {"GESTION": 195, "TRAMITACION": 180, "AUXILIO": 165}[k]
    h += (f'    <p>En el ámbito gestionado por el Ministerio de Justicia, el acuerdo de la Mesa Delegada de 11 de abril de 2024 incrementó el complemento específico de {e(corto(slug))} en <strong>{inc} euros al mes</strong> '
          '(50 % en 2024 y 50 % más en 2025), publicado en el BOE de 29-04-2024 (BOE-A-2024-8589).</p>\n')
    h += h2("trofeo", "Ejemplo ilustrativo con importes oficiales")
    h += (f'    <p>Para hacerse una idea, en <strong>Asturias en 2026</strong>, un puesto base de {e(corto(slug))} en un destino de tipo III-A sin trienios suma, en las 12 mensualidades ordinarias:</p>\n')
    h += tabla_md(["Concepto", "€ al mes"], [
        ("Sueldo", eur(as_["sueldo"])), ("Complemento general del puesto (tipo III-A)", eur(as_["cgp_iii_a"])),
        ("Complemento específico (puesto base)", eur(as_["ce_base"])), ("Total mensual ordinario (bruto)", eur(ej)),
    ])
    h += aviso("Cálculo ilustrativo propio: suma de tres importes oficiales del BOPA de Asturias de 2026. No incluye trienios, pagas extraordinarias, paga adicional, productividad ni gratificaciones; en otra comunidad o puesto el complemento específico cambia. Importes brutos.")
    h += h2("calendario", "Cómo han subido las retribuciones")
    h += tabla_md(["Año", "Incremento", "Norma"], d.INCREMENTOS)
    h += ('    <p>El complemento de <strong>carrera profesional</strong> (art. 519.3 de la Ley Orgánica del Poder Judicial) todavía no cuenta con un real decreto aprobado en el BOE a '
          f'{HOY}: solo constan borradores de negociación, que no se reproducen como oficiales.</p>\n')
    h += h2("libros", "Qué no es este sueldo")
    h += ('    <p>Los funcionarios de Justicia <strong>no cobran el sueldo ni el complemento de destino de la Administración General del Estado</strong>: tienen sueldo propio por cuerpo, trienio del 5 % del sueldo y complemento general por tipo de puesto, sin niveles de destino. '
          'Si comparas con un Administrativo o un Auxiliar del Estado, mira las tablas de cada régimen por separado.</p>\n')
    h += enlaces(d.ENLACES_RETRIB)
    h += enlaces_cuerpo(slug, slug_sueldo(slug))
    faqs = [
        (f"¿Cuánto cobra un funcionario de {corto(slug)}?", f"El sueldo base de 2026 es de {eur(s26)} euros al año ({eur(d.mensual(s26))} al mes). A eso se suman los trienios (5 % del sueldo por cada tres años), el complemento general del puesto (entre {eur(cgp_min)} y {eur(cgp_max)} euros al año según el destino) y un complemento específico que depende del puesto y de la comunidad."),
        ("¿Hay Presupuestos Generales del Estado para 2026?", "No. Rige la prórroga de la Ley 31/2022 (Presupuestos de 2023), actualizada por el Real Decreto-ley 14/2025, con un 2,5 % de subida en 2025 y un 1,5 % en 2026."),
        ("¿Cuánto vale un trienio en Justicia?", f"Un trienio es el 5 % del sueldo del cuerpo por cada tres años de servicio (art. 519.1 LOPJ). En 2026 son unos {eur(as_['trienio'])} euros al mes en {corto(slug)}, según las tablas oficiales de Asturias."),
        ("¿El sueldo es el mismo en todas las comunidades?", "El sueldo y el complemento general del puesto son los mismos en todo el territorio. El complemento específico lo fija cada puesto en la relación de puestos de trabajo y varía entre el Ministerio y las comunidades autónomas."),
    ]
    return slug_sueldo(slug), articulo_faq(
        slug_sueldo(slug), f"Sueldo de {corto(slug)} en 2026: sueldo base, complementos y pagas",
        f"Cuánto cobra un funcionario de {cu['nombre']} en 2026: sueldo base de {eur(s26)} €, complemento general del puesto, trienios, pagas extraordinarias y complemento específico, con las tablas oficiales.",
        "Sueldo", f"Las retribuciones de {e(cu['nombre'])} según las tablas oficiales de 2026: sueldo base, complemento general del puesto, trienios, pagas y complemento específico.", h, faqs)


# ---------------------------------------------------------------------------
# 2) Notas de corte y resultados
# ---------------------------------------------------------------------------
def slug_nota(slug):
    return f"nota-de-corte-{slug}"


def slug_examen_auxilio():
    from blog_justicia import slug_examen
    return slug_examen(AUXILIO)


def blog_nota_de_corte(slug):
    cu = CUERPOS[slug]
    k = CLAVES[slug]
    clave = {"GESTION": "gestion", "TRAMITACION": "tramitacion", "AUXILIO": "auxilio"}[k]
    datos = cargar("notas_corte.json")
    procesos = datos["procesos"][clave]
    en_curso = [p for p in procesos if p.get("estado")]
    cien = [p for p in procesos if p.get("tabla") and p["escala"].startswith("100")]
    antiguos = [p for p in procesos if p.get("tabla") and not p["escala"].startswith("100")]
    h = esencial([
        f"<strong>La nota de corte de {corto(slug)} es la nota total del último aspirante que obtiene plaza en cada ámbito territorial y cupo</strong>; no hay una única nota nacional.",
        "Desde 2022 la nota total es sobre <strong>100 puntos</strong>. Los cortes de convocatorias anteriores usan otras escalas (167 en 2019-2020; 200 o 240 en 2017) y no son comparables sin convertir.",
        f"Procesos con listas publicadas: {', '.join(p['clave'] for p in cien)}.",
        "Ninguna convocatoria publica una cifra oficial de «presentados»: los datos de esta página son <strong>conteos exactos sobre las listas oficiales</strong> de aptos y no aptos, etiquetados como tales.",
        ("Auxilio Judicial: el Tribunal publicó el 18-12-2026 las notas de los ejercicios 1 y 2 de la Orden PJC/1549/2025, con una <strong>nota de corte orientativa</strong> por ámbito en esta página; aún no hay lista de aprobados con la nota final."
         if k == "AUXILIO" else
         ("Gestión Procesal: el Tribunal publicó el 21-12-2026 las notas de los ejercicios 1 y 2 de la Orden PJC/1549/2025; <strong>aún no hay nota de corte</strong> porque falta el tercer ejercicio."
          if k == "GESTION" else f"El proceso de la Orden PJC/1549/2025 sigue en curso: a {HOY_NOTAS} solo hay plantillas, sin notas ni lista de aprobados.")),
    ])
    h += aviso(f"Datos del informe de resultados elaborado a partir de los documentos oficiales del BOE y del Ministerio de Justicia (cada lista enlazada), a {HOY_NOTAS}. Una «nota de corte» no es una nota mínima: la mínima para aprobar cada ejercicio la fija la convocatoria (30/60 en el primero).")
    h += h2("lista", "Cómo se calcula y qué puntúa")
    h += ('    <ul>\n      <li><strong>Nota mínima (para pasar cada ejercicio)</strong>: la fija la convocatoria (el 50 % del máximo en 2022-2025).</li>\n'
          '      <li><strong>Nota de corte</strong>: la nota total del último aprobado de cada ámbito y cupo según la lista oficial de aprobados.</li>\n'
          '      <li><strong>Lengua cooficial</strong>: su puntuación solo sirve para ordenar y elegir destino en ese ámbito; las notas de corte de esta página son la nota de oposición, salvo que se indique lo contrario.</li>\n'
          '      <li><strong>Cupo de discapacidad</strong>: las plazas de reserva desiertas no se acumulan al cupo general, por eso su corte puede ser muy inferior.</li>\n    </ul>\n')
    for p in en_curso:
        if p.get("resultados"):
            h += resumen_nota_corte_gestion(p["resultados"]) if k == "GESTION" else resumen_nota_corte_auxilio(p["resultados"])
            h += h2("calendario", f"{p['clave']}: proceso en curso")
            h += (f'    <p>Plazas: {e(p["plazas"])}. Examen: {e(p["examen"])}. Estado a {HOY_NOTAS_GESTION if k == "GESTION" else HOY_NOTAS}: {e(p["estado"])}.</p>\n'
                  f'    <p>Notas mínimas fijadas en la convocatoria: {e(p["minimos"])}.</p>\n')
            continue
        h += h2("calendario", f"{p['clave']}: proceso en curso")
        h += (f'    <p>Plazas: {e(p["plazas"])}. Examen: {e(p["examen"])}. Estado a {HOY}: {e(p["estado"])}.</p>\n'
              f'    <p>Notas mínimas fijadas en la convocatoria: {e(p["minimos"])}.</p>\n')
    for p in cien:
        h += h2("grafico", f"{p['clave']}: nota de corte por ámbito")
        h += tabla_md(["Dato", "Valor"], [r for r in [
            ("Plazas", p["plazas"]), ("Instancias recibidas (Ministerio)", p.get("instancias")), ("Examen", p["examen"]),
            ("Presentados / calificados en el primer ejercicio", p["presentados"]), ("Aprobados", p["aprobados"]),
            ("Lista de aprobados", p["lista"]), ("Notas mínimas de cada ejercicio", p.get("minimos"))] if r[1]])
        cab = p["tabla"]["cabecera"]
        cab = ["Ámbito"] + [c.replace("G ", "Cupo general: ").replace("CRD", "Reserva discapacidad") for c in cab[1:]]
        h += tabla_md(cab, p["tabla"]["filas"])
        if p.get("observaciones"):
            h += aviso(md(p["observaciones"]))
        h += enlaces([tuple(x) for x in p["fuentes"]])
    if antiguos:
        h += h2("reloj", "Convocatorias anteriores (otras escalas de puntuación)")
        h += aviso("Estas convocatorias puntuaban sobre otras escalas: no compares sus cortes con los de 2022-2025 sin convertir. Las de 2019-2020 eran concurso-oposición (oposición 100 + concurso 67 = 167); la de 2017, oposición pura sobre 200 o 240 según el cuerpo.")
        for p in antiguos:
            h += f'    <h3>{e(p["clave"])} (escala {e(p["escala"])})</h3>\n'
            h += tabla_md(["Dato", "Valor"], [r for r in [("Plazas", p["plazas"]), ("Examen", p["examen"]), ("Presentados / superados", p["presentados"]),
                                                          ("Aprobados", p["aprobados"]), ("Lista de aprobados", p["lista"])] if r[1]])
            cab = ["Ámbito"] + [c.replace("G ", "Cupo general: ").replace("CRD", "Reserva discapacidad") for c in p["tabla"]["cabecera"][1:]]
            h += tabla_md(cab, p["tabla"]["filas"])
            if p.get("observaciones"):
                h += aviso(md(p["observaciones"]))
            h += enlaces([tuple(x) for x in p["fuentes"]])
    h += h2("informacion", "Cómo usar estos datos")
    h += ('    <ul>\n      <li><strong>Compara dentro de tu ámbito</strong>: el corte de Madrid, Cataluña o el Ministerio es muy distinto del de Andalucía o Canarias.</li>\n'
          '      <li><strong>Mira la tendencia</strong> de tu ámbito en las tres últimas convocatorias, no solo la última.</li>\n'
          '      <li><strong>Apunta a pasar los mínimos con holgura</strong> y a una nota total por encima del corte de tu ámbito: usa el <a href="/borrador-oposiciones/blog/como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima/">cálculo de la puntuación</a>.</li>\n    </ul>\n')
    h += enlaces_cuerpo(slug, slug_nota(slug))
    faqs = [
        (f"¿Cuál es la nota de corte de {corto(slug)}?", f"No hay una sola nota: cada ámbito territorial y cada cupo (general y reserva de discapacidad) tiene la suya. En esta página tienes la nota del último aprobado de cada ámbito en las tres últimas convocatorias resueltas o con lista publicada."),
        ("¿Cuántos opositores se presentan?", "Ninguna convocatoria publica un total oficial de presentados. Contando las listas oficiales de aptos y no aptos del primer ejercicio se obtienen cifras exactas de calificados, que se indican con esa etiqueta."),
        ("¿Se pueden comparar las notas de corte de distintos años?", "Solo las de 2022 a 2025, que puntúan sobre 100. Las de 2019-2020 (sobre 167, con concurso) y 2017 (sobre 200 o 240) usan otras escalas."),
        ("¿Dónde se publican las listas de aprobados?", "En el BOE (orden con la relación de personas aprobadas) y en la página del proceso selectivo del Ministerio de Justicia, además de los diarios oficiales de las comunidades con plazas."),
    ]
    return slug_nota(slug), articulo_faq(
        slug_nota(slug), f"Nota de corte de {corto(slug)}: resultados por ámbito de las últimas convocatorias",
        f"Notas de corte por ámbito territorial y cupo de {cu['nombre']} en JUS/1254/2022, PJC/64/2024 y PJC/1437/2024, plazas cubiertas, calificados y estado de la convocatoria de 2025.",
        "Nota de corte", f"Qué nota se necesitó para sacar plaza en cada ámbito en las últimas convocatorias de {e(cu['nombre'])}, con listas oficiales enlazadas.", h, faqs)


# ---------------------------------------------------------------------------
# 2 bis) Notas publicadas del primer y segundo ejercicio de Auxilio Judicial (PJC/1549/2025)
# ---------------------------------------------------------------------------
SLUG_NOTAS_AUXILIO = "notas-auxilio-judicial-pjc-1549-2025-resultados-y-nota-de-corte"
AUXILIO = "auxilio-judicial"


def num(x):
    """Entero a la española: 1.365."""
    return f"{int(x):,}".replace(",", ".")


def nota_es(x):
    """Nota con coma decimal y los ceros finales justos: 37,62 · 30 · 36,9."""
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")


def porcentaje(parte, total):
    return f"{parte / total * 100:.1f}".replace(".", ",") + " %"


def resultados_auxilio():
    """Resultados publicados (agregados, sin datos personales) del proceso PJC/1549/2025 de Auxilio Judicial."""
    proceso = next(p for p in cargar("notas_corte.json")["procesos"]["auxilio"] if p["clave"] == "PJC/1549/2025")
    return proceso["resultados"]


def _fila_ambito(a):
    gen, res = a.get("general"), a.get("reserva")
    plazas_gen = gen["plazas"] if gen else 0
    plazas_res = res["plazas"] if res else 0
    aptos1 = (gen["aptos1"] if gen else 0) + (res["aptos1"] if res else 0)
    aptos2 = (gen["aptos2"] if gen else 0) + (res["aptos2"] if res else 0)
    por_plaza = f"{gen['aptos_ambos'] / plazas_gen:.1f}".replace(".", ",") if gen and plazas_gen else "—"
    return a["ambito"], f"{plazas_gen} + {plazas_res}", num(aptos1), num(aptos2), por_plaza


def tabla_corte_orientativo(r):
    filas = []
    for a in r["ambitos"]:
        g = a.get("general")
        if not g:
            continue
        corte = nota_es(g["corte"]) if g.get("corte") is not None else "—"
        filas.append((a["ambito"], g["plazas"], num(g["aptos_ambos"]), corte))
    return tabla_md(["Ámbito (cupo general)", "Plazas", "Aptos en los dos ejercicios", "Nota de corte orientativa (sobre 100)"], filas)


def bloque_corte_orientativo(r):
    """Texto común: qué es la estimación y por qué no es oficial."""
    return aviso(
        "<strong>Estimación propia, no oficial.</strong> Se calcula con la nota de los dos ejercicios (primero sobre 60 y segundo sobre 40) "
        "de quienes han superado ambos, en el puesto que ocuparía el último aspirante con plaza si se cubriera cada ámbito por orden de nota. "
        "Puede variar en la lista definitiva: se aplican la reserva de discapacidad, las plazas que queden desiertas, el llamamiento de vacantes "
        "y, en los ámbitos con lengua cooficial o derecho civil propio, la puntuación de la lengua. No se publica el corte donde hay menos de cinco aptos en los dos ejercicios o menos aptos que plazas.")


def bloque_enlaces_oficiales(r):
    doc = r["documentos"]
    lista = [("Página oficial del proceso (Ministerio de Justicia)", r["pagina"]),
             ("Acuerdo del Tribunal de 18-12-2026 con las relaciones de aptos y no aptos", doc["acuerdo_notas"]),
             ("Listado anonimizado de no aptos, ejercicio 1", doc["no_aptos1"]), ("Listado anonimizado de no aptos, ejercicio 2", doc["no_aptos2"]),
             ("Plantilla definitiva del examen de incidencias, ejercicio 1", doc["plantilla_def_ej1"]),
             ("Plantilla definitiva del examen de incidencias, ejercicio 2", doc["plantilla_def_ej2"])]
    return enlaces(lista)


def bloque_listas_por_ambito(r):
    filas = [(a["ambito"], f"[Ejercicio 1]({a['ej1']})", f"[Ejercicio 2]({a['ej2']})") for a in r["documentos"]["listas"]]
    return tabla_md(["Ámbito", "Relación de aptos del 1.er ejercicio", "Relación de aptos del 2.º ejercicio"], filas)


def resumen_nota_corte_auxilio(r):
    """Bloque para el artículo general de nota de corte de Auxilio: cifras clave, tabla orientativa y enlace al artículo completo."""
    h = h2("grafico", "PJC/1549/2025: notas publicadas y nota de corte orientativa")
    h += tabla_md(["Dato", "Valor"], [
        ("Notas publicadas", "Ejercicios 1 y 2: acuerdo del Tribunal de 18-12-2026"),
        ("1.er ejercicio (test, sobre 60)", f"{num(r['calificados1'])} calificados: {num(r['aptos1'])} aptos y {num(r['no_aptos1'])} no aptos; mínimo para aprobar 30"),
        ("2.º ejercicio (casos prácticos, sobre 40)", f"{num(r['calificados2'])} calificados: {num(r['aptos2'])} aptos y {num(r['no_aptos2'])} no aptos; mínimo para aprobar 20"),
        ("Superan los dos ejercicios", f"{num(r['aptos_ambos'])} aspirantes para 425 plazas (382 de cupo general y 43 de reserva)"),
        ("Nota media de los aptos en los dos ejercicios", f"{nota_es(r['total']['media'])} sobre 100 (mediana {nota_es(r['total']['mediana'])})")])
    h += tabla_corte_orientativo(r)
    h += bloque_corte_orientativo(r)
    h += f'    <p><a href="/borrador-oposiciones/blog/{SLUG_NOTAS_AUXILIO}/">Todas las notas de Auxilio Judicial 2026: tramos, aspirantes por plaza y enlaces oficiales →</a></p>\n'
    h += bloque_enlaces_oficiales(r)
    return h


def blog_notas_auxilio():
    r = resultados_auxilio()
    cu = CUERPOS[AUXILIO]
    e1, e2, tot = r["ej1"], r["ej2"], r["total"]
    por_plaza = r["aptos_ambos"] / 425
    h = esencial([
        f"<strong>El Tribunal publicó el 18-12-2026 las notas de los ejercicios 1 y 2</strong> del proceso de Auxilio Judicial (Orden PJC/1549/2025): relaciones de aptos por ámbito territorial y listados anonimizados de no aptos.",
        f"<strong>Primer ejercicio:</strong> {num(r['calificados1'])} calificados, {num(r['aptos1'])} aptos ({porcentaje(r['aptos1'], r['calificados1'])}) y {num(r['no_aptos1'])} no aptos. Nota mínima para aprobar: 30 sobre 60.",
        f"<strong>Segundo ejercicio:</strong> {num(r['calificados2'])} calificados, {num(r['aptos2'])} aptos y {num(r['no_aptos2'])} no aptos. Nota mínima: 20 sobre 40.",
        f"<strong>Superan los dos ejercicios {num(r['aptos_ambos'])} aspirantes</strong> para 425 plazas: unos {f'{por_plaza:.1f}'.replace('.', ',')} aspirantes por plaza.",
        f"<strong>Nota media de quienes superan ambos ejercicios: {nota_es(tot['media'])} sobre 100</strong> (mediana {nota_es(tot['mediana'])}). La nota final es la suma de los dos ejercicios.",
        "Aún no hay lista de aprobados con la nota final: la nota de corte de esta página es una <strong>estimación propia</strong> por ámbito.",
    ])
    h += aviso(f"Cifras calculadas por Domina tu Opo sobre las listas oficiales publicadas por el Ministerio de Justicia (leídas el {HOY_NOTAS}). "
               "No se reproduce ningún nombre ni DNI: para consultar tu nota entra en la web oficial del proceso con los enlaces de esta página.")

    h += h2("calendario", "Qué ha publicado el Tribunal el 18-12-2026")
    h += ('    <p>El Tribunal Calificador Único de Auxilio Judicial (turno libre) acordó publicar, en la web del Ministerio de Justicia, las relaciones de aspirantes de cada ámbito territorial '
          'que han alcanzado el mínimo de los ejercicios 1 y 2 (base 7.2 y Anexo V.a de la Orden PJC/1549/2025), con su puntuación, y los listados anonimizados de quienes no han alcanzado el mínimo. '
          'Quien no aparece en la relación de aptos queda eliminado del proceso. El Tribunal considera esta publicación un <strong>acto de trámite</strong>, no recurrible por separado: el acto que pone fin al proceso es la resolución final (base 7.7).</p>\n')
    h += bloque_enlaces_oficiales(r)

    h += h2("grafico", "Primer ejercicio: aptos, no aptos y notas")
    h += tabla_md(["Dato", "Valor"], [
        ("Calificados", num(r["calificados1"])), ("Aptos (30 puntos o más)", f"{num(r['aptos1'])} ({porcentaje(r['aptos1'], r['calificados1'])})"),
        ("No aptos", f"{num(r['no_aptos1'])} ({porcentaje(r['no_aptos1'], r['calificados1'])})"),
        ("Nota mediana de los aptos", f"{nota_es(e1['mediana'])} sobre 60"), ("Nota media de los aptos", f"{nota_es(e1['media'])} sobre 60"),
        ("Nota máxima", f"{nota_es(e1['maxima'])} sobre 60")])
    h += tabla_md(["Tramo de nota (aptos)", "Aspirantes"], [(f"{k.replace('-', ' a ')} puntos", num(v)) for k, v in e1["tramos"].items()])
    h += ('    <p>El test puntúa 0,60 por acierto y resta 0,15 por error (las respuestas en blanco no puntúan), con un máximo de 60 y un mínimo de 30. '
          '<a href="/borrador-oposiciones/blog/como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima/">Cuántos aciertos necesitas →</a></p>\n')

    h += h2("grafico", "Segundo ejercicio: casos prácticos")
    h += tabla_md(["Dato", "Valor"], [
        ("Calificados", num(r["calificados2"])), ("Aptos (20 puntos o más)", f"{num(r['aptos2'])} ({porcentaje(r['aptos2'], r['calificados2'])})"),
        ("No aptos", f"{num(r['no_aptos2'])} ({porcentaje(r['no_aptos2'], r['calificados2'])})"),
        ("Nota mediana de los aptos", f"{nota_es(e2['mediana'])} sobre 40"), ("Nota media de los aptos", f"{nota_es(e2['media'])} sobre 40"),
        ("Nota máxima", f"{nota_es(e2['maxima'])} sobre 40")])
    h += tabla_md(["Tramo de nota (aptos)", "Aspirantes"], [(f"{k.replace('-', ' a ')} puntos", num(v)) for k, v in e2["tramos"].items()])
    h += ('    <p>Son 40 preguntas sobre dos casos de diligencia judicial en 60 minutos: +1 por acierto y −0,25 por error, con un máximo de 40 y un mínimo de 20. '
          f'Los {num(r["aptos1"])} aspirantes que superaron el primer ejercicio aparecen calificados en el segundo: {num(r["aptos2"])} aptos y {num(r["no_aptos2"])} no aptos.</p>\n')

    h += h2("grafico", "Nota total: suma de los dos ejercicios")
    h += tabla_md(["Dato", "Valor"], [
        ("Superan los dos ejercicios", f"{num(r['aptos_ambos'])} aspirantes"), ("Nota mínima", f"{nota_es(tot['minima'])} sobre 100"),
        ("Nota mediana", f"{nota_es(tot['mediana'])} sobre 100"), ("Nota media", f"{nota_es(tot['media'])} sobre 100"), ("Nota máxima", f"{nota_es(tot['maxima'])} sobre 100")])
    h += tabla_md(["Tramo de nota total", "Aspirantes"], [(f"{k.replace('-', ' a ')} puntos", num(v)) for k, v in tot["tramos"].items()])

    h += h2("lista", "Quién sigue en el proceso, por ámbito territorial")
    h += tabla_md(["Ámbito", "Plazas (general + reserva)", "Aptos 1.er ejercicio", "Aptos 2.º ejercicio", "Aptos por plaza (cupo general)"],
                  [_fila_ambito(a) for a in r["ambitos"]])
    h += ('    <p>Cada aspirante concurre por un único ámbito territorial. Donde hay muchos aptos por plaza (Galicia, Comunidad Valenciana, Andalucía), el corte será alto; '
          'en los ámbitos con pocas plazas la competencia también se mide por unas décimas.</p>\n')

    h += h2("grafico", "Nota de corte orientativa por ámbito")
    h += tabla_corte_orientativo(r)
    h += bloque_corte_orientativo(r)

    h += h2("informacion", "Cómo consultar tu nota")
    h += ('    <ol>\n      <li>Entra en la <a href="' + r["pagina"] + '" target="_blank" rel="noopener">página oficial del proceso</a> y localiza el apartado «Información adicional» con la fecha 18 de diciembre de 2026.</li>\n'
          '      <li>Abre la relación de aptos de <strong>tu ámbito territorial</strong> (ejercicio 1 y ejercicio 2): aparece tu DNI parcial, tus aciertos, errores, omisiones y tu nota.</li>\n'
          '      <li>Si no estás en la relación de aptos, mira el listado anonimizado de no aptos: figura tu número de justificante de inscripción, tus aciertos y tu nota.</li>\n'
          '      <li>Compara tu nota con las plantillas definitivas para revisar tus fallos.</li>\n    </ol>\n')
    h += bloque_listas_por_ambito(r)

    h += h2("calendario", "Qué ocurre ahora")
    h += ('    <p>Con las notas de los dos ejercicios, el Tribunal elevará la <strong>relación de aprobados</strong> por ámbito y cupo con la nota final, y se abrirá el trámite de elección de destino por orden de puntuación '
          '(base 7.7 de la convocatoria). Hasta entonces, la nota de corte real puede cambiar por la reserva de discapacidad y por la puntuación de las lenguas cooficiales. '
          '<a href="/borrador-oposiciones/blog/que-pasa-despues-de-aprobar-oposicion-justicia/">Qué pasa después de aprobar →</a></p>\n')
    h += ('    <p>Para ver las fechas de cada hito y compararlas con convocatorias anteriores: '
          f'<a href="/borrador-oposiciones/blog/{slug_calendario(AUXILIO)}/">calendario de las convocatorias de Auxilio Judicial →</a>. '
          f'Notas de corte de convocatorias resueltas: <a href="/borrador-oposiciones/blog/{slug_nota(AUXILIO)}/">nota de corte de Auxilio Judicial →</a>. '
          f'El examen con su solucionario: <a href="/borrador-oposiciones/blog/{slug_examen_auxilio()}/">preguntas y respuestas de PJC/1549/2025 →</a>.</p>\n')
    h += enlaces_cuerpo(AUXILIO, SLUG_NOTAS_AUXILIO)
    faqs = [
        ("¿Cuándo se han publicado las notas de Auxilio Judicial 2026?", "El Tribunal Calificador Único publicó el 18-12-2026, en la web del Ministerio de Justicia, las relaciones de aptos y no aptos de los ejercicios 1 y 2 de la Orden PJC/1549/2025."),
        ("¿Cuántos aspirantes han aprobado el primer ejercicio de Auxilio Judicial?", f"{num(r['aptos1'])} de {num(r['calificados1'])} calificados ({porcentaje(r['aptos1'], r['calificados1'])}) alcanzaron el mínimo de 30 puntos sobre 60."),
        ("¿Cuántos han superado el segundo ejercicio?", f"{num(r['aptos2'])} de {num(r['calificados2'])} calificados alcanzaron el mínimo de 20 puntos sobre 40. Como todos ellos habían superado el primero, son {num(r['aptos_ambos'])} los aspirantes que superan los dos ejercicios."),
        ("¿Cuál es la nota de corte de Auxilio Judicial 2026?", "Todavía no hay nota de corte oficial: depende de cada ámbito y cupo y se conocerá con la relación de aprobados. En esta página hay una estimación propia por ámbito a partir de las notas publicadas."),
        ("¿Cómo sé si estoy en la lista de aptos?", "En la web oficial del proceso, abre la relación de aptos de tu ámbito territorial. Si no apareces, estás en el listado anonimizado de no aptos, que se identifica con el número de justificante de inscripción."),
        ("¿Cuántas plazas hay y cuántos aspirantes por plaza?", f"Hay 425 plazas (382 de cupo general y 43 de reserva de discapacidad). Con {num(r['aptos_ambos'])} aspirantes que superan los dos ejercicios, salen unos {f'{por_plaza:.1f}'.replace('.', ',')} por plaza, con grandes diferencias entre ámbitos."),
        ("¿Se puede recurrir la publicación de las notas?", "El Tribunal la califica como acto de trámite no recurrible por separado; el acto recurrible es la resolución final del proceso (base 7.7)."),
        ("¿Cuándo se publica la lista de aprobados?", "El Tribunal aún no ha publicado la relación de aprobados con la nota final. La web del Ministerio la recogerá cuando salga; en esta página se actualizará el estado."),
    ]
    return SLUG_NOTAS_AUXILIO, articulo_faq(
        SLUG_NOTAS_AUXILIO, "Notas de Auxilio Judicial 2026 (PJC/1549/2025): aptos, no aptos y nota de corte orientativa",
        f"Notas de Auxilio Judicial publicadas el 18-12-2026: {num(r['aptos1'])} aptos en el primer ejercicio, {num(r['aptos_ambos'])} superan los dos y nota de corte orientativa por ámbito.",
        "Resultados", "Resultados del primer y segundo ejercicio de Auxilio Judicial (Orden PJC/1549/2025): cifras, tramos, aspirantes por plaza y nota de corte orientativa por ámbito.", h, faqs)


# ---------------------------------------------------------------------------
# 2 ter) Notas publicadas del primer y segundo ejercicio de Gestión Procesal (PJC/1549/2025)
# ---------------------------------------------------------------------------
SLUG_NOTAS_GESTION = "notas-gestion-procesal-pjc-1549-2025-resultados-y-nota-de-corte"
GESTION = "gestion-procesal"
HOY_NOTAS_GESTION = "22-12-2026"  # fecha en que se leyó la web oficial de Gestión Procesal con las notas publicadas


def resultados_gestion():
    """Resultados publicados (agregados, sin datos personales) del proceso PJC/1549/2025 de Gestión Procesal."""
    proceso = next(p for p in cargar("notas_corte.json")["procesos"]["gestion"] if p["clave"] == "PJC/1549/2025")
    return proceso["resultados"]


def _tramos_gestion(tramos, cabecera):
    return tabla_md([cabecera, "Aspirantes"], [(f"{k} puntos", num(v)) for k, v in tramos])


def _fila_ambito_gestion(a):
    gen, res = a["general"], a["reserva"]
    por_plaza = f"{gen['aptos_ambos'] / gen['plazas']:.2f}".replace(".", ",") if gen["plazas"] else "—"
    return (a["ambito"], f"{gen['plazas']} + {res['plazas']}", num(gen["aptos1"] + res["aptos1"]), num(gen["aptos2"] + res["aptos2"]),
            f"{num(gen['aptos_ambos'])} + {num(res['aptos_ambos'])}", por_plaza)


def tabla_subtotal_orientativo(r):
    filas = []
    for a in r["ambitos"]:
        g_ = a["general"]
        u = nota_es(g_["umbral"]) if g_.get("umbral") is not None else "—"
        filas.append((a["ambito"], g_["plazas"], num(g_["aptos_ambos"]), u))
    return tabla_md(["Ámbito (cupo general)", "Plazas", "Aptos en los dos ejercicios", "Subtotal de E1+E2 en la posición de la última plaza (sobre 75)"], filas)


def tabla_reserva_gestion(r):
    filas = [(a["ambito"], a["reserva"]["plazas"], num(a["reserva"]["aptos1"]), num(a["reserva"]["aptos_ambos"]),
              "No" if a["reserva"]["aptos_ambos"] < a["reserva"]["plazas"] else ("Sí" if a["reserva"]["plazas"] else "—")) for a in r["ambitos"]]
    return tabla_md(["Ámbito (reserva de discapacidad)", "Plazas", "Aptos en el 1.er ejercicio", "Aptos en los dos ejercicios", "¿Podrían cubrirse todas?"], filas)


def bloque_aviso_subtotal_gestion():
    return aviso(
        "<strong>Estimación propia, no oficial, y no es la nota de corte.</strong> Es el subtotal de los ejercicios 1 y 2 (sobre 75) de quien ocupa la posición de la última plaza de su ámbito "
        "entre quienes han superado los dos ejercicios. Falta el <strong>tercer ejercicio</strong> (de desarrollo, sobre 25 y mínimo 12,5), que reordenará la clasificación y eliminará a quien no lo supere; "
        "además se aplicarán la reserva de discapacidad, las plazas desiertas y la puntuación de las lenguas cooficiales. No se calcula en el cupo de reserva, donde los aptos en los dos ejercicios son menos que las plazas.")


def aviso_reserva_gestion(r):
    plazas = r["plazas_reserva"]
    aptos = sum(a["reserva"]["aptos_ambos"] for a in r["ambitos"])
    return aviso(
        f"<strong>Cupo de reserva de discapacidad:</strong> solo {num(aptos)} aspirantes superan los dos ejercicios frente a {plazas} plazas, y las plazas de reserva que queden desiertas "
        "<strong>no se acumulan</strong> al cupo general (base 1 de la convocatoria). En varios ámbitos no se podrá cubrir ni aunque todos superen el tercer ejercicio "
        "(Cataluña, 2 aptos para 12 plazas; Madrid, 6 para 17; Aragón, La Rioja y País Vasco, ninguno).")


def bloque_enlaces_oficiales_gestion(r):
    doc = r["documentos"]
    return enlaces([("Página oficial del proceso (Ministerio de Justicia)", r["pagina"]),
                    ("Acuerdo del Tribunal de 18-12-2026", doc["acuerdo_notas"]),
                    ("Listado anonimizado de no aptos, ejercicio 1", doc["no_aptos1"]), ("Listado anonimizado de no aptos, ejercicio 2", doc["no_aptos2"]),
                    ("Orden PJC/1549/2025 (BOE-A-2025-27053)", "https://www.boe.es/boe/dias/2025/12/30/pdfs/BOE-A-2025-27053.pdf")])


def bloque_listas_por_ambito_gestion(r):
    filas = [(a["ambito"], f"[Ejercicio 1]({a['ej1']})", f"[Ejercicio 2]({a['ej2']})") for a in r["documentos"]["listas"]]
    return tabla_md(["Ámbito", "Relación de aptos del 1.er ejercicio", "Relación de aptos del 2.º ejercicio"], filas)


def resumen_nota_corte_gestion(r):
    """Bloque para el artículo general de nota de corte de Gestión: cifras clave, aviso de que aún no hay nota de corte y enlace al artículo completo."""
    por_plaza = f"{r['aptos_ambos'] / r['plazas']:.2f}".replace(".", ",")
    h = h2("grafico", "PJC/1549/2025: notas publicadas y todavía sin nota de corte")
    h += tabla_md(["Dato", "Valor"], [
        ("Notas publicadas", "Ejercicios 1 y 2: acuerdo del Tribunal de 18-12-2026, publicado el 21-12-2026"),
        ("1.er ejercicio (test, sobre 60)", f"{num(r['calificados1'])} calificados: {num(r['aptos1'])} aptos y {num(r['no_aptos1'])} no aptos; mínimo para aprobar 30"),
        ("2.º ejercicio (caso práctico, sobre 15)", f"{num(r['calificados2'])} calificados: {num(r['aptos2'])} aptos y {num(r['no_aptos2'])} no aptos; mínimo para aprobar 7,5"),
        ("Superan los dos ejercicios", f"{num(r['aptos_ambos'])} aspirantes para {r['plazas']} plazas ({r['plazas_general']} de cupo general y {r['plazas_reserva']} de reserva): {por_plaza} por plaza"),
        ("Subtotal medio de los ejercicios 1 y 2 de quienes superan ambos", f"{nota_es(r['total']['media'])} sobre 75 (mediana {nota_es(r['total']['mediana'])})"),
        ("Nota de corte", "Todavía no existe: falta el tercer ejercicio (sobre 25, mínimo 12,5)")])
    h += aviso("<strong>Aún no hay nota de corte de Gestión Procesal en 2026.</strong> La nota total (sobre 100) suma los tres ejercicios y solo se conocerá con el tercero. "
               "En el artículo de resultados tienes, por ámbito, una referencia orientativa con los ejercicios 1 y 2.")
    h += f'    <p><a href="/borrador-oposiciones/blog/{SLUG_NOTAS_GESTION}/">Todas las notas de Gestión Procesal 2026: tramos, aspirantes por plaza y enlaces oficiales →</a></p>\n'
    h += bloque_enlaces_oficiales_gestion(r)
    return h


def blog_notas_gestion():
    r = resultados_gestion()
    cu = CUERPOS[GESTION]
    e1, e2, tot = r["ej1"], r["ej2"], r["total"]
    por_plaza = f"{r['aptos_ambos'] / r['plazas']:.2f}".replace(".", ",")
    aptos_reserva = sum(a["reserva"]["aptos_ambos"] for a in r["ambitos"])
    h = esencial([
        "<strong>El Tribunal acordó el 18-12-2026 y el Ministerio publicó el 21-12-2026 las notas de los ejercicios 1 y 2</strong> de Gestión Procesal y Administrativa, acceso libre (Orden PJC/1549/2025): "
        "relaciones de aptos por ámbito territorial y cupo, y listados anonimizados de no aptos.",
        f"<strong>Primer ejercicio:</strong> {num(r['calificados1'])} calificados, {num(r['aptos1'])} aptos ({porcentaje(r['aptos1'], r['calificados1'])}) y {num(r['no_aptos1'])} no aptos. Nota mínima para aprobar: 30 sobre 60.",
        f"<strong>Segundo ejercicio:</strong> {num(r['calificados2'])} calificados (todos los aptos del primero), {num(r['aptos2'])} aptos ({porcentaje(r['aptos2'], r['calificados2'])}) y {num(r['no_aptos2'])} no aptos. Nota mínima: 7,5 sobre 15.",
        f"<strong>Superan los dos ejercicios {num(r['aptos_ambos'])} aspirantes</strong> para {r['plazas']} plazas: {por_plaza} aspirantes por plaza.",
        "<strong>No hay nota de corte todavía:</strong> falta el tercer ejercicio (de desarrollo, sobre 25 y con mínimo de 12,5) y la nota final suma los tres. Lo que ves aquí por ámbito es solo una referencia orientativa.",
        f"<strong>Cupo de reserva de discapacidad:</strong> {num(aptos_reserva)} aptos en los dos ejercicios frente a {r['plazas_reserva']} plazas, y las desiertas no se acumulan al cupo general.",
    ])
    h += aviso(f"Cifras calculadas por Domina tu Opo sobre las listas oficiales publicadas por el Ministerio de Justicia (leídas el {HOY_NOTAS_GESTION}); todo cálculo propio se señala como estimación propia, no oficial. "
               "No se reproduce ningún nombre ni DNI: para consultar tu nota entra en la web oficial del proceso con los enlaces de esta página.")

    h += h2("calendario", "Qué ha publicado el Tribunal")
    h += ('    <p>El Tribunal Calificador Único del Cuerpo de Gestión Procesal y Administrativa (turno libre) acordó el 18-12-2026, tras calificar los dos primeros ejercicios del examen del 3 de octubre '
          'y del examen de incidencias del 19 de noviembre, hacer públicas las relaciones de aspirantes de cada ámbito territorial que han alcanzado el mínimo (base 7.2 de la Orden PJC/1549/2025), '
          'con su puntuación, y los listados anonimizados de las personas no aptas con su calificación. Quien no aparece en las relaciones de aptos es no apto y queda excluido del proceso. '
          'El Ministerio las publicó en su web el 21-12-2026. El acuerdo no abre ningún plazo de alegaciones ni de elección de destino y no anuncia fecha para el siguiente paso.</p>\n')
    h += bloque_enlaces_oficiales_gestion(r)

    h += h2("grafico", "Primer ejercicio: aptos, no aptos y notas")
    h += tabla_md(["Dato", "Valor"], [
        ("Calificados", num(r["calificados1"])), ("Aptos (30 puntos o más)", f"{num(r['aptos1'])} ({porcentaje(r['aptos1'], r['calificados1'])})"),
        ("No aptos", f"{num(r['no_aptos1'])} ({porcentaje(r['no_aptos1'], r['calificados1'])})"),
        ("Aptos por cupo", f"{num(r['aptos1_general'])} del cupo general y {num(r['aptos1_reserva'])} de la reserva de discapacidad"),
        ("Nota mediana de los aptos", f"{nota_es(e1['aptos']['mediana'])} sobre 60"), ("Nota media de los aptos", f"{nota_es(e1['aptos']['media'])} sobre 60"),
        ("Nota máxima", f"{nota_es(e1['aptos']['maxima'])} sobre 60"),
        ("Nota media de los no aptos", f"{nota_es(e1['no_aptos']['media'])} sobre 60 (la máxima fue {nota_es(e1['no_aptos']['maxima'])})")])
    h += _tramos_gestion(e1["tramos"], "Tramo de nota (aptos)")
    h += ('    <p>El test tiene 100 preguntas: cada acierto suma 0,60 y cada error resta 0,15 (las respuestas en blanco no puntúan), con un máximo de 60 y un mínimo de 30. '
          '<a href="/borrador-oposiciones/blog/como-se-puntua-el-examen-de-justicia-penalizacion-y-nota-minima/">Cuántos aciertos necesitas →</a></p>\n')

    h += h2("grafico", "Segundo ejercicio: caso práctico")
    h += tabla_md(["Dato", "Valor"], [
        ("Calificados", num(r["calificados2"])), ("Aptos (7,5 puntos o más)", f"{num(r['aptos2'])} ({porcentaje(r['aptos2'], r['calificados2'])})"),
        ("No aptos", f"{num(r['no_aptos2'])} ({porcentaje(r['no_aptos2'], r['calificados2'])})"),
        ("Aptos por cupo", f"{num(r['aptos2_general'])} del cupo general y {num(r['aptos2_reserva'])} de la reserva de discapacidad"),
        ("Nota mediana de los aptos", f"{nota_es(e2['aptos']['mediana'])} sobre 15"), ("Nota media de los aptos", f"{nota_es(e2['aptos']['media'])} sobre 15"),
        ("Nota máxima", f"{nota_es(e2['aptos']['maxima'])} sobre 15"),
        ("Nota media de los no aptos", f"{nota_es(e2['no_aptos']['media'])} sobre 15 (la máxima fue {nota_es(e2['no_aptos']['maxima'])})")])
    h += _tramos_gestion(e2["tramos"], "Tramo de nota (aptos)")
    h += ('    <p>Es un caso práctico de 10 preguntas tipo test: cada acierto suma 1,5 y cada error resta 0,3, con un máximo de 15 y un mínimo de 7,5. '
          f'Solo se calificó el segundo ejercicio a quienes habían superado el primero: {num(r["calificados2"])} personas, de las que {num(r["aptos2"])} lo superaron y {num(r["no_aptos2"])} no.</p>\n')

    h += h2("grafico", "Suma de los ejercicios 1 y 2 (sobre 75)")
    h += tabla_md(["Dato", "Valor"], [
        ("Superan los dos ejercicios", f"{num(r['aptos_ambos'])} aspirantes"), ("Subtotal mínimo", f"{nota_es(tot['minima'])} sobre 75"),
        ("Subtotal mediano", f"{nota_es(tot['mediana'])} sobre 75"), ("Subtotal medio", f"{nota_es(tot['media'])} sobre 75"), ("Subtotal máximo", f"{nota_es(tot['maxima'])} sobre 75")])
    h += _tramos_gestion(tot["tramos"], "Tramo de subtotal E1+E2")
    h += ('    <p>Este subtotal <strong>no es la nota final</strong>: el tercer ejercicio aporta hasta 25 puntos más (mínimo 12,5), de modo que la nota total del proceso es sobre 100.</p>\n')

    h += h2("lista", "Quién sigue en el proceso, por ámbito territorial")
    h += tabla_md(["Ámbito", "Plazas (general + reserva)", "Aptos 1.er ejercicio", "Aptos 2.º ejercicio", "Aptos en los dos (general + reserva)", "Aptos por plaza (cupo general)"],
                  [_fila_ambito_gestion(a) for a in r["ambitos"]])
    h += ('    <p>Cada aspirante concurre por un único ámbito territorial. Donde hay muchos aptos por plaza (Andalucía, con más de cinco por plaza) la competencia por el tercer ejercicio será mayor; '
          'en La Rioja (1,67) y Navarra (1,77) hay menos de dos aptos por plaza y en Aragón y Canarias, alrededor de dos.</p>\n')
    h += aviso_reserva_gestion(r)
    h += tabla_reserva_gestion(r)

    h += h2("grafico", "Referencia orientativa por ámbito (no es la nota de corte)")
    h += tabla_subtotal_orientativo(r)
    h += bloque_aviso_subtotal_gestion()

    h += h2("informacion", "Cómo consultar tu nota")
    h += ('    <ol>\n      <li>Entra en la <a href="' + r["pagina"] + '" target="_blank" rel="noopener">página oficial del proceso</a> y localiza las relaciones publicadas el 21 de diciembre de 2026.</li>\n'
          '      <li>Abre la relación de aptos de <strong>tu ámbito territorial</strong> (ejercicio 1 y ejercicio 2): aparece tu DNI parcial, tus aciertos, errores, omisiones y tu nota.</li>\n'
          '      <li>Si no estás en la relación de aptos, mira el listado anonimizado de no aptos: figura tu número de justificante de inscripción, tus aciertos y tu nota.</li>\n'
          '      <li>Compara tu nota con las plantillas definitivas para revisar tus fallos.</li>\n    </ol>\n')
    h += bloque_listas_por_ambito_gestion(r)

    h += h2("calendario", "Qué ocurre ahora")
    h += ('    <p>El siguiente hito es el <strong>tercer ejercicio</strong>, de desarrollo por escrito (cinco preguntas de contenido procesal, sobre 25 y con mínimo de 12,5), cuya fecha no se ha publicado. '
          'Con sus notas el Tribunal elaborará la relación de personas que superan el proceso, que se publica en el BOE (base 7.7); después, el ejercicio optativo de lengua cooficial o de Derecho civil vasco '
          'en el plazo máximo de un mes desde que se disponga de la relación de aprobados (base 7.5). El plazo de recurso contra la publicación de estas notas no consta en el acuerdo ni en las bases. '
          '<a href="/borrador-oposiciones/blog/que-pasa-despues-de-aprobar-oposicion-justicia/">Qué pasa después de aprobar →</a></p>\n')
    h += ('    <p>Fechas de cada hito y comparación con convocatorias anteriores: '
          f'<a href="/borrador-oposiciones/blog/{slug_calendario(GESTION)}/">calendario de las convocatorias de Gestión Procesal →</a>. '
          f'Notas de corte de convocatorias resueltas: <a href="/borrador-oposiciones/blog/{slug_nota(GESTION)}/">nota de corte de Gestión Procesal →</a>. '
          f'La convocatoria: <a href="/borrador-oposiciones/blog/{g_slug_convocatoria(GESTION)}/">Orden PJC/1549/2025 →</a>.</p>\n')
    h += enlaces_cuerpo(GESTION, SLUG_NOTAS_GESTION)
    faqs = [
        ("¿Cuándo se han publicado las notas de Gestión Procesal 2026?", "El Tribunal Calificador Único acordó el 18-12-2026 publicar las relaciones de aptos y no aptos de los ejercicios 1 y 2 de la Orden PJC/1549/2025, y el Ministerio las publicó en su web el 21-12-2026."),
        ("¿Cuántos aspirantes han aprobado el primer ejercicio de Gestión Procesal?", f"{num(r['aptos1'])} de {num(r['calificados1'])} calificados ({porcentaje(r['aptos1'], r['calificados1'])}) alcanzaron el mínimo de 30 puntos sobre 60."),
        ("¿Cuántos han superado el segundo ejercicio?", f"{num(r['aptos2'])} de {num(r['calificados2'])} calificados alcanzaron el mínimo de 7,5 puntos sobre 15. Como todos habían superado el primero, son {num(r['aptos_ambos'])} los aspirantes que superan los dos ejercicios."),
        ("¿Cuál es la nota de corte de Gestión Procesal 2026?", "Todavía no existe: falta el tercer ejercicio (sobre 25, mínimo 12,5) y la nota final suma los tres. En esta página hay solo una referencia orientativa por ámbito con los ejercicios 1 y 2, que es una estimación propia y no oficial."),
        ("¿Cuántas plazas hay y cuántos aspirantes por plaza?", f"Hay {r['plazas']} plazas ({r['plazas_general']} de cupo general y {r['plazas_reserva']} de reserva de discapacidad). Con {num(r['aptos_ambos'])} aspirantes que superan los dos ejercicios salen {por_plaza} por plaza, con grandes diferencias entre ámbitos."),
        ("¿Qué pasa con las plazas de reserva de discapacidad?", f"Solo {num(aptos_reserva)} aspirantes superan los dos ejercicios en el cupo de reserva frente a {r['plazas_reserva']} plazas, y las plazas de reserva que queden desiertas no se acumulan al cupo general (base 1 de la convocatoria)."),
        ("¿Cómo sé si estoy en la lista de aptos?", "En la web oficial del proceso, abre la relación de aptos de tu ámbito territorial. Si no apareces, estás en el listado anonimizado de no aptos, que se identifica con el número de justificante de inscripción."),
        ("¿Cuándo es el tercer ejercicio?", "El Tribunal aún no ha publicado la fecha. El tercer ejercicio es de desarrollo por escrito, se puntúa sobre 25 y exige un mínimo de 12,5."),
    ]
    return SLUG_NOTAS_GESTION, articulo_faq(
        SLUG_NOTAS_GESTION, "Notas de Gestión Procesal 2026 (PJC/1549/2025): aptos, no aptos y estado de la nota de corte",
        f"Notas de Gestión Procesal publicadas el 21-12-2026: {num(r['aptos1'])} aptos en el primer ejercicio, {num(r['aptos_ambos'])} superan los dos y aún no hay nota de corte (falta el tercer ejercicio).",
        "Resultados", "Resultados del primer y segundo ejercicio de Gestión Procesal (Orden PJC/1549/2025): cifras, tramos, aspirantes por plaza y referencia orientativa por ámbito.", h, faqs)


def g_slug_convocatoria(slug):
    from blog_justicia import slug_convocatoria
    return slug_convocatoria(slug)


# ---------------------------------------------------------------------------
# 3) Calendario histórico
# ---------------------------------------------------------------------------
def slug_calendario(slug):
    return f"calendario-convocatorias-{slug}"


def _fecha(texto):
    m = re.search(r"(\d{2})-(\d{2})-(\d{4})", texto)
    return (int(m[3]), int(m[2]), int(m[1])) if m else None


def duraciones(c):
    """[(convocatoria, meses)] entre el BOE de la convocatoria y el BOE del nombramiento, en las ya nombradas."""
    salida = []
    for fila in c["tabla"]["filas"]:
        a, b = _fecha(fila[1]), _fecha(fila[7])
        if a and b and "NO ENCONTRADO" not in fila[7]:
            salida.append((re.sub(r"[*]", "", fila[0]), (b[0] - a[0]) * 12 + (b[1] - a[1]) + (b[2] - a[2]) / 30))
    return salida


def blog_calendario(slug):
    cu = CUERPOS[slug]
    clave = {"GESTION": "gestion", "TRAMITACION": "tramitacion", "AUXILIO": "auxilio"}[CLAVES[slug]]
    c = cargar("calendario.json")["cuerpos"][clave]
    dur = duraciones(c)
    rango = (f"entre {round(min(m for _c, m in dur))} y {round(max(m for _c, m in dur))} meses" if dur else "sin datos")
    h = esencial([
        f"Tabla con las <strong>seis últimas convocatorias de {corto(slug)}</strong>: BOE de la convocatoria, fin del plazo, primer ejercicio, plantillas, lista de aprobados y nombramiento.",
        f"Desde el BOE de la convocatoria hasta el BOE del nombramiento pasaron <strong>{rango}</strong> en las convocatorias ya resueltas de la tabla (cálculo propio con las fechas oficiales).",
        "Tras el nombramiento, la <strong>toma de posesión</strong> debe hacerse en el plazo que fija el Real Decreto 1451/2005 (art. 29.1: veinte días naturales desde el día siguiente al de la publicación del nombramiento en el BOE).",
        f"Datos a {HOY}; los procesos más recientes siguen abiertos y se actualizarán.",
    ])
    h += aviso(f"† = lista publicada por el Tribunal Calificador Único cuando todavía no hay orden en el BOE. «no consta» indica que no figura en fuente oficial a {HOY}. Fuente: BOE y página de cada proceso en mjusticia.gob.es.")
    h += h2("calendario", "Las seis últimas convocatorias")
    h += tabla_md(c["tabla"]["cabecera"], c["tabla"]["filas"])
    h += h2("lista", "Hitos intermedios de cada convocatoria")
    h += "    <ul>\n" + "".join(f"      <li>{md(n)}</li>\n" for n in c["notas"]) + "    </ul>\n"
    h += h2("informacion", "Cómo leer el calendario")
    h += ('    <ul>\n'
          '      <li><strong>Primer ejercicio:</strong> en 2022-2025 todos los ejercicios se celebran el mismo día y a continuación unos de otros; el examen de incidencias se hace en otra fecha para quien no pudo presentarse por causa justificada.</li>\n'
          '      <li><strong>Plantilla provisional y definitiva:</strong> las bases fijan un máximo de dos días para publicar las plantillas tras el examen; la definitiva llega después de las alegaciones.</li>\n'
          '      <li><strong>Lista de aprobados y nombramiento:</strong> son los hitos más lentos: requieren la valoración de lenguas, la prueba adicional (si procede), la presentación de documentos y la oferta de destinos.</li>\n'
          '    </ul>\n')
    h += f'    <p><a href="/borrador-oposiciones/blog/que-pasa-despues-de-aprobar-oposicion-justicia/">Qué pasa después de aprobar →</a> · <a href="/borrador-oposiciones/blog/oferta-empleo-publico-2026-justicia-plazas-y-convocatoria/">OEP 2026 y próxima convocatoria →</a></p>\n'
    h += enlaces_cuerpo(slug, slug_calendario(slug))
    faqs = [
        (f"¿Cuánto tarda una convocatoria de {corto(slug)} desde que sale en el BOE hasta el nombramiento?", f"En las convocatorias ya resueltas de la tabla, {rango} entre el BOE de la convocatoria y el del nombramiento (cálculo propio con las fechas oficiales); mira las fechas de cada fila para el detalle."),
        ("¿Cuántos días hay para presentar la solicitud?", "Veinte días hábiles desde el día siguiente a la publicación de la convocatoria en el BOE (bases de la Orden PJC/1549/2025)."),
        ("¿Cuándo hay que tomar posesión?", "El Real Decreto 1451/2005 (art. 29.1) fija veinte días naturales desde el día siguiente al de la publicación del nombramiento en el BOE; la resolución de adjudicación de destino recoge el plazo posesorio concreto."),
    ]
    return slug_calendario(slug), articulo_faq(
        slug_calendario(slug), f"Calendario de las convocatorias de {corto(slug)}: fechas de plazo, examen, aprobados y nombramiento",
        f"Fechas reales de las seis últimas convocatorias de {cu['nombre']}: BOE, fin de plazo, examen, plantillas, lista de aprobados y nombramiento.",
        "Calendario", f"Cuánto ha tardado cada convocatoria de {e(cu['nombre'])}: todas las fechas oficiales en una tabla.", h, faqs)


# ---------------------------------------------------------------------------
# 4) Funciones y destinos (LOPJ arts. 475-478)
# ---------------------------------------------------------------------------
FUNCIONES = {
    "GESTION": ("476", [
        "Gestionar la tramitación de los procedimientos y dar cuenta al Letrado de la Administración de Justicia, en especial cuando haya que interpretar la ley o las normas procesales (476.1.a).",
        "Practicar y firmar las comparecencias de las partes, con capacidad de certificación (b).",
        "Documentar embargos, lanzamientos y otros actos, con la consideración de agente de la autoridad salvo que el Letrado considere necesaria su intervención (c).",
        "Extender notas para unir al procedimiento datos que no son prueba y elaborar notas de referencia, de resumen y de examen del trámite (d).",
        "Registrar, recibir y distribuir escritos y documentos de los asuntos en tramitación (e) y expedir copias simples de lo que conste en autos no secretos ni reservados (f).",
        "Ocupar las jefaturas de los servicios comunes procesales, repartiendo las tareas del personal (g).",
        "Colaborar en la gestión administrativa y en la del personal y los medios materiales de la oficina judicial u Oficina de Justicia en el municipio (h).",
        "Desempeñar la Secretaría de las Oficinas de Justicia en los municipios y otros puestos del cuerpo y de las unidades administrativas, según las relaciones de puestos (i).",
        "Apoyar y proteger a las víctimas, y apoyar la justicia restaurativa y la solución extraprocesal (j).",
    ], "Además, pueden ser nombrados Letrados de la Administración de Justicia sustitutos si reúnen los requisitos (476.2).",
        "Colabora en la actividad procesal de nivel superior y realiza tareas procesales propias, bajo el principio de jerarquía"),
    "TRAMITACION": ("477", [
        "Tramitar los procedimientos con medios mecánicos u ofimáticos: confeccionar documentos, actas, diligencias, notificaciones y copias, y unirlos a los expedientes (477.a).",
        "Registrar y clasificar la correspondencia (b).",
        "Formar autos y expedientes bajo la supervisión del superior jerárquico (c).",
        "Confeccionar las cédulas para los actos de comunicación (d).",
        "Ocupar las jefaturas de la oficina judicial asignadas al cuerpo (e) y puestos de las unidades administrativas (f).",
        "Apoyar a las víctimas y las actuaciones de justicia restaurativa y solución extraprocesal (g).",
        "Apoyar la gestión administrativa y la del personal y los medios materiales de la oficina (h).",
    ], None, "Realiza las actividades de apoyo a la gestión procesal, según el nivel de especialización del puesto, bajo el principio de jerarquía"),
    "AUXILIO": ("478", [
        "Practicar los actos de comunicación (notificaciones, citaciones, emplazamientos y requerimientos), con capacidad de certificación y con credencial (478.a).",
        "Como agente de la autoridad, ejecutar embargos, lanzamientos y otros actos que lo requieran (b).",
        "Actuar como Policía Judicial, con carácter de agente de la autoridad (c).",
        "Archivar autos y expedientes judiciales, bajo la supervisión del Letrado de la Administración de Justicia (d).",
        "Velar por las condiciones de uso de las salas de vistas y mantener el orden en ellas (e).",
        "Comprobar que los medios técnicos del proceso están en condiciones de uso y avisar al Letrado de las anomalías (f).",
        "Ocupar las jefaturas de la oficina judicial asignadas al cuerpo (g) y puestos de las unidades administrativas (h).",
        "Auxiliar a la gestión administrativa y a la del personal y los medios materiales de la oficina (i).",
    ], None, "Realiza las tareas de auxilio a la actividad de los órganos judiciales, bajo el principio de jerarquía"),
}


def slug_funciones(slug):
    return f"funciones-{slug}-que-hace-un-funcionario"


def blog_funciones(slug):
    k = CLAVES[slug]
    cu = CUERPOS[slug]
    art, lista, extra, intro = FUNCIONES[k]
    cgp = d.CGP_2026[k]
    h = esencial([
        f"Las funciones de {corto(slug)} están en el <strong>artículo {art} de la Ley Orgánica del Poder Judicial</strong>; el trabajo concreto depende del puesto que figure en la relación de puestos de trabajo.",
        f"Grupo {cu['grupo']}; ingreso por oposición, sin curso selectivo, y nombramiento como funcionario de carrera.",
        "Destinos: juzgados, tribunales, fiscalías, servicios comunes, Registro Civil y Oficinas de Justicia en los municipios, según el puesto.",
        "El sueldo y los complementos dependen del cuerpo y del tipo de destino: mira el artículo de sueldo.",
    ])
    h += h2("edificio", f"Qué hace {corto(slug)}")
    h += f"    <p>{e(intro)} (art. {art} LOPJ). Entre otras, le corresponden estas funciones:</p>\n    <ul>\n"
    h += "".join(f"      <li>{e(x)}</li>\n" for x in lista) + "    </ul>\n"
    h += "    <p>También le corresponde realizar las funciones que las leyes o reglamentos establezcan y otras de naturaleza análoga que se encomienden en el ejercicio del puesto.</p>\n"
    if extra:
        h += f"    <p>{e(extra)}</p>\n"
    h += aviso(f"Resumen en nuestras palabras del artículo {art} de la Ley Orgánica del Poder Judicial (BOE-A-1985-12666, texto consolidado). Consulta el texto íntegro en el BOE.")
    h += h2("mapa", "Dónde puedes trabajar")
    h += ('    <p>Las plazas se ofertan por ámbito territorial (el Ministerio de Justicia o una comunidad autónoma con competencias) y, dentro de él, por puestos de las relaciones de puestos de trabajo: '
          'órganos judiciales y servicios comunes de la Oficina judicial, Oficina Fiscal, Registro Civil, unidades administrativas y Oficinas de Justicia en los municipios.</p>\n')
    h += tabla_md(["Tipo de destino", "Qué incluye", "CGP anual 2026 (mín.-máx. del tipo)"], [
        (f"Tipo {t}", x, f"{eur(min(i for tt, _s, i in cgp if tt == t))} - {eur(max(i for tt, _s, i in cgp if tt == t))} €") for t, x in d.TIPOS_PUESTO if any(tt == t for tt, _s, _i in cgp)])
    h += aviso("Tipos de puesto del Real Decreto 1033/2007; cuantías del complemento general del puesto de 2026 (SEPG).")
    h += h2("graduacion", "Carrera: traslados y promoción interna")
    h += ('    <ul>\n'
          '      <li>El <strong>destino inicial</strong> se adjudica por orden de puntuación del examen entre las vacantes ofertadas en tu ámbito.</li>\n'
          '      <li>Para <strong>cambiar de destino</strong>: el concurso de traslados (antigüedad 2 puntos por año, máximo 60). No puedes participar hasta pasados dos años desde la resolución del concurso en que obtuviste tu último destino definitivo.</li>\n'
          + ('      <li>Para <strong>ascender</strong>: la promoción interna al cuerpo inmediatamente superior, con dos años de antigüedad como funcionario de carrera.</li>\n' if k != "GESTION" else
             '      <li>Gestión Procesal es el cuerpo de mayor nivel de los tres generales: la promoción interna entre ellos va de Auxilio a Tramitación y de Tramitación a Gestión.</li>\n')
          + '    </ul>\n')
    h += '    <p><a href="/borrador-oposiciones/blog/concurso-de-traslados-justicia-baremo-y-plazos/">Concurso de traslados →</a> · <a href="/borrador-oposiciones/blog/promocion-interna-oposiciones-justicia-tramitacion-gestion/">Promoción interna →</a></p>\n'
    h += enlaces_cuerpo(slug, slug_funciones(slug))
    faqs = [
        (f"¿Qué funciones tiene el cuerpo de {corto(slug)}?", f"Las recoge el artículo {art} de la Ley Orgánica del Poder Judicial: {intro[0].lower() + intro[1:]}. Las concretas dependen del puesto de la relación de puestos de trabajo."),
        ("¿Hay curso selectivo?", "No: las bases de la Orden PJC/1549/2025 llevan de la relación de aprobados y la documentación directamente al nombramiento como funcionario de carrera."),
        ("¿Se puede cambiar de destino?", "Sí, mediante el concurso de traslados, tras dos años desde la resolución del concurso en que se obtuvo el último destino definitivo (art. 46.1 del Real Decreto 1451/2005)."),
    ]
    return slug_funciones(slug), articulo_faq(
        slug_funciones(slug), f"Qué hace un funcionario de {corto(slug)}: funciones, destinos y carrera",
        f"Funciones del cuerpo de {cu['nombre']} según el artículo {art} de la LOPJ, dónde se trabaja, tipos de destino y cómo cambiar de puesto o promocionar.",
        "Funciones", f"Las funciones de {e(cu['nombre'])} según la ley, con los destinos posibles y cómo se avanza en la carrera.", h, faqs)


# ---------------------------------------------------------------------------
# 5) Artículos generales
# ---------------------------------------------------------------------------
def blog_oep_2026():
    slug = "oferta-empleo-publico-2026-justicia-plazas-y-convocatoria"
    libre, pi = d.OEP_2026_LIBRE, d.OEP_2026_PI
    filas = []
    for k in d.ORDEN:
        c = {"GESTION": "Gestión Procesal", "TRAMITACION": "Tramitación Procesal", "AUXILIO": "Auxilio Judicial"}[k]
        filas.append((c, eur(libre[k][0], 0), eur(libre[k][1], 0), eur(libre[k][2], 0), eur(d.OEP_2025[k], 0), "—" if pi[k] is None else eur(pi[k][2], 0)))
    tot = sum(libre[k][2] for k in d.ORDEN)
    h = esencial([
        f"<strong>La Oferta de Empleo Público 2026 de Justicia</strong> (Real Decreto 387/2026, BOE de 07-05-2026) autoriza <strong>{libre['GESTION'][2]} plazas de Gestión Procesal, {eur(libre['TRAMITACION'][2], 0)} de Tramitación Procesal y {libre['AUXILIO'][2]} de Auxilio Judicial</strong> por turno libre ({eur(tot, 0)} en total).",
        f"Promoción interna: {pi['GESTION'][2]} de Gestión y {pi['TRAMITACION'][2]} de Tramitación; Auxilio Judicial no tiene plazas de promoción interna.",
        f"<strong>La convocatoria 2026 aún no se ha publicado</strong> (a {HOY}). El propio real decreto dice que {d.OEP_2026_ART_3_4}: es decir, antes de que acabe 2026.",
        "Son menos plazas de turno libre que las de la convocatoria de 2025 (725, 1.155 y 425): la última convocatoria publicada es la Orden PJC/1549/2025.",
    ])
    h += h2("grafico", "Plazas de turno libre y de promoción interna")
    h += tabla_md(["Cuerpo", "Cupo general", "Reserva discapacidad", "Total OEP 2026", "Convocatoria 2025 (OEP 2025)", "Promoción interna OEP 2026"], filas)
    h += aviso(f"Fuente: {e(d.FUENTE_OEP)}. La reserva de discapacidad está incluida en el total de cada cuerpo.")
    h += h2("mapa", "Reparto entre el Ministerio y las comunidades autónomas")
    filas2 = []
    for k in d.ORDEN:
        c = {"GESTION": "Gestión Procesal", "TRAMITACION": "Tramitación Procesal", "AUXILIO": "Auxilio Judicial"}[k]
        filas2.append((c, d.OEP_2026_LIBRE_MINISTERIO[k][2], d.OEP_2026_LIBRE_CCAA[k][2], libre[k][2]))
    h += tabla_md(["Cuerpo (turno libre)", "Ministerio de Justicia", "Comunidades autónomas", "Total"], filas2)
    h += ('    <p>El reparto por comunidad autónoma lo fijará el anexo de distribución territorial de la orden de convocatoria; la OEP solo distingue entre el Ministerio y las comunidades con medios traspasados.</p>\n')
    h += h2("calendario", "Cuándo sale la convocatoria")
    h += (f'    <p>Según el art. 3.4 del Real Decreto 387/2026, {e(d.OEP_2026_ART_3_4)}. Además, las convocatorias deben ejecutarse en un máximo de dos años desde su publicación y la fase de oposición en un año, salvo causa motivada. '
          'A 14-12-2026 no hay ninguna orden de convocatoria del acceso libre ni de promoción interna de la OEP 2026 en el BOE, ni una fecha oficial del primer ejercicio. '
          'Cualquier fecha que circule fuera de fuentes oficiales no es oficial.</p>\n')
    h += ('    <p>Mientras tanto, lo más fiable para planificar es el calendario de las últimas convocatorias: <a href="/borrador-oposiciones/blog/' + slug_calendario("gestion-procesal") + '/">Gestión</a>, '
          '<a href="/borrador-oposiciones/blog/' + slug_calendario("tramitacion-procesal") + '/">Tramitación</a> y <a href="/borrador-oposiciones/blog/' + slug_calendario("auxilio-judicial") + '/">Auxilio</a>.</p>\n')
    h += enlaces([("Real Decreto 387/2026 (BOE-A-2026-9946)", "https://www.boe.es/boe/dias/2026/05/07/pdfs/BOE-A-2026-9946.pdf"),
                  ("Empleo público del Ministerio de Justicia", "https://www.mjusticia.gob.es/ciudadania/empleo-publico")])
    faqs = [
        ("¿Cuántas plazas de Justicia hay en la OEP 2026?", f"Turno libre: {libre['GESTION'][2]} de Gestión Procesal, {eur(libre['TRAMITACION'][2], 0)} de Tramitación Procesal y {libre['AUXILIO'][2]} de Auxilio Judicial. Promoción interna: {pi['GESTION'][2]} de Gestión y {pi['TRAMITACION'][2]} de Tramitación."),
        ("¿Cuándo se publica la convocatoria de 2026?", "El Real Decreto 387/2026 establece que debe publicarse dentro del mismo año natural de la oferta, es decir, antes del 31 de diciembre de 2026. A 14-12-2026 aún no se había publicado."),
        ("¿Y la promoción interna a Auxilio Judicial?", "No existe: Auxilio Judicial es el cuerpo general de entrada y la OEP 2026 solo incluye plazas de acceso libre para ese cuerpo."),
    ]
    return slug, articulo_faq(
        slug, "Oferta de Empleo Público 2026 de Justicia: plazas de Gestión, Tramitación y Auxilio y convocatoria",
        "Plazas de la OEP 2026 de Justicia (Real Decreto 387/2026): 658 de Gestión Procesal, 1.010 de Tramitación y 335 de Auxilio Judicial, promoción interna y cuándo debe salir la convocatoria.",
        "Plazas", "Cuántas plazas autoriza la OEP 2026 para los cuerpos generales de Justicia y qué dice el BOE sobre cuándo se convocarán.", h, faqs)


def blog_promocion_interna():
    slug = "promocion-interna-oposiciones-justicia-tramitacion-gestion"
    pi = d.PROMOCION_INTERNA
    ej = d.PI_EJERCICIO
    h = esencial([
        f"En la última convocatoria (OEP 2025) hubo promoción interna a <strong>Tramitación ({pi['TRAMITACION']['plazas'][2]} plazas)</strong> y a <strong>Gestión ({pi['GESTION']['plazas'][2]} plazas)</strong>; no existe promoción interna a Auxilio Judicial.",
        "Se necesitan <strong>dos años de antigüedad como funcionario de carrera</strong> en el cuerpo inmediatamente inferior y la titulación del cuerpo al que se aspira.",
        f"Sistema de concurso-oposición: un examen tipo test de {ej['preguntas']} preguntas (+{ej['reserva']} de reserva) en {ej['minutos']} minutos, de 0 a {ej['maximo']} (mínimo {ej['minimo']}), y después un concurso de méritos de hasta {ej['concurso_maximo']} puntos.",
        f"La OEP 2026 prevé {d.OEP_2026_PI['GESTION'][2]} plazas de promoción interna a Gestión y {d.OEP_2026_PI['TRAMITACION'][2]} a Tramitación; su convocatoria aún no se había publicado a {HOY}.",
    ])
    for k, nombre in (("TRAMITACION", "Tramitación Procesal y Administrativa"), ("GESTION", "Gestión Procesal y Administrativa")):
        p = pi[k]
        h += h2("graduacion", f"Promoción interna a {nombre}")
        h += tabla_md(["Dato", "Valor"], [
            ("Convocatoria", f"{p['orden']} ({p['boe']}, BOE {p['fecha']})"),
            ("Plazas", f"{p['plazas'][2]} ({p['plazas'][0]} cupo general + {p['plazas'][1]} reserva de discapacidad)"),
            ("Requisito de antigüedad", p["requisito"][0].upper() + p["requisito"][1:]),
            ("Titulación", p["titulo"]), ("Tasa", f"{p['tasa'][0]} € ({p['tasa'][1]} € familias numerosas de categoría general)"),
            ("Programa", f"{p['temas']} temas"), ("Plazo de solicitud", "20 días hábiles desde el día siguiente a la publicación en el BOE (modelo 790, vía telemática)"),
        ])
    h += h2("reloj", "El examen y el concurso")
    h += (f'    <ul>\n      <li><strong>Fase de oposición</strong> (primero, eliminatoria): ejercicio único tipo test de {ej["preguntas"]} preguntas más {ej["reserva"]} de reserva, {ej["minutos"]} minutos, acierto +{ej["acierto"]}, fallo −{str(ej["fallo"]).replace(".", ",")}, sin penalización en blanco; mínimo {ej["minimo"]} puntos.</li>\n'
          f'      <li><strong>Fase de concurso</strong> (solo tras aprobar): méritos profesionales hasta 39 puntos (por meses de servicio en cada cuerpo) y académicos hasta 26 (títulos, cursos, idiomas y exámenes aprobados en convocatorias anteriores); máximo {ej["concurso_maximo"]} puntos.</li>\n'
          '      <li><strong>Lenguas cooficiales</strong>: hasta 18 puntos por lengua (y 6 por Derecho Civil Vasco), solo para el orden dentro del ámbito.</li>\n'
          '      <li>La puntuación del concurso <strong>no puede usarse para superar</strong> los ejercicios de la oposición (art. 32.2 del Real Decreto 1451/2005).</li>\n    </ul>\n')
    h += h2("informacion", "Norma que lo regula")
    h += ('    <ul>\n      <li><strong>Art. 490 LOPJ:</strong> garantiza la promoción interna y reserva para ella un número de plazas equivalente al 50 % de las de la oferta de empleo público de cada cuerpo.</li>\n'
          '      <li><strong>Real Decreto 1451/2005, arts. 31 a 37:</strong> los funcionarios deben tener al menos dos años de antigüedad en el cuerpo inferior; quien promociona tiene preferencia para elegir puestos vacantes sobre los aspirantes de turno libre (art. 34).</li>\n'
          '    </ul>\n')
    h += aviso(f"Datos de las Órdenes PJC/1550/2025 (BOE-A-2025-27054) y PJC/1572/2025 (BOE-A-2026-85), del Real Decreto 387/2026 y de la LOPJ, leídos a {HOY}. Este artículo describe la promoción interna; la web prepara el turno libre.")
    h += enlaces([("Orden PJC/1550/2025 (Tramitación)", "https://www.boe.es/boe/dias/2025/12/30/pdfs/BOE-A-2025-27054.pdf"),
                  ("Orden PJC/1572/2025 (Gestión)", "https://www.boe.es/boe/dias/2026/01/02/pdfs/BOE-A-2026-85.pdf"),
                  ("Real Decreto 1451/2005 consolidado", "https://www.boe.es/buscar/pdf/2005/BOE-A-2005-21264-consolidado.pdf")])
    faqs = [
        ("¿Puedo promocionar de Auxilio Judicial a Tramitación?", "Sí: la convocatoria de promoción interna a Tramitación exige ser funcionario de carrera de Auxilio Judicial con al menos dos años de antigüedad y el título de Bachillerato o equivalente."),
        ("¿Y de Tramitación a Gestión?", "Sí, con dos años de antigüedad como funcionario de carrera de Tramitación y la titulación universitaria exigida (Grado, Licenciatura, Diplomatura o equivalente)."),
        ("¿Cuántas plazas de promoción interna hay en 2026?", f"La OEP 2026 autoriza {d.OEP_2026_PI['GESTION'][2]} a Gestión y {d.OEP_2026_PI['TRAMITACION'][2]} a Tramitación; la convocatoria no se había publicado a {HOY}."),
    ]
    return slug, articulo_faq(
        slug, "Promoción interna en Justicia: de Auxilio a Tramitación y de Tramitación a Gestión",
        "Requisitos, plazas, examen y concurso de méritos de la promoción interna a Tramitación (578 plazas) y a Gestión (363 plazas) según las Órdenes PJC/1550/2025 y PJC/1572/2025.",
        "Promoción interna", "Cómo se asciende de cuerpo en Justicia: requisitos, examen y baremo de méritos de las últimas convocatorias.", h, faqs)


def blog_traslados():
    slug = "concurso-de-traslados-justicia-baremo-y-plazos"
    c = d.CONCURSO_TRASLADOS
    h = esencial([
        f"Es el sistema ordinario para cambiar de destino entre puestos genéricos (art. 40 del Real Decreto 1451/2005). La última convocatoria publicada es la {c['convocatoria']}.",
        f"Plazo de solicitud: {c['plazo']}; máximo de {c['maximo_peticiones']} números de orden entre vacantes y resultas.",
        f"Baremo: antigüedad ({c['antiguedad']}) y {c['lengua']}.",
        f"Para participar, {c['espera']}.",
        "A 14-12-2026 no consta en el BOE la convocatoria del concurso de 2026.",
    ])
    h += h2("lista", "Cómo funciona")
    h += ('    <ul>\n'
          '      <li>El Ministerio de Justicia y las comunidades autónomas con medios traspasados convocan un <strong>concurso de ámbito estatal</strong> para las vacantes de todo el territorio (art. 44.1 del Real Decreto 1451/2005); la obligación de hacerlo en el primer trimestre está suspendida mientras no finalicen los procesos de acoplamiento de los Tribunales de Instancia (Real Decreto 530/2025).</li>\n'
          '      <li>El plazo máximo de resolución de los concursos de puestos genéricos es de seis meses desde el fin del plazo de solicitudes (art. 51.2).</li>\n'
          '      <li>Toma de posesión tras el concurso: <strong>tres días</strong> si no hay cambio de localidad, <strong>ocho días</strong> si lo hay dentro de la comunidad y <strong>veinte días</strong> si cambia de comunidad (un mes en Canarias, Illes Balears, Ceuta y Melilla), según el art. 52.1; veinte días si supone reingreso al servicio activo.</li>\n'
          '    </ul>\n')
    h += h2("grafico", "Baremo")
    h += tabla_md(["Mérito", "Puntuación"], [("Antigüedad: servicios efectivos en el cuerpo", "2 puntos por año completo (proporcional por meses o días, con meses de 30 días); máximo 60 puntos"),
                                             ("Lengua oficial propia de la comunidad autónoma", "Conocimiento oral y escrito: hasta 12 puntos (en Illes Balears: B2 4, C1 8, C2 12)"),
                                             ("Desempate", "Número de escalafón")])
    h += h2("calendario", "El último concurso publicado")
    h += tabla_md(["Hito", "Dato"], [("Convocatoria", c["convocatoria"]), ("Resolución definitiva", c["resolucion"]),
                                     ("Ceses", c["ceses"] + "; toma de posesión en los tres días hábiles siguientes al cese (veinte si comporta reingreso al servicio activo)"),
                                     ("Modificación posterior", "Orden PJC/739/2026, de 14 de julio (BOE-A-2026-15946): excluye a tres funcionarios por incumplir el requisito de los dos años (art. 46.1)")])
    h += aviso(f"Fuente: Real Decreto 1451/2005, título III (BOE-A-2005-21264) y Orden PJC/1253/2025 (BOE-A-2025-22538), leídos a {HOY}.")
    h += enlaces([("Orden PJC/1253/2025", "https://www.boe.es/boe/dias/2025/11/07/pdfs/BOE-A-2025-22538.pdf"), ("Resolución definitiva (BOE-A-2026-9708)", "https://www.boe.es/buscar/doc.php?id=BOE-A-2026-9708")])
    faqs = [
        ("¿Cuándo puedo participar en un concurso de traslados?", "Cuando hayan pasado dos años desde la resolución del concurso en que obtuviste tu último destino definitivo; el primer año es el año natural de la resolución y el segundo, el siguiente (art. 46.1 del Real Decreto 1451/2005)."),
        ("¿Cuántos puntos da la antigüedad?", "Dos puntos por cada año completo de servicios efectivos en el cuerpo, con un máximo de 60 puntos."),
        ("¿Puntúa la lengua cooficial?", "Sí: hasta 12 puntos por el conocimiento oral y escrito de la lengua oficial propia de la comunidad autónoma."),
    ]
    return slug, articulo_faq(
        slug, "Concurso de traslados en Justicia: baremo, plazos y última convocatoria",
        "Cómo funciona el concurso de traslados de los cuerpos de Gestión, Tramitación y Auxilio Judicial: baremo (antigüedad hasta 60 puntos), plazos, requisito de dos años y última convocatoria publicada.",
        "Traslados", "Cómo se cambia de destino en Justicia y qué puntúa en el concurso de traslados.", h, faqs)


def blog_bolsas():
    slug = "bolsas-de-interinos-justicia-como-entrar"
    h = esencial([
        "Las bolsas de interinos las convoca y gestiona <strong>cada administración competente</strong>: el Ministerio de Justicia (por Gerencia Territorial y provincia) y cada comunidad autónoma con medios traspasados.",
        "Norma común: art. 489.1 de la LOPJ y art. 30 del Real Decreto 1451/2005.",
        "Casi todas exigen <strong>haber superado al menos un ejercicio de la oposición</strong> (o un porcentaje de la nota máxima) o acreditar servicios en el cuerpo.",
        f"A {HOY} no hay un plazo general de inscripción abierto en el Ministerio, Madrid, Andalucía, Cataluña ni la Comunitat Valenciana.",
    ])
    h += h2("mapa", "Cinco ámbitos, cinco sistemas")
    h += tabla_md(["Ámbito", "Norma vigente", "Qué se exige y cómo se ordena", "Estado a 14-12-2026"], [
        ("Ministerio de Justicia (territorio no transferido)", "Orden JUS/2296/2005, de 12 de julio (BOE-A-2005-12272)",
         "Bolsas por cuerpo y provincia de dos años de vigencia; entre los requisitos, haberse presentado al primer ejercicio de las pruebas selectivas; baremo con experiencia (hasta 18 puntos) y ejercicios aprobados.",
         "Convocatorias por Gerencia Territorial; sin plazo general abierto"),
        ("Comunidad de Madrid", "Decreto 73/2025, de 10 de septiembre (BOCM-20250911-1)",
         "Requisito específico: haber superado algún ejercicio, o al menos el 30 % de la puntuación máxima del proceso, o acreditar formación jurisdiccional; 10 puntos por ejercicio superado (máximo 40) y experiencia.",
         "Bolsas aprobadas el 29-05-2026 (BOCM de 02-06-2026), con vigencia máxima de tres años; plazo de inscripción cerrado"),
        ("Andalucía", "Decreto 207/2025, de 10 de diciembre; Resolución de 19-02-2026 (BOJA núm. 38)",
         "Haber superado algún ejercicio del cuerpo o 360 días de servicios; baremo con experiencia (hasta 90 puntos) y pruebas selectivas (hasta 64).",
         "Plazo de la convocatoria cerrado; las nuevas bolsas aún no están constituidas (resolución ampliada hasta el 28-04-2027)"),
        ("Cataluña", "Ordre JUS/141/2017; Resolució JUS/1755/2017 (DOGC núm. 7418)",
         "Bolsa única con cuatro ámbitos (Barcelona, Girona, Lleida y Tarragona); listas por colectivos y méritos valorados hasta el 30-09-2017.",
         "Incorporación de opositores de Tramitación: plazo del 8 de junio al 8 de julio de 2026, cerrado"),
        ("Comunitat Valenciana", "Orden 30/2025, de 1 de agosto (DOGV núm. 10166)",
         "Listas por ediciones bienales con tres grupos; baremo con servicios (hasta 125 puntos) y superación de pruebas (hasta 70).",
         "Sin plazo general abierto; entrada por el grupo 3 (aprobados), ampliación o edición bienal"),
    ])
    h += aviso(f"Resumen de las normas oficiales de cada ámbito (BOE, BOCM, BOJA, DOGC y DOGV) leídas a {HOY}. Los baremos completos y los plazos de cada convocatoria cambian: consulta siempre la resolución vigente de tu ámbito.")
    h += h2("informacion", "Qué suele pedirse")
    h += ('    <ul>\n      <li><strong>Titulación</strong> del cuerpo: Gestión, Grado, Diplomatura, Ingeniería Técnica o equivalente; Tramitación, Bachillerato o equivalente; Auxilio Judicial, Graduado en ESO.</li>\n'
          '      <li><strong>Auxilio Judicial</strong>: en Madrid, Andalucía, Cataluña y la Comunitat Valenciana se exige edad mínima de 18 años por su condición de agente de la autoridad.</li>\n'
          '      <li><strong>Tramitación</strong>: según el ámbito, conocimientos de ofimática o mecanografía acreditados.</li>\n'
          '      <li><strong>Haber aprobado ejercicios de la oposición</strong> suma puntos en todos los ámbitos: opositar y entrar en una bolsa se complementan.</li>\n    </ul>\n')
    h += enlaces([("Bolsas del Ministerio de Justicia", "https://www.mjusticia.gob.es/ciudadania/empleo-publico/bolsas-interinos"),
                  ("Bolsas de la Junta de Andalucía", "https://www.juntadeandalucia.es/organismos/turismojusticiadesregulacionyadministracionlocal/areas/justicia/personal-administracion/acceso-empleo/bolsas-trabajo.html"),
                  ("Bolsas de la Generalitat Valenciana", "https://cjusticia.gva.es/es/web/justicia/borses-de-treball")])
    faqs = [
        ("¿Se puede entrar en una bolsa de interinos sin haber aprobado la oposición?", "Depende del ámbito: casi todas exigen haber superado algún ejercicio, haber obtenido un porcentaje de la nota o acreditar servicios en el cuerpo. Mira el requisito específico de la convocatoria de tu ámbito."),
        ("¿Dónde se convocan las bolsas?", "Cada administración competente publica la suya: el Ministerio de Justicia (por Gerencia Territorial) y cada comunidad con medios traspasados, en su boletín oficial y en su página web."),
        ("¿Hay ahora plazo abierto?", f"A {HOY} no se ha localizado ningún plazo general de inscripción abierto en los cinco ámbitos revisados."),
    ]
    return slug, articulo_faq(
        slug, "Bolsas de interinos de Justicia: cómo entrar, requisitos y baremo por comunidad",
        "Cómo funcionan las bolsas de personal interino de Gestión, Tramitación y Auxilio Judicial en el Ministerio, Madrid, Andalucía, Cataluña y la Comunitat Valenciana: normas, requisitos y estado.",
        "Bolsas de interinos", "Qué normas rigen las bolsas de interinos de Justicia y cómo se ordena a los candidatos en cinco ámbitos.", h, faqs)


def blog_sueldo_comparado():
    slug = "sueldo-funcionario-justicia-gestion-tramitacion-auxilio-2026"
    h = esencial([
        "Los tres cuerpos generales de Justicia tienen <strong>sueldo propio</strong> (art. 28.Tres de la Ley 31/2022), distinto del de los grupos A2, C1 y C2 de la Administración General del Estado.",
        f"Sueldo base anual 2026: Gestión {eur(d.SUELDO_ANUAL['GESTION'][2026])} €, Tramitación {eur(d.SUELDO_ANUAL['TRAMITACION'][2026])} € y Auxilio Judicial {eur(d.SUELDO_ANUAL['AUXILIO'][2026])} €.",
        "A eso se suman trienios (5 % del sueldo), complemento general del puesto según el tipo de destino, complemento específico por puesto y pagas extraordinarias.",
        "Subidas: +2,5 % en 2025 y +1,5 % en 2026 (Real Decreto-ley 14/2025); un 0,5 % más en 2026 solo si el IPC lo permite y se apruebe.",
    ])
    h += h2("grafico", "Sueldo base y complemento general: los tres cuerpos")
    filas = []
    for k, nombre in (("GESTION", "Gestión Procesal (A2)"), ("TRAMITACION", "Tramitación Procesal (C1)"), ("AUXILIO", "Auxilio Judicial (C2)")):
        cg = d.CGP_2026[k]
        filas.append((nombre, f"{eur(d.SUELDO_ANUAL[k][2026])} €", f"{eur(d.mensual(d.SUELDO_ANUAL[k][2026]))} €",
                      f"{eur(min(x[2] for x in cg))} - {eur(max(x[2] for x in cg))} €", f"{eur(d.ASTURIAS_2026[k]['trienio'])} €"))
    h += tabla_md(["Cuerpo", "Sueldo anual 2026", "Sueldo mensual", "CGP anual (mín.-máx.)", "Trienio mensual"], filas)
    h += aviso(f"Fuente: {e(d.FUENTE_RETRIB)}; trienio según las tablas oficiales de Asturias 2026 (5 % del sueldo). Datos a {HOY}.")
    h += h2("lista", "Ejemplo ilustrativo (Asturias 2026, tipo III-A, puesto base)")
    h += tabla_md(["Cuerpo", "Sueldo", "CGP III-A", "Complemento específico", "Total mensual ordinario (bruto)"], [
        (nombre, eur(d.ASTURIAS_2026[k]["sueldo"]), eur(d.ASTURIAS_2026[k]["cgp_iii_a"]), eur(d.ASTURIAS_2026[k]["ce_base"]), eur(d.ejemplo_mensual_asturias(k)))
        for k, nombre in (("GESTION", "Gestión Procesal"), ("TRAMITACION", "Tramitación Procesal"), ("AUXILIO", "Auxilio Judicial"))])
    h += aviso("Cálculo ilustrativo propio con importes oficiales de Asturias (BOPA núm. 132, 10-07-2026). Sin trienios, pagas extraordinarias, productividad ni gratificaciones; el complemento específico cambia según el puesto y la comunidad.")
    h += ('    <p>Detalle por cuerpo: ' + ", ".join(f'<a href="/borrador-oposiciones/blog/{slug_sueldo(s)}/">{e(corto(s))}</a>' for s in SLUGS) + '.</p>\n')
    h += h2("informacion", "Tablas del régimen general de la AGE: no se aplican")
    h += ('    <p>Los funcionarios de Justicia no perciben el sueldo ni el complemento de destino por niveles de la Administración General del Estado. Por eso las cifras de un Administrativo o un Auxiliar del Estado '
          '(grupos C1 y C2 con sueldo y complemento de destino propios) no sirven para estimar lo que cobra un funcionario de Justicia.</p>\n')
    h += enlaces(d.ENLACES_RETRIB)
    faqs = [
        ("¿Cobra lo mismo un funcionario de Justicia que uno de la Administración General del Estado?", "No. Los cuerpos de Justicia tienen sueldo propio y complemento general del puesto por tipo de destino, sin complemento de destino por niveles, y su complemento específico depende del puesto."),
        ("¿Cuánto cobra un Gestor Procesal, un Tramitador y un Auxilio Judicial?", f"Sueldo base anual de 2026: {eur(d.SUELDO_ANUAL['GESTION'][2026])}, {eur(d.SUELDO_ANUAL['TRAMITACION'][2026])} y {eur(d.SUELDO_ANUAL['AUXILIO'][2026])} euros respectivamente, más complemento general, específico, trienios y pagas extraordinarias."),
    ]
    return slug, articulo_faq(
        slug, "Sueldo de un funcionario de Justicia en 2026: Gestión, Tramitación y Auxilio Judicial",
        "Comparativa de retribuciones 2026 de Gestión Procesal, Tramitación Procesal y Auxilio Judicial: sueldo base, complemento general, trienios y ejemplo con importes oficiales.",
        "Sueldo", "Cuánto cobra un funcionario de cada cuerpo general de Justicia según las tablas oficiales de 2026.", h, faqs)


# ---------------------------------------------------------------------------
def registro_extra():
    r = []

    def add(slug, cuerpos, tipo, titulo, desc):
        r.append({"slug": slug, "cuerpos": cuerpos, "tipo": tipo, "titulo": titulo, "desc": desc})

    for s in SLUGS:
        k, cu = CLAVES[s], CUERPOS[s]
        add(slug_sueldo(s), k, "Sueldo", f"Sueldo de {cu['corto']} en 2026: sueldo base, complementos y pagas", "Sueldo base, complemento general del puesto, trienios, pagas y complemento específico con tablas oficiales.")
        add(slug_nota(s), k, "Nota de corte", f"Nota de corte de {cu['corto']}: resultados por ámbito de las últimas convocatorias", "Nota del último aprobado por ámbito y cupo, calificados y estado de la convocatoria de 2025.")
        add(slug_calendario(s), k, "Calendario", f"Calendario de las convocatorias de {cu['corto']}: fechas de plazo, examen, aprobados y nombramiento", "Seis últimas convocatorias: BOE, plazo, examen, plantillas, lista de aprobados y nombramiento.")
        add(slug_funciones(s), k, "Funciones", f"Qué hace un funcionario de {cu['corto']}: funciones, destinos y carrera", "Funciones según la LOPJ, destinos posibles, traslados y promoción.")
    add(SLUG_NOTAS_AUXILIO, "AUXILIO", "Resultados", "Notas de Auxilio Judicial 2026 (PJC/1549/2025): aptos, no aptos y nota de corte orientativa",
        "Notas publicadas el 18-12-2026 del primer y segundo ejercicio, tramos, aspirantes por plaza, nota de corte orientativa por ámbito y enlaces oficiales.")
    add(SLUG_NOTAS_GESTION, "GESTION", "Resultados", "Notas de Gestión Procesal 2026 (PJC/1549/2025): aptos, no aptos y estado de la nota de corte",
        "Notas publicadas el 21-12-2026 del primer y segundo ejercicio, tramos, aspirantes por plaza, referencia orientativa por ámbito y enlaces oficiales.")
    gen = "GESTION TRAMITACION AUXILIO"
    add("oferta-empleo-publico-2026-justicia-plazas-y-convocatoria", gen, "Plazas", "Oferta de Empleo Público 2026 de Justicia: plazas de Gestión, Tramitación y Auxilio y convocatoria", "Plazas de la OEP 2026 y qué dice el BOE sobre cuándo se convoca.")
    add("promocion-interna-oposiciones-justicia-tramitacion-gestion", gen, "Promoción interna", "Promoción interna en Justicia: de Auxilio a Tramitación y de Tramitación a Gestión", "Requisitos, plazas, examen y concurso de méritos.")
    add("concurso-de-traslados-justicia-baremo-y-plazos", gen, "Traslados", "Concurso de traslados en Justicia: baremo, plazos y última convocatoria", "Baremo, plazos y requisito de dos años.")
    add("bolsas-de-interinos-justicia-como-entrar", gen, "Bolsas de interinos", "Bolsas de interinos de Justicia: cómo entrar, requisitos y baremo por comunidad", "Normas y estado de las bolsas en cinco ámbitos.")
    add("sueldo-funcionario-justicia-gestion-tramitacion-auxilio-2026", gen, "Sueldo", "Sueldo de un funcionario de Justicia en 2026: Gestión, Tramitación y Auxilio Judicial", "Comparativa de retribuciones 2026 con tablas oficiales.")
    return r


def generar_articulos():
    arts = [blog_oep_2026(), blog_promocion_interna(), blog_traslados(), blog_bolsas(), blog_sueldo_comparado()]
    for s in SLUGS:
        arts += [blog_sueldo(s), blog_nota_de_corte(s), blog_calendario(s), blog_funciones(s)]
    arts.append(blog_notas_auxilio())
    arts.append(blog_notas_gestion())
    return arts
