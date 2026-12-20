"""Texto de un bloque (artículo, disposición…) de la PÁGINA consolidada de la web del BOE (act.php?id=…&tn=1). A diferencia del XML de la API, la web
trae las TABLAS con sus cifras; aquí salen como una línea por fila («celda | celda | celda»). Se quitan las notas de historia legislativa del final."""
import html
import re

import requests

_FIN_ARTICULO = re.compile(r"^(?:Se (?:modifica|modifican|deroga|derogan|a[ñn]ade|a[ñn]aden|introduce|da nueva|suprime|renumera|incorpora|declara)|Redactado|"
                           r"T[eé]ngase|Esta (?:modificaci[óo]n|actualizaci[óo]n)|Seleccionar redacci[óo]n|[ÚU]ltima actualizaci[óo]n|Subir|Con efectos|Correcci[óo]n)", re.I)
_cache = {}


def _texto_celda(fragmento):
    t = html.unescape(re.sub(r"<[^>]+>", " ", fragmento))
    return re.sub(r"\s+", " ", t).strip()


def _fila(m):
    celdas = [c for c in (_texto_celda(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", m.group(1), re.S | re.I)) if c]
    return "\n" + " | ".join(celdas) + "\n" if celdas else "\n"


def descargar_pagina(boe_id):
    if boe_id not in _cache:
        r = requests.get("https://www.boe.es/buscar/act.php", params={"id": boe_id, "tn": 1}, headers={"User-Agent": "Mozilla/5.0"}, timeout=180)
        r.raise_for_status()
        _cache[boe_id] = r.content.decode("utf-8", "ignore")
    return _cache[boe_id]


def texto_bloque(pagina, ancla):
    """Texto del bloque `ancla` (a207, dtseptima…) de una página ya descargada, o None si no existe."""
    i = pagina.find(f'id="{ancla}"')
    if i < 0:
        return None
    m = re.search(r'<div[^>]*id="[a-z0-9-]+"[^>]*>\s*(?:<[^>]+>\s*)*\[Bloque', pagina[i + 60:])
    seg = pagina[i:i + 60 + (m.start() if m else 80000)]
    seg = re.sub(r"<tr[^>]*>(.*?)</tr>", _fila, seg, flags=re.S | re.I)
    seg = re.sub(r"</p>|<br ?/?>|</div>|</li>", "\n", seg, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", "", seg))
    salida = []
    for ln in (re.sub(r"[ \t\xa0]+", " ", x).strip() for x in t.split("\n")):
        if not ln or ln.startswith("[Bloque") or ln.startswith('id="') or ln == "Jurisprudencia":
            continue
        if _FIN_ARTICULO.match(ln):
            break
        salida.append(ln)
    return "\n".join(salida)


def texto_web(boe_id, ancla):
    return texto_bloque(descargar_pagina(boe_id), ancla)
