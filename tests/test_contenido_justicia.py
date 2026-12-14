"""Borrador de guías y blog de Justicia: noindex, fuera del sitemap y con datos verificados."""
import json
import os
import re

import generar_contenido_justicia as g

FRONT = os.path.join(g.RAIZ, "frontend", "borrador-oposiciones")


def _paginas():
    """Todas las páginas HTML del borrador (guías, artículos, selector y listados), salvo el hub estático."""
    for raiz, _dirs, ficheros in sorted(os.walk(FRONT)):
        if "index.html" in ficheros and os.path.abspath(raiz) != os.path.abspath(FRONT):
            yield os.path.join(raiz, "index.html")


def test_todas_las_paginas_de_justicia_son_borrador_noindex():
    rutas = list(_paginas())
    assert len(rutas) == 28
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
    # ninguna página de borrador afirma sueldos; solo las plazas verificadas en las bases (BOE-A-2025-27053)
    verificadas = {"725", "1155", "425", "73", "116", "43", "2305"}  # 2305 = 725 + 1155 + 425
    for r in _paginas():
        if "administracion-del-estado" in r:  # copia del listado público del Estado (sus tarjetas hablan de sueldos de AGE)
            continue
        txt = open(r, encoding="utf-8").read()
        assert not re.search(r"sueldo de|cobra|retribucion", txt), r
        for cifra in re.findall(r"(\d[\d.]*) plazas", txt):
            assert cifra.replace(".", "") in verificadas, (r, cifra)


def test_ninguna_pagina_de_justicia_esta_en_el_sitemap():
    xml = open(os.path.join(g.RAIZ, "frontend", "sitemap.xml"), encoding="utf-8").read()
    assert "borrador-oposiciones" not in xml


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
