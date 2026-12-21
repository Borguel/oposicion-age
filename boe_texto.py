"""Descarga de texto consolidado del BOE (API de datos abiertos) por artículos o por tramos.

IMPORTANTE: los ids de bloque de la API NO son fiables como número de artículo (en el RD 203/2021
«a1-2» es el artículo 10; en la Ley 16/1985 los ids son palabras). Por eso la selección se hace
siempre por el TÍTULO del bloque en el índice («Artículo 10», «Artículo 10 bis», «TÍTULO VII»...).
Solo lectura."""
import re
import time
from functools import lru_cache

import cargar_temario_gace_iii1 as base

_DEROGADO = re.compile(r"\((Derogados?|Suprimid[oa]s?|Anulad[oa]s?|Sin contenido)\)|^Art[ií]culos?\s+\d+(\s+a\s+\d+)?\.\s*\((Derogados?)\)", re.I)
_ARTICULO = re.compile(r"^Art(?:[ií]culos?)?\.?\s+(\d+)\b", re.IGNORECASE)
_APARTADO_ORDINAL = re.compile(r"^(primero|segundo|tercero|cuarto|quinto|sexto|s[ée]ptimo|octavo|noveno|d[ée]cimo|und[ée]cimo|duod[ée]cimo|decimo\w*)\.?$", re.I)
_PALABRA_ARTICULO = re.compile(r"^Art[ií]culos?\s+([a-záéíóúü ]+)", re.IGNORECASE)
_UNIDADES = {"un": 1, "uno": 1, "primero": 1, "primer": 1, "dos": 2, "segundo": 2, "tres": 3, "tercero": 3, "tercer": 3,
             "cuatro": 4, "cuarto": 4, "cinco": 5, "quinto": 5, "seis": 6, "sexto": 6, "siete": 7, "séptimo": 7,
             "ocho": 8, "octavo": 8, "nueve": 9, "noveno": 9, "diez": 10, "décimo": 10, "once": 11, "doce": 12,
             "trece": 13, "catorce": 14, "quince": 15, "dieciséis": 16, "diecisiete": 17, "dieciocho": 18,
             "diecinueve": 19, "veinte": 20, "veintiún": 21, "veintiuno": 21, "veintidós": 22, "veintitrés": 23,
             "veinticuatro": 24, "veinticinco": 25, "veintiséis": 26, "veintisiete": 27, "veintiocho": 28,
             "veintinueve": 29, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70,
             "ochenta": 80, "noventa": 90, "cien": 100, "ciento": 100, "doscientos": 200, "trescientos": 300,
             "cuatrocientos": 400, "quinientos": 500, "seiscientos": 600, "setecientos": 700, "ochocientos": 800,
             "novecientos": 900}
_SUFIJOS = {"bis", "ter", "quater", "quáter", "quinquies", "sexies", "septies", "octies", "nonies", "decies"}


def _recoger(d, salida):
    if isinstance(d, dict):
        if isinstance(d.get("id"), str):
            salida.append((d["id"], " ".join(str(d.get("titulo") or "").split())))
        for v in d.values():
            _recoger(v, salida)
    elif isinstance(d, list):
        for v in d:
            _recoger(v, salida)


@lru_cache(maxsize=None)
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


@lru_cache(maxsize=None)
def titulo_norma(boe_id):
    meta = base._get(f"{base.BASE_BOE}/legislacion-consolidada/id/{boe_id}/metadatos").json()
    for n in base._recoger_normas(meta, []):
        return n.get("titulo")
    return None


def numero_articulo(titulo_bloque):
    """'Artículo 16 bis' -> 16; 'Artículo ciento veintidós' -> 122; None si no se puede interpretar."""
    m = _ARTICULO.match(titulo_bloque or "")
    if m:
        return int(m.group(1))
    m = _PALABRA_ARTICULO.match(titulo_bloque or "")
    if not m:
        return None
    total, visto = 0, False
    for palabra in m.group(1).lower().split():
        if palabra in _SUFIJOS:
            break
        if palabra == "y":
            continue
        if palabra not in _UNIDADES:
            break
        total += _UNIDADES[palabra]
        visto = True
    return total if visto else None


