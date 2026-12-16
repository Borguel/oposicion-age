"""Guías y blog de Justicia (públicos desde el 14-12-2026): indexables, en el sitemap, sin restos de borrador y con datos verificados."""
import json
import os
import re

import generar_contenido_justicia as g

FRONT = os.path.join(g.RAIZ, "frontend")


def _ruta(p):
    """Ruta de la página que genera generar() para cada elemento de su lista."""
    if p in g.CUERPOS:
        return os.path.join(FRONT, f"oposicion-{p}", "index.html")
    return os.path.join(FRONT, *p.split("/"), "index.html")


def _paginas():
    """Todas las páginas que genera el módulo (guías, artículos, selector y listado de Justicia)."""
    for p in g.generar():
        yield _ruta(p)


def test_todas_las_paginas_de_justicia_son_publicas_e_indexables():
    rutas = list(_paginas())
    assert len(rutas) == 44
    for r in rutas:
        t = open(r, encoding="utf-8").read()
        assert "noindex" not in t, r
        assert "BORRADOR" not in t and "borrador-oposiciones" not in t, r
        assert re.search(r'<link rel="canonical" href="https://www\.dominatuopo\.com/[^"]+/" />', t), r


def test_las_paginas_generadas_estan_al_dia():
    antes = {r: open(r, encoding="utf-8").read() for r in _paginas()}
    for r in g.generar():
        pass
    despues = {r: open(r, encoding="utf-8").read() for r in _paginas()}
    assert antes == despues  # generar() reescribe: si el contenido cambió, git lo mostraría


def test_las_paginas_de_justicia_estan_en_el_sitemap_y_el_borrador_ya_no_existe():
    xml = open(os.path.join(FRONT, "sitemap.xml"), encoding="utf-8").read()
    assert "borrador-oposiciones" not in xml
    for r in _paginas():
        t = open(r, encoding="utf-8").read()
        canonica = re.search(r'<link rel="canonical" href="([^"]+)"', t).group(1)
        assert f"<loc>{canonica}</loc>" in xml, canonica
    assert not os.path.exists(os.path.join(FRONT, "borrador-oposiciones"))


def test_el_blog_tiene_selector_y_el_segmento_del_estado_conserva_sus_articulos():
    estado = open(os.path.join(FRONT, "blog", "administracion-del-estado", "index.html"), encoding="utf-8").read()
    assert "noindex" not in estado and "/blog/convocatoria-gace-oep-2026/" in estado
    assert 'href="https://www.dominatuopo.com/blog/administracion-del-estado/"' in estado


def test_las_guias_listan_todos_los_temas_oficiales():
    for slug, cu in g.CUERPOS.items():
        t = open(os.path.join(FRONT, f"oposicion-{slug}", "index.html"), encoding="utf-8").read()
        assert t.count("<li>") >= len(g.c.PROGRAMA[cu["clave"]])
        assert g.c.PROGRAMA[cu["clave"]][0][:60].split(":")[0] in t.replace("&amp;", "&")


