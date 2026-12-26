"""Todas las páginas llevan la política de seguridad y nada en ellas la incumple."""
import re
from pathlib import Path

import pytest

from politica_seguridad_web import ETIQUETA, ORIGENES_SCRIPT, POLITICA, con_politica

RAIZ = Path(__file__).parent.parent
PAGINAS = sorted((RAIZ / "frontend").rglob("*.html"))


def test_todas_las_paginas_llevan_la_politica_al_dia():
    sin_ella = [str(p.relative_to(RAIZ)) for p in PAGINAS if con_politica(p.read_text(encoding="utf-8")) != p.read_text(encoding="utf-8")]
    assert not sin_ella, f"Ejecuta python politica_seguridad_web.py --escribir: {sin_ella[:5]}"


def test_ninguna_pagina_tiene_scripts_que_la_politica_bloquearia():
    malas = []
    for p in PAGINAS:
        s = p.read_text(encoding="utf-8")
        en_linea = [a for a in re.findall(r"<script(?![^>]*\bsrc=)([^>]*)>", s) if "application/ld+json" not in a]
        externos = [u for u in re.findall(r'<script[^>]*\bsrc="(https?://[^"]+)"', s) if not u.startswith(ORIGENES_SCRIPT[1:])]
        if en_linea or externos or re.search(r'<[a-z][^>]*\son[a-z]+="', s) or "javascript:" in s:
            malas.append(p.name + str(externos))
    assert not malas


def test_la_politica_no_admite_codigo_en_linea():
    assert "unsafe-inline" not in POLITICA and "unsafe-eval" not in POLITICA and "*" not in POLITICA


def test_con_politica_es_idempotente_y_exige_charset():
    una = con_politica('<head>\n  <meta charset="UTF-8" />\n</head>')
    assert una.count(ETIQUETA) == 1 and con_politica(una) == una
    with pytest.raises(ValueError):
        con_politica("<head></head>")