def numeros_articulo(titulo_bloque):
    """Números que cubre un bloque: «Artículo 5» -> {5}; «Artículos 49 y 50» -> {49, 50}; «Artículos 3, 4 y 5» -> {3, 4, 5}."""
    t = titulo_bloque or ""
    m = re.match(r"^Art[ií]culos\s+(\d+)\s*(?:a|-|–|—)\s*(\d+)\b", t, re.I)
    if m and int(m.group(1)) <= int(m.group(2)):
        return set(range(int(m.group(1)), int(m.group(2)) + 1))
    if re.match(r"^Art[ií]culos\s", t, re.I):
        nums = {int(n) for n in re.findall(r"\d+", t)}
        if nums:
            return nums
    n = numero_articulo(t)
    return {n} if n is not None else set()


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
        es_apartado_ordinal = pedidos is None and bool(_APARTADO_ORDINAL.match(t) or re.fullmatch(r"\d{1,3}\.?", t.strip()))  # órdenes: «Primero», «Segundo»...
        if not es_apartado_ordinal and not re.match(r"^Art([ií]culos?)?\.?\s", t, re.I):
            continue
        if re.match(r"^Art[ií]culos\s", t, re.I) and re.search(r"\s(?:a|-|–|—)\s", t):
            continue  # bloque-resumen «Artículos X a Y»: duplicaría (o sustituye) a los artículos sueltos
        if pedidos is not None and not (numeros_articulo(t) & pedidos):
            continue
        elegidos.append((i, t))
    return elegidos


def rangos_pendientes(filas, articulos, cubiertos):
    """Bloques-resumen «Artículos X a Y» que cubren números pedidos que ningún bloque suelto cubre
    (p. ej. un tramo entero derogado que el BOE agrupa en un solo bloque)."""
    pedidos = _pedidos(articulos)
    if pedidos is None:
        return []
    faltan = pedidos - cubiertos
    salida = []
    for i, t in filas:
        if re.match(r"^Art[ií]culos\s+\d+\s*(?:a|-|–|—)\s*\d+", t, re.I) and (numeros_articulo(t) & faltan):
            salida.append((i, t))
    return salida


def esta_derogado(texto):
    """Bloque que el BOE conserva solo como constancia de que está derogado/suprimido (texto corto)."""
    return len(texto) < 600 and bool(_DEROGADO.search(texto))


_CACHE_BLOQUES = {}


def _bloque(boe_id, i):
    """Texto del bloque (con caché en memoria: la misma norma se reutiliza en varios temas)."""
    clave = (boe_id, i)
    if clave not in _CACHE_BLOQUES:
        ultimo = None
        for intento in range(4):  # el BOE da algún timeout suelto: se reintenta antes de dar el bloque por perdido
            try:
                xml = base._get(f"{base.BASE_BOE}/legislacion-consolidada/id/{boe_id}/texto/bloque/{i}", accept="application/xml")
                _CACHE_BLOQUES[clave] = base._versiones_desde_xml(xml.content)
                break
            except Exception as e:  # noqa: BLE001
                ultimo = e
                time.sleep(2 * (intento + 1))
        else:
            raise ultimo
    return _CACHE_BLOQUES[clave]


def descargar(boe_id, articulos=None, desde=None, hasta=None):
    """(titulo_norma, [(id, titulo_bloque, texto)], omitidos, derogados). Los bloques derogados
    NO se incluyen en el texto (un temario no debe estudiar artículos derogados)."""
    titulo = titulo_norma(boe_id)
    filas = indice(boe_id)
    elegidos = seleccionar(filas, articulos, desde, hasta)
    cubiertos = set().union(set(), *(numeros_articulo(t) for _, t in elegidos))
    elegidos = elegidos + rangos_pendientes(filas, articulos, cubiertos)
    bloques, omitidos, derogados = [], [], []
    for i, t in elegidos:
        try:
            versiones = _bloque(boe_id, i)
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


# Notas de legislación consolidada que el BOE incrusta al final de cada artículo («Se modifica el apartado 2 por el art. 128.1 del Real
# Decreto-ley 6/2023... Ref. BOE-A-2023-25758#a1-40 Téngase en cuenta...»): historia legislativa, no texto de la norma. Si se dejan en el
# temario, la IA genera preguntas sobre «qué norma modificó el apartado 2 del artículo X» que no sirven para estudiar ni se piden en examen.
_VERBOS_NOTA = r"(?:modifica|modifican|a[ñn]ade|a[ñn]aden|suprime|suprimen|deroga|derogan|da nueva redacci[oó]n|renumera|introduce|declara|incluye|corrige|rectifica)"
_NOTA_CONSOLIDADA = re.compile(
    rf"^(?:Ref\.\s*BOE-|T[ée]ngase en cuenta|Se\s+{_VERBOS_NOTA}\b.*\b(?:por\s+(?:el|la|los|las)\s+(?:art|disposici|Real|Ley|Orden|Resoluci)|Ref\.\s*BOE-))",
    re.I)


