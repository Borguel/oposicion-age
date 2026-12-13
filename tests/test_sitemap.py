

def test_las_paginas_noindex_no_entran_en_el_sitemap(tmp_path, monkeypatch):
    import generar_sitemap as gs
    front = tmp_path / "frontend"
    (front / "borrador-x").mkdir(parents=True)
    (front / "publica").mkdir()
    (front / "borrador-x" / "index.html").write_text(
        '<meta name="robots" content="noindex, nofollow"><link rel="canonical" href="https://www.dominatuopo.com/borrador-x/">', encoding="utf-8")
    (front / "publica" / "index.html").write_text('<link rel="canonical" href="https://www.dominatuopo.com/publica/">', encoding="utf-8")
    monkeypatch.setattr(gs, "FRONTEND", front)
    monkeypatch.setattr(gs, "_prefijos_disallow", lambda: [])
    monkeypatch.setattr(gs, "_lastmod", lambda a: None)
    gs.generar()
    xml = (front / "sitemap.xml").read_text(encoding="utf-8")
    assert "publica/" in xml and "borrador-x" not in xml