def test_el_blog_de_examenes_suma_las_294_preguntas_y_no_inventa_cifras():
    por_grupo, _ = g.estadisticas_gestion()
    assert sum(sum(c.values()) for c in por_grupo.values()) == 294
    t = open(os.path.join(FRONT, "blog", "examenes-gestion-procesal-2024-2026-que-temas-caen", "index.html"), encoding="utf-8").read()
    assert "294" in t
    # solo se citan plazas verificadas: las de las bases (Orden PJC/1549/2025), la OEP 2026 y las promociones internas
    import datos_justicia as d
    import blog_justicia as b

    verificadas = {str(x) for x in (725, 1155, 425, 73, 116, 43, 2305)}  # 2305 = 725 + 1155 + 425
    for k in d.ORDEN:
        verificadas |= {str(x) for x in d.OEP_2026_LIBRE[k]}
        verificadas |= {str(x) for x in d.OEP_2026_LIBRE_MINISTERIO[k] + d.OEP_2026_LIBRE_CCAA[k]}
        verificadas |= {str(sum(d.OEP_2026_LIBRE[x][2] for x in d.ORDEN))}
        if d.OEP_2026_PI[k]:
            verificadas |= {str(x) for x in d.OEP_2026_PI[k]}
    for p in d.PROMOCION_INTERNA.values():
        verificadas |= {str(x) for x in p["plazas"]}
    for s in b.SLUGS:
        verificadas |= {str(x) for x in b.plazas(s)}
    import blog_justicia_extra as x

    for procesos in x.cargar("notas_corte.json")["procesos"].values():  # plazas de cada convocatoria (informe oficial)
        for pr in procesos:
            for campo in ("plazas", "aprobados", "presentados", "estado", "observaciones"):
                verificadas |= {n.replace(".", "") for n in re.findall(r"\d[\d.]*\d|\d", pr.get(campo) or "")}
    for r in _paginas():
        if "administracion-del-estado" in r:  # copia del listado público del Estado
            continue
        txt = open(r, encoding="utf-8").read()
        for cifra in re.findall(r"(\d[\d.]*) plazas", txt):
            assert cifra.replace(".", "") in verificadas, (r, cifra)


def test_las_cifras_de_las_bases_son_coherentes():
    """Valor del acierto × nº de preguntas = máximo; el mínimo de cada ejercicio es la mitad del máximo
    (Orden PJC/1549/2025, anexos III-V)."""
    for slug, b in g.BASES.items():
        for _n, p, _r, _m, v, _pe, mx, mi in b["ejercicios"]:
            assert round(p * v, 2) == mx
            assert mi == mx / 2
    # 1.er ejercicio: 60 aciertos contestando las 100; 50 sin fallar
    _n, p, _r, _m, v, pe, _mx, mi = g.BASES["gestion-procesal"]["ejercicios"][0]
    assert g.min_aciertos(p, v, pe, mi, True) == 60
    assert g.min_aciertos(p, v, pe, mi, False) == 50


def test_los_articulos_que_cae_suman_las_preguntas_clasificadas():
    for slug in ("auxilio-judicial", "tramitacion-procesal"):
        por_grupo, por_tema, anuladas = g.estadisticas(slug)
        total = sum(sum(c.values()) for c in por_grupo.values())
        assert total == sum(por_tema.values())
        assert 290 <= total <= 300  # 3 exámenes × 100 preguntas (alguna sin clasificar)
        assert all(1 <= t <= len(g.c.PROGRAMA[g.CUERPOS[slug]["clave"]]) for t in por_tema)


def test_datos_de_convocatoria_para_tu_tutor_coinciden_con_las_bases():
    """datos_convocatoria_<CUERPO>.json (lo que lee Tu Tutor) debe reflejar las mismas cifras que BASES."""
    import json

    claves = {"gestion-procesal": "GESTION_PROCESAL", "tramitacion-procesal": "TRAMITACION_PROCESAL",
              "auxilio-judicial": "AUXILIO_JUDICIAL"}
    for slug, clave in claves.items():
        d = json.load(open(os.path.join(g.RAIZ, "datos_examenes", f"datos_convocatoria_{clave}.json"), encoding="utf-8"))
        t = d["texto"]
        assert d["oposicion"] == clave and "BOE-A-2025-27053" in d["fuente"]
        assert f"{g.BASES[slug]['plazas']} plazas" in t
        for _n, p, r, m, v, pe, mx, mi in g.BASES[slug]["ejercicios"]:
            assert f"{m} minutos" in t or f"{m} minutos" in t.replace("máxima: ", "")
            assert g._n(mi) in t and g._n(pe) in t


def test_el_registro_del_blog_coincide_con_las_paginas_y_cada_cuerpo_tiene_su_blog():
    import blog_justicia as b

    for a in b.registro():
        t = open(os.path.join(FRONT, "blog", a["slug"], "index.html"), encoding="utf-8").read()
        assert f"<h1>{g.e(a['titulo'])}</h1>" in t, a["slug"]
    # un blog por oposición: cada cuerpo tiene convocatoria, examen resuelto, qué cae, plan y temario propios
    for s, k in b.CLAVES.items():
        propios = [a for a in b.registro() if a["cuerpos"] == k]
        assert len(propios) >= 5, (s, [a["slug"] for a in propios])
        assert {a["tipo"] for a in propios} >= {"Convocatoria", "Examen resuelto", "Estadísticas", "Plan de estudio", "Temario"}


