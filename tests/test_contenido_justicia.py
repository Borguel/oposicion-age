"""Borrador de guías y blog de Justicia: noindex, fuera del sitemap y con datos verificados."""
import os
import re

import generar_contenido_justicia as g

FRONT = os.path.join(g.RAIZ, "frontend", "borrador-oposiciones")


def _paginas():
    for slug in g.CUERPOS:
        yield os.path.join(FRONT, slug, "index.html")
    base = os.path.join(FRONT, "blog")
    for d in sorted(os.listdir(base)):
        yield os.path.join(base, d, "index.html")


def test_todas_las_paginas_de_justicia_son_borrador_noindex():
    rutas = list(_paginas())
    assert len(rutas) == 7
    for r in rutas:
        t = open(r, encoding="utf-8").read()
        assert re.search(r'<meta name="robots" content="noindex', t), r
        assert "<title>BORRADOR" in t, r


def test_las_paginas_generadas_estan_al_dia():
    esperado = {os.path.join(FRONT, *p.split("/"), "index.html") for p in g.generar()}
    assert esperado == set(_paginas())  # generar() reescribe: si el contenido cambió, git lo mostraría


def test_las_guias_listan_todos_los_temas_oficiales():
    for slug, cu in g.CUERPOS.items():
        t = open(os.path.join(FRONT, slug, "index.html"), encoding="utf-8").read()
        assert t.count("<li>") >= len(g.c.PROGRAMA[cu["clave"]])
        assert g.c.PROGRAMA[cu["clave"]][0][:60].split(":")[0] in t.replace("&amp;", "&")


def test_el_blog_de_examenes_suma_las_294_preguntas_y_no_inventa_cifras():
    por_grupo, _ = g.estadisticas_gestion()
    assert sum(sum(c.values()) for c in por_grupo.values()) == 294
    t = open(os.path.join(FRONT, "blog", "examenes-gestion-procesal-2024-2026-que-temas-caen", "index.html"), encoding="utf-8").read()
    assert "294" in t
    # ninguna página de borrador afirma plazas ni sueldos sin verificar
    for r in _paginas():
        txt = open(r, encoding="utf-8").read()
        assert not re.search(r"\b\d{1,3}\.\d{3} plazas|sueldo de|cobra", txt), r


def test_ninguna_pagina_de_justicia_esta_en_el_sitemap():
    xml = open(os.path.join(g.RAIZ, "frontend", "sitemap.xml"), encoding="utf-8").read()
    assert "borrador-oposiciones" not in xml
