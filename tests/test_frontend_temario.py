"""Páginas «Temario <oposición> en PDF» (generar_paginas_temario.py) y enlazado
interno: lo que más clics trae en Search Console es «temario GACE pdf gratis»."""
import re
from datetime import date
from pathlib import Path

import generar_paginas_temario as g

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


def _sitemap():
    return set(re.findall(r"<loc>https?://[^/]+(/[^<]*)</loc>", (FRONTEND / "sitemap.xml").read_text(encoding="utf-8")))


def test_cada_oposicion_tiene_su_pagina_y_su_pdf_y_estan_en_el_sitemap():
    for slug in g.OPOSICIONES:
        assert (FRONTEND / slug / "index.html").exists(), slug
        pdf = FRONTEND / "assets" / "temario" / f"{slug}.pdf"
        assert pdf.read_bytes()[:5] == b"%PDF-", slug
        assert f"/{slug}/" in _sitemap()


def test_el_numero_de_temas_de_la_pagina_coincide_con_el_de_la_guia():
    for slug, cfg in g.OPOSICIONES.items():
        n = g.total_temas(g.leer_bloques(cfg["guia"]))
        html = (FRONTEND / slug / "index.html").read_text(encoding="utf-8")
        assert f"{n} temas" in html and n > 20, slug


def test_la_pagina_lista_todos_los_temas_visibles_de_la_guia():
    for slug, cfg in g.OPOSICIONES.items():
        html = (FRONTEND / slug / "index.html").read_text(encoding="utf-8")
        for bloque in g.leer_bloques(cfg["guia"]):
            for tema in bloque["temas"]:
                assert g._e(tema) in html, (slug, tema[:50])


def test_el_generador_es_determinista_para_una_fecha_dada():
    cfg = g.OPOSICIONES["temario-gace"]
    bloques = g.leer_bloques(cfg["guia"])
    a = g.html_pagina("temario-gace", cfg, bloques, date(2026, 12, 8))
    assert a == g.html_pagina("temario-gace", cfg, bloques, date(2026, 12, 8))
    assert "8 de diciembre de 2026" in a and 'rel="canonical"' in a and "FAQPage" in a and "data-avisame" in a


def test_la_pagina_aclara_que_el_pdf_es_un_indice_y_no_redistribuye_los_textos_legales():
    html = (FRONTEND / "temario-gace" / "index.html").read_text(encoding="utf-8")
    assert "índice del programa oficial" in html and "no lo alojamos nosotros" in html
    assert "boe.es/biblioteca_juridica" in html


def test_las_tres_paginas_listan_el_enunciado_oficial_de_todos_los_temas():
    # Desde diciembre de 2026 las guías de las tres oposiciones traen el enunciado literal del BOE
    # de cada tema (ya no hay bloques con solo un resumen).
    html = (FRONTEND / "temario-administrativo-estado" / "index.html").read_text(encoding="utf-8")
    assert "se resumen las normas que cubren" not in html
    assert "Asistentes de inteligencia artificial en el puesto de trabajo" in html


def test_toda_pagina_del_sitemap_tiene_al_menos_un_enlace_interno_entrante():
    publicas = _sitemap()
    entrantes = {u: set() for u in publicas}
    for p in FRONTEND.rglob("*.html"):
        rel = p.relative_to(FRONTEND).as_posix()
        yo = "/" if rel == "index.html" else ("/" + rel[: -len("index.html")] if rel.endswith("/index.html") else "/" + rel)
        for h in re.findall(r'href="(/[^"#?]*)"', p.read_text(encoding="utf-8")):
            h = h if h.endswith("/") or "." in h.split("/")[-1] else h + "/"
            if h in entrantes and h != yo:
                entrantes[h].add(yo)
    huerfanas = sorted(u for u, s in entrantes.items() if not s)
    assert not huerfanas, f"Páginas del sitemap sin ningún enlace interno (Google las descubre peor): {huerfanas}"


def test_las_guias_y_el_hub_enlazan_a_las_paginas_de_temario():
    for slug, cfg in g.OPOSICIONES.items():
        guia = (FRONTEND / cfg["guia"] / "index.html").read_text(encoding="utf-8")
        assert f'href="/{slug}/"' in guia, slug
        assert f'href="/{slug}/"' in (FRONTEND / "oposiciones" / "index.html").read_text(encoding="utf-8"), slug


def test_las_paginas_con_mas_trafico_llevan_el_aviso_de_convocatoria_que_caduca_solo():
    paginas = [
        "blog/nota-de-corte-gace-administrativo-2026", "blog/descarga-temario-oficial-gratis",
        "blog/lista-definitiva-aprobados-administrativo-estado-2026", "blog/examen-administrativo-estado-2025",
        "blog/cuanto-tarda-aprobar-oposicion-estado", "blog/como-inscribirse-oposicion-estado",
        *[s for s, c in g.OPOSICIONES.items() if not c.get("aviso_justicia")],  # Justicia: sin convocatoria abierta, no caduca
    ]
    for slug in paginas:
        html = (FRONTEND / slug / "index.html").read_text(encoding="utf-8")
        assert 'data-visible-hasta="2026-12-29"' in html and "/assets/caducidad.js" in html, slug
        assert "/blog/convocatoria-" in html, slug


def test_las_paginas_de_temario_hablan_de_turno_libre_y_aclaran_la_promocion_interna():
    for slug in g.OPOSICIONES:
        html = (FRONTEND / slug / "index.html").read_text(encoding="utf-8")
        assert "turno libre" in html.split("<h1>")[0], slug  # título y descripción
        assert "promoción interna" in html and "turno libre" in html, slug