def test_plazas_y_tasas_del_blog_coinciden_con_las_bases_y_con_tu_tutor():
    import blog_justicia as b

    datos = {"gestion-procesal": "GESTION_PROCESAL", "tramitacion-procesal": "TRAMITACION_PROCESAL", "auxilio-judicial": "AUXILIO_JUDICIAL"}
    for s, clave in datos.items():
        total, gen, res = b.plazas(s)
        assert (total, res) == (g.BASES[s]["plazas"], g.BASES[s]["reserva"])
        texto = json.load(open(os.path.join(g.RAIZ, "datos_examenes", f"datos_convocatoria_{clave}.json"), encoding="utf-8"))["texto"]
        assert f"{b.TASAS[s][0]} euros" in texto and f"{b.TASAS[s][1]} euros" in texto
        # el reparto por ámbitos que cuenta Tu Tutor es el mismo que el del blog
        for nombre, _g, _r, t in b.filas_ambitos(s):
            if not nombre.startswith("Ministerio"):
                assert f"{nombre} {t}" in texto, (s, nombre, t)


def test_el_selector_del_blog_ofrece_estado_y_justicia_y_no_esta_en_el_sitemap():
    t = open(os.path.join(FRONT, "blog", "index.html"), encoding="utf-8").read()
    assert "blog/administracion-del-estado/" in t and "blog/justicia/" in t
    for etiqueta in ("Auxilio Judicial", "Tramitación", "Gestión", "Auxiliar", "GACE"):
        assert etiqueta in t
    j = open(os.path.join(FRONT, "blog", "justicia", "index.html"), encoding="utf-8").read()
    for k in ("GESTION", "TRAMITACION", "AUXILIO", "GENERAL"):
        assert f'data-filtro-oposicion="{k}"' in j


def test_las_cifras_de_sueldo_salen_de_las_tablas_oficiales():
    """Todo importe con decimales de los artículos de sueldo debe proceder de datos_justicia.py (SEPG, BOPA, Aragón,
    Ley 31/2022) o de una operación rotulada (mensualidad = anual / 12; ejemplo ilustrativo)."""
    import datos_justicia as d
    import blog_justicia_extra as x

    permitidos = set()
    for k in d.ORDEN:
        for anio, v in d.SUELDO_ANUAL[k].items():
            permitidos |= {x.eur(v), x.eur(d.mensual(v))}
        for _t, _s, i in d.CGP_2026[k]:
            permitidos |= {x.eur(i), x.eur(d.mensual(i))}
        for tabla in (d.ASTURIAS_2026[k], d.ARAGON_2026[k]):
            permitidos |= {x.eur(v) for v in tabla.values()}
        permitidos.add(x.eur(d.ejemplo_mensual_asturias(k)))
    permitidos |= {x.eur(v) for v in (195, 180, 165)}
    for slug in ("gestion-procesal", "tramitacion-procesal", "auxilio-judicial", None):
        nombre = f"sueldo-{slug}-2026" if slug else "sueldo-funcionario-justicia-gestion-tramitacion-auxilio-2026"
        t = open(os.path.join(FRONT, "blog", nombre, "index.html"), encoding="utf-8").read()
        cuerpo = t[t.index("<h1>"):]
        for cifra in re.findall(r"\d{1,3}(?:\.\d{3})*,\d{2}", re.sub(r"<[^>]+>", " ", cuerpo)):
            assert cifra in permitidos or cifra in {"0,00"}, (nombre, cifra)


