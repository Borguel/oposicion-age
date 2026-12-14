"""Comprobaciones de SEO que antes se rompían sin que nadie se enterase:
títulos y descripciones que Google recorta, páginas públicas sin canonical y
páginas privadas indexables."""
import re
from pathlib import Path

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


def _ruta(pagina):
    rel = pagina.relative_to(FRONTEND).as_posix()
    if rel == "index.html":
        return "/"
    return "/" + rel[: -len("index.html")] if rel.endswith("/index.html") else "/" + rel


def _sitemap():
    xml = (FRONTEND / "sitemap.xml").read_text(encoding="utf-8")
    return set(re.findall(r"<loc>https?://[^/]+(/[^<]*)</loc>", xml))


def _paginas():
    return sorted(FRONTEND.rglob("*.html"))


def test_las_paginas_publicas_tienen_titulo_descripcion_y_canonical_con_buen_tamano():
    publicas = _sitemap()
    mal = []
    for p in _paginas():
        if _ruta(p) not in publicas:
            continue
        t = p.read_text(encoding="utf-8")
        titulo = re.search(r"<title>(.*?)</title>", t, re.S)
        desc = re.search(r'<meta\s+name="description"\s+content="(.*?)"', t, re.S)
        if not titulo or len(titulo.group(1).strip()) > 60:
            mal.append((_ruta(p), "título > 60"))
        if not desc or len(desc.group(1)) > 160:
            mal.append((_ruta(p), "descripción ausente o > 160"))
        if 'rel="canonical"' not in t:
            mal.append((_ruta(p), "sin canonical"))
    assert not mal, mal


def test_toda_pagina_fuera_del_sitemap_lleva_noindex():
    publicas = _sitemap()
    mal = [_ruta(p) for p in _paginas() if _ruta(p) not in publicas and "noindex" not in p.read_text(encoding="utf-8")]
    assert not mal, f"Páginas fuera del sitemap que Google podría indexar (ponles noindex o añádelas al sitemap): {mal}"


def test_las_paginas_del_sitemap_no_son_noindex():
    publicas = _sitemap()
    mal = [_ruta(p) for p in _paginas() if _ruta(p) in publicas and "noindex" in p.read_text(encoding="utf-8")]
    assert not mal, mal


def test_los_enlaces_target_blank_llevan_noopener():
    mal = []
    for p in _paginas():
        for m in re.finditer(r"<a\b[^>]*target=\"_blank\"[^>]*>", p.read_text(encoding="utf-8")):
            if "noopener" not in m.group(0):
                mal.append(p.relative_to(FRONTEND).as_posix())
    assert not mal, sorted(set(mal))


def test_todos_los_posts_del_blog_tienen_marcado_article_con_fecha_de_modificacion():
    mal = []
    for p in sorted((FRONTEND / "blog").glob("*/index.html")):
        if p.parent.name in {"justicia", "administracion-del-estado"}:
            continue  # listados por segmento, no artículos
        t = p.read_text(encoding="utf-8")
        if '"@type": "Article"' not in t or '"dateModified"' not in t:
            mal.append(p.parent.name)
    assert not mal, mal


def test_las_paginas_con_avisos_que_caducan_cargan_el_script_que_los_apaga():
    mal = []
    for p in _paginas():
        t = p.read_text(encoding="utf-8")
        if "data-visible-hasta" in t and "/assets/caducidad.js" not in t:
            mal.append(p.relative_to(FRONTEND).as_posix())
    assert not mal, mal