# Notas que avisan de un efecto FUTURO o pendiente («esta modificación no será de aplicación hasta…»): pueden interesar al opositor.
# Solo cuenta lo que dice la CABECERA de la nota (lo anterior a «Redacción anterior:»): el texto citado de la redacción antigua puede traer un «hasta que»
# que no avisa de nada. Y si el aviso lleva fecha, solo es pendiente mientras esa fecha no haya llegado (una reforma «en vigor el 1 de abril de 2025» ya rige).
_EFECTO_PENDIENTE = re.compile(r"no\s+ser[áa]\s+de\s+aplicaci|entrar[áa]\s+en\s+vigor|entra\s+en\s+vigor|surtir[áa]\s+efectos|producir[áa]\s+efectos|tendr[áa]\s+efectos|"
                               r"hasta\s+que\b|legislatura|completa\s+entrada\s+en\s+vigor", re.I)
_REDACCION_ANTERIOR = re.compile(r"Redacci[óo]n\s+anterior\s*:", re.I)
_MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
_FECHA_ES = re.compile(r"(\d{1,2})\s+de\s+(" + "|".join(_MESES) + r")\s+de\s+(\d{4})", re.I)


def efecto_pendiente(linea, hoy=None):
    """¿La nota avisa de un efecto que TODAVÍA no se ha producido? Mira solo su cabecera. Cada aviso («entra en vigor…», «surtirá efectos…», «hasta que…») es
    pendiente salvo que vaya seguido de una fecha (en los 90 caracteres siguientes) que ya haya llegado; sin fecha («en la XVI legislatura»), pendiente.
    Las fechas de la propia norma que cita la nota («Real Decreto-ley 11/2024, de 23 de diciembre») no cuentan."""
    import datetime
    hoy = hoy or datetime.date.today()
    cabecera = _REDACCION_ANTERIOR.split(linea, 1)[0]
    for m in _EFECTO_PENDIENTE.finditer(cabecera):
        f = _FECHA_ES.search(cabecera[m.end():m.end() + 90])
        if not f:
            return True
        try:
            if datetime.date(int(f.group(3)), _MESES[f.group(2).lower()], int(f.group(1))) > hoy:
                return True
        except ValueError:
            return True
    return False


def es_nota_consolidada(linea, conservar_efecto_pendiente=False):
    """¿La línea es una nota de historia legislativa del BOE? Con `conservar_efecto_pendiente`, las que avisan de un efecto
    futuro o pendiente (ver `efecto_pendiente`) NO cuentan como nota (se conservan)."""
    linea = linea.strip()
    if not _NOTA_CONSOLIDADA.match(linea):
        return False
    return not (conservar_efecto_pendiente and efecto_pendiente(linea))


def quitar_notas_consolidadas(texto, conservar_efecto_pendiente=False):
    """Quita las líneas de historia legislativa que el BOE añade a cada artículo del texto consolidado. Solo toca líneas
    que EMPIEZAN como una de esas notas, así que el articulado no se ve afectado. Con `conservar_efecto_pendiente=True`
    se respetan las notas que avisan de una reforma aún no aplicable."""
    lineas = [ln for ln in (texto or "").split("\n") if not es_nota_consolidada(ln, conservar_efecto_pendiente)]
    return "\n".join(lineas).strip()


# Cabeceras y pies de página del PDF «Normativa para ingreso en el Cuerpo de Gestión…» (Código electrónico del BOE) que quedaron COLADOS
# en mitad del texto de las fichas de GACE (y alguna de AGE/Auxiliar): «NORMATIVA PARA INGRESO EN EL CUERPO DE… / § 2 Constitución
# Española / – 12 –». No son texto de la norma.
_CABECERA_PDF = re.compile(r"[ \t]*NORMATIVA\s+PARA\s+INGRESO\s+EN\s+EL\s+CUERPO\s+DE\s+GESTI[ÓO]N\s+DE\s+LA\s+ADMINISTRACI[ÓO]N\s+CIVIL\s+DEL\s+ESTADO[ \t]*")  # puede venir partida en varias líneas
_LINEA_PARAGRAFO = re.compile(r"(?m)^[ \t]*§ \d+(?:[ \t]+[^\n]{0,160})?[ \t]*\n")
_LINEA_PAGINA = re.compile(r"(?m)^[ \t]*[–-][ \t]?\d+[ \t]?[–-][ \t]*(?:\n|$)")


def quitar_cabeceras_pdf(texto):
    """Quita cabeceras («NORMATIVA PARA INGRESO…», «§ N Título») y números de página («– 12 –») del PDF de origen."""
    t = _CABECERA_PDF.sub(" ", texto or "")
    t = _LINEA_PARAGRAFO.sub("", t)
    t = _LINEA_PAGINA.sub("", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()
