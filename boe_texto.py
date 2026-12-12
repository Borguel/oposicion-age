"""Descarga de texto consolidado del BOE (API de datos abiertos) por artículos o por tramos.

IMPORTANTE: los ids de bloque de la API NO son fiables como número de artículo (en el RD 203/2021
«a1-2» es el artículo 10; en la Ley 16/1985 los ids son palabras). Por eso la selección se hace
siempre por el TÍTULO del bloque en el índice («Artículo 10», «Artículo 10 bis», «TÍTULO VII»...).
Solo lectura."""
import re

import cargar_temario_gace_iii1 as base

_DEROGADO = re.compile(r"\((Derogados?|Suprimid[oa]s?|Anulad[oa]s?|Sin contenido)\)|^Art[ií]culos?\s+\d+(\s+a\s+\d+)?\.\s*\((Derogados?)\)", re.I)
_ARTICULO = re.compile(r"^Art[ií]culos?\s+(\d+)\b", re.IGNORECASE)


def _recoger(d, salida):
    if isinstance(d, dict):
        if isinstance(d.get("id"), str):
            salida.append((d["id"], " ".join(str(d.get("titulo") or "").split())))
        for v in d.values():
            _recoger(v, salida)
    elif isinstance(d, list):
        for v in d:
            _recoger(v, salida)


def indice(boe_id):
    """[(id_bloque, titulo)] en orden del documento, sin duplicados."""
    dato = base._get(f"{base.BASE_BOE}/legislacion-consolidada/id/{boe_id}/texto/indice").json()
    crudo = []
    _recoger(dato, crudo)
    visto, salida = set(), []
    for i, t in crudo:
        if i not in visto:
            visto.add(i)
            salida.append((i, t))
    return salida


def titulo_norma(boe_id):
    meta = base._get(f"{base.BASE_BOE}/legislacion-consolidada/id/{boe_id}/metadatos").json()
    for n in base._recoger_normas(meta, []):
        return n.get("titulo")
    return None


def numero_articulo(titulo_bloque):
    """'Artículo 16 bis' -> 16; None si no es un artículo numerado con cifras."""
    m = _ARTICULO.match(titulo_bloque or "")
    return int(m.group(1)) if m else None


def _pedidos(articulos):
    if articulos == "todos" or articulos is None:
        return None
    s = set()
    for a in articulos:
        s |= set(range(a[0], a[1] + 1)) if isinstance(a, (tuple, list)) else {a}
    return s


def seleccionar(filas, articulos=None, desde=None, hasta=None):
    """Elige ids de bloque de un índice. `articulos`: «todos» o lista de números/rangos (por título).
    `desde`/`hasta`: regex sobre los títulos del índice que delimitan un tramo (hasta, excluido)."""
    if desde:
        ini = next((k for k, (_, t) in enumerate(filas) if re.search(desde, t, re.I)), None)
        if ini is None:
            raise ValueError(f"No se encuentra el inicio del tramo {desde!r}.")
        fin = len(filas)
        if hasta:
            fin = next((k for k in range(ini + 1, len(filas)) if re.search(hasta, filas[k][1], re.I)), len(filas))
        filas = filas[ini:fin]
    pedidos = _pedidos(articulos)
    elegidos = []
    for i, t in filas:
        if not re.match(r"^Art[ií]culos?\b", t, re.I):
            continue
        n = numero_articulo(t)
        if pedidos is not None and (n is None or n not in pedidos):
            continue
        elegidos.append((i, t))
    return elegidos


def esta_derogado(texto):
    """Bloque que el BOE conserva solo como constancia de que está derogado/suprimido (texto corto)."""
    return len(texto) < 600 and bool(_DEROGADO.search(texto))


def descargar(boe_id, articulos=None, desde=None, hasta=None):
    """(titulo_norma, [(id, titulo_bloque, texto)], omitidos, derogados). Los bloques derogados
    NO se incluyen en el texto (un temario no debe estudiar artículos derogados)."""
    titulo = titulo_norma(boe_id)
    elegidos = seleccionar(indice(boe_id), articulos, desde, hasta)
    bloques, omitidos, derogados = [], [], []
    for i, t in elegidos:
        try:
            xml = base._get(f"{base.BASE_BOE}/legislacion-consolidada/id/{boe_id}/texto/bloque/{i}", accept="application/xml")
            versiones = base._versiones_desde_xml(xml.content)
        except Exception as e:
            omitidos.append(f"{i} ({type(e).__name__})")
            continue
        if versiones and versiones[0]["texto"].strip():
            texto = versiones[0]["texto"].strip()
            if esta_derogado(texto):
                derogados.append(t)
                continue
            bloques.append((i, t, texto))
    return titulo, bloques, omitidos, derogados
