"""Política de seguridad (CSP) de todas las páginas de frontend/.

El sitio estático de Render no aplica las cabeceras de render.yaml, así que la
parte que admite una etiqueta <meta> va dentro de cada página. Solo limita de
dónde se cargan scripts, objetos, <base> y formularios: ningún script escrito
dentro de la página ni en un atributo (onclick, onerror...) se ejecuta.

USO:  python politica_seguridad_web.py            # comprueba que todas la llevan
      python politica_seguridad_web.py --escribir  # la pone o la actualiza
"""
import re
import sys
from pathlib import Path

ORIGENES_SCRIPT = (
    "'self'",
    # Firebase (inicio de sesión) y App Check (reCAPTCHA v3)
    "https://www.gstatic.com/firebasejs/", "https://www.gstatic.com/recaptcha/", "https://www.google.com/recaptcha/",
    "https://www.recaptcha.net/recaptcha/", "https://apis.google.com",
    # Librerías con versión fija e integridad (SRI)
    "https://cdn.jsdelivr.net/npm/sweetalert2@11.26.25/", "https://cdnjs.cloudflare.com/ajax/libs/jspdf/",
    # Analítica (solo tras aceptar cookies)
    "https://us-assets.i.posthog.com", "https://us.i.posthog.com",
)
POLITICA = f"script-src {' '.join(ORIGENES_SCRIPT)}; object-src 'none'; base-uri 'self'; form-action 'self'"
ETIQUETA = f'<meta http-equiv="Content-Security-Policy" content="{POLITICA}" />'

_EXISTENTE = re.compile(r'[ \t]*<meta http-equiv="Content-Security-Policy"[^>]*>\n?')
_CHARSET = re.compile(r"([ \t]*)<meta charset[^>]*>\n?", re.IGNORECASE)


def con_politica(html):
    """La página con la etiqueta justo después de <meta charset>."""
    html = _EXISTENTE.sub("", html)
    m = _CHARSET.search(html)
    if not m:
        raise ValueError("Página sin <meta charset>")
    salto = "" if m.group(0).endswith("\n") else "\n"
    return html[:m.end()] + f"{salto}{m.group(1)}{ETIQUETA}\n" + html[m.end():]


def main(escribir=False, raiz=None):
    raiz = Path(raiz or Path(__file__).parent / "frontend")
    pendientes = []
    for ruta in sorted(raiz.rglob("*.html")):
        original = ruta.read_text(encoding="utf-8")
        nueva = con_politica(original)
        if nueva != original:
            pendientes.append(ruta)
            if escribir:
                ruta.write_text(nueva, encoding="utf-8")
    print(f"{len(pendientes)} páginas {'actualizadas' if escribir else 'sin la política al día'}")
    return 0 if escribir or not pendientes else 1


if __name__ == "__main__":
    sys.exit(main("--escribir" in sys.argv[1:]))