def test_oep_2026_suma_lo_que_dice_el_real_decreto():
    import datos_justicia as d

    assert [d.OEP_2026_LIBRE[k][2] for k in d.ORDEN] == [658, 1010, 335]
    for k in d.ORDEN:
        gen, res, tot = d.OEP_2026_LIBRE[k]
        assert gen + res == tot
        m, c = d.OEP_2026_LIBRE_MINISTERIO[k][2], d.OEP_2026_LIBRE_CCAA[k][2]
        assert m + c == tot
    for k, (gen, res, tot) in ((k, v) for k, v in d.OEP_2026_PI.items() if v):
        assert gen + res == tot
    for p in d.PROMOCION_INTERNA.values():
        assert p["plazas"][0] + p["plazas"][1] == p["plazas"][2]


def test_los_datos_de_notas_de_corte_son_coherentes():
    import blog_justicia_extra as x

    datos = x.cargar("notas_corte.json")["procesos"]
    for cuerpo, procesos in datos.items():
        claves = [p["clave"] for p in procesos]
        assert "PJC/1549/2025" in claves and len(claves) == 6
        for p in procesos:
            if p.get("tabla"):
                assert len(p["tabla"]["filas"]) >= 7
                assert all(len(f) == len(p["tabla"]["cabecera"]) for f in p["tabla"]["filas"])
    cal = x.cargar("calendario.json")["cuerpos"]
    for c in cal.values():
        assert len(c["tabla"]["filas"]) == 6
        assert 10 <= min(m for _c, m in x.duraciones(c)) and max(m for _c, m in x.duraciones(c)) <= 36


def test_todas_las_paginas_con_barra_superior_cargan_el_script_que_la_pinta():
    """Sin auth.js la barra (<nav class="age-nav">) queda vacía y se pierde el menú
    (pasó con las páginas de Justicia el 14-12-2026). Las páginas del panel admin
    llevan su propio script."""
    sin_menu = []
    for raiz, _, ficheros in os.walk(FRONT):
        if "index.html" not in ficheros or os.path.relpath(raiz, FRONT).startswith(("admin", "node_modules")):
            continue
        t = open(os.path.join(raiz, "index.html"), encoding="utf-8").read()
        if 'class="age-nav"' in t and "/assets/auth.js" not in t:
            sin_menu.append(os.path.relpath(raiz, FRONT))
    assert not sin_menu, sin_menu


def test_las_paginas_de_justicia_cargan_iconos_y_menu():
    for r in _paginas():
        t = open(r, encoding="utf-8").read()
        assert "/assets/auth.js" in t and "/assets/iconos-pagina.js" in t, r


def test_el_selector_del_blog_tiene_tarjetas_pulsables_y_los_segmentos_muestran_sus_oposiciones():
    selector = open(os.path.join(FRONT, "blog", "index.html"), encoding="utf-8").read()
    assert selector.count('class="blog-card-enlace') == 2
    assert 'href="/blog/administracion-del-estado/"' in selector and 'href="/blog/justicia/"' in selector
    for segmento in ("justicia", "administracion-del-estado"):
        t = open(os.path.join(FRONT, "blog", segmento, "index.html"), encoding="utf-8").read()
        tarjetas = re.findall(r'data-filtro-enlace="([A-Z]+)"', t)
        assert len(tarjetas) == 3, segmento
        for clave in tarjetas:  # cada tarjeta de oposición apunta a un filtro que existe
            assert f'data-filtro-oposicion="{clave}"' in t, (segmento, clave)


def test_toda_pagina_con_cuenta_atras_del_plazo_carga_plazo_js_y_lleva_texto_fijo():
    """El bloque data-plazo-hasta necesita assets/plazo.js y un texto fijo con la fecha (para buscadores y sin JS)."""
    faltan = []
    for raiz, _, ficheros in os.walk(FRONT):
        if "index.html" not in ficheros:
            continue
        t = open(os.path.join(raiz, "index.html"), encoding="utf-8").read()
        if "data-plazo-hasta" in t:
            if "/assets/plazo.js" not in t or "29 de diciembre de 2026" not in t:
                faltan.append(os.path.relpath(raiz, FRONT))
    assert not faltan, faltan
