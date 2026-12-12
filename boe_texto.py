"""Descarga de texto consolidado del BOE (API de datos abiertos) por artículos.

Reutiliza las funciones HTTP de cargar_temario_gace_iii1.py. Solo lectura."""
import re

import cargar_temario_gace_iii1 as base

_ID_ARTICULO = re.compile(r"^a(\d+)(bis|ter|quater|quinquies|sexies|septies|octies)?$")


def numero_articulo(id_bloque):
    """'a16' -> 16, 'a16bis' -> 16; None si el bloque no es un artículo."""
    m = _ID_ARTICULO.match(id_bloque or "")
    return int(m.group(1)) if m else None


def _en_rangos(n, articulos):
    if articulos == "todos":
        return True
    for a in articulos:
        if isinstance(a, (tuple, list)):
            if a[0] <= n <= a[1]:
                return True
        elif a == n:
            return True
    return False


def articulos_pedidos(articulos):
    """Conjunto de artículos concretos que debe traer la descarga (None si «todos»)."""
    if articulos == "todos":
        return None
    pedidos = set()
    for a in articulos:
        pedidos |= set(range(a[0], a[1] + 1)) if isinstance(a, (tuple, list)) else {a}
    return pedidos


def descargar(boe_id, articulos, encabezado=None):
    """(titulo, [(id_bloque, texto)]) de los artículos pedidos de la norma.
    `encabezado`: regex opcional; solo se quedan los bloques cuya primera línea la cumple."""
    patron = re.compile(encabezado, re.IGNORECASE) if encabezado else None
    bloques = []

    def acepta(id_bloque):
        n = numero_articulo(id_bloque)
        return n is not None and _en_rangos(n, articulos)

    titulo, _texto, omitidos = base.texto_consolidado(boe_id, acepta_bloque=acepta, devolver_bloques=bloques)
    if patron:
        bloques = [(i, t) for i, t in bloques if patron.search(t.split("\n", 1)[0])]
    return titulo, bloques, omitidos
