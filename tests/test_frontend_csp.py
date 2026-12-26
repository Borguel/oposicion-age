"""La CSP de render.yaml no permite 'unsafe-inline' en script-src: un
<script> inline o un atributo onclick/onload="" no se ejecuta. Antes había
~70 páginas con scripts inline (redirección de dominio, tema oscuro,
iconos) que esa política bloqueaba: iconos sin pintar y modo oscuro roto.
Este test impide que vuelvan a colarse."""
import re
from pathlib import Path

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
_SCRIPT = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
_ATRIBUTO_EVENTO = re.compile(r"<[a-z][^>]*\son(?:click|load|error|change|submit|input|focus|blur|keydown|keyup|mouse\w+)\s*=", re.I)


def _paginas():
    return sorted(FRONTEND.rglob("*.html"))


def test_ninguna_pagina_tiene_script_inline_ejecutable():
    mal = []
    for pagina in _paginas():
        for attrs, cuerpo in ((m.group(1), m.group(2)) for m in _SCRIPT.finditer(pagina.read_text(encoding="utf-8"))):
            if "src=" in attrs or "ld+json" in attrs:
                continue
            if cuerpo.strip():
                mal.append(str(pagina.relative_to(FRONTEND)))
    assert not mal, f"Scripts inline que la CSP bloquea (sácalos a un .js): {sorted(set(mal))}"


def test_ninguna_pagina_tiene_atributos_de_evento_inline():
    mal = [str(p.relative_to(FRONTEND)) for p in _paginas() if _ATRIBUTO_EVENTO.search(p.read_text(encoding="utf-8"))]
    assert not mal, f"Atributos onclick/onload inline que la CSP bloquea: {mal}"


def test_la_csp_no_vuelve_a_permitir_scripts_inline():
    render = (FRONTEND.parent / "render.yaml").read_text(encoding="utf-8")
    csp = next(l for l in render.splitlines() if "value:" in l and "script-src" in l)
    script_src = re.search(r"script-src ([^;]*);", csp).group(1)
    assert "'self'" in script_src and "unsafe" not in script_src and "*" not in script_src
